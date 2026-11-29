"""FR-4 (immutable ledger and reversals) tests, one group per acceptance criterion."""

import sqlite3
import threading

import pytest

from app.api.auth import issue_token
from app.ledger.reversals import make_reversal
from app.ledger.tamper import find_tampered_entry
from app.storage import SqliteStore, entry_hash
from app.storage.sqlite_store import connect


def auth(token, key=None):
    headers = {"Authorization": f"Bearer {token}"}
    if key is not None:
        headers["Idempotency-Key"] = key
    return headers


def count(store, table):
    return store.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def balance(store, wallet_id):
    return store.get_wallet(wallet_id)["balance"]


def money_state(store):
    """Everything a reversal could change, so tests can check that nothing moved."""
    balances = [tuple(row) for row in store.conn.execute("SELECT id, balance FROM wallets ORDER BY id")]
    return balances, count(store, "transactions"), count(store, "ledger_entries")


def rows(store, sql, params=()):
    return [tuple(row) for row in store.conn.execute(sql, params)]


@pytest.fixture
def admin_token(store):
    return issue_token(store, "admin")


def make_account(client, store, admin_token, name, starting_balance):
    """Create an account with one INR wallet and return (user token, wallet id)."""
    body = {"name": name, "wallets": [{"currency": "INR", "starting_balance": starting_balance}]}
    created = client.post("/accounts", json=body, headers=auth(admin_token)).json()
    return issue_token(store, "user", created["account_id"]), created["wallets"][0]["wallet_id"]


@pytest.fixture
def asha(client, store, admin_token):
    return make_account(client, store, admin_token, "Asha", 1000)


@pytest.fixture
def ravi(client, store, admin_token):
    return make_account(client, store, admin_token, "Ravi", 0)


@pytest.fixture
def transfer_id(client, asha, ravi):
    """Asha sends 100 to Ravi."""
    body = {"from_wallet_id": asha[1], "to_wallet_id": ravi[1], "amount": 100}
    response = client.post("/transfers", json=body, headers=auth(asha[0], "transfer-1"))
    assert response.status_code == 201
    return response.json()["transfer_id"]


# Acceptance criterion 1: reversing a transfer of 100 restores both balances,
# and the original two records remain unchanged.

def test_reversal_restores_both_balances(client, store, asha, ravi, transfer_id):
    assert balance(store, asha[1]) == 900
    assert balance(store, ravi[1]) == 100

    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))

    assert response.status_code == 201
    body = response.json()
    assert body["reverses"] == transfer_id
    assert body["amount"] == 100
    assert body["currency"] == "INR"
    assert body["created_at"].endswith("Z")
    assert balance(store, asha[1]) == 1000
    assert balance(store, ravi[1]) == 0


def test_original_records_remain_unchanged(client, store, asha, transfer_id):
    entries_sql = "SELECT * FROM ledger_entries WHERE transaction_id = ? ORDER BY id"
    original_entries = rows(store, entries_sql, (transfer_id,))
    original_transaction = rows(store, "SELECT * FROM transactions WHERE id = ?", (transfer_id,))
    assert len(original_entries) == 2

    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))

    assert rows(store, entries_sql, (transfer_id,)) == original_entries
    assert rows(store, "SELECT * FROM transactions WHERE id = ?", (transfer_id,)) == original_transaction
    # The reversal is a new transaction of its own.
    reversal = store.get_transaction(response.json()["reversal_id"])
    assert reversal["kind"] == "reversal"
    assert reversal["reverses"] == transfer_id


def test_reversal_entries_are_the_original_flipped(client, store, asha, ravi, transfer_id):
    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))

    entries = store.get_entries(response.json()["reversal_id"])
    flipped = [(entry["wallet_id"], entry["direction"], entry["amount"]) for entry in entries]
    assert flipped == [(ravi[1], "debit", 100), (asha[1], "credit", 100)]
    # Double-entry still holds for the whole ledger.
    debits = store.conn.execute("SELECT SUM(amount) FROM ledger_entries WHERE direction = 'debit'").fetchone()[0]
    credits = store.conn.execute("SELECT SUM(amount) FROM ledger_entries WHERE direction = 'credit'").fetchone()[0]
    assert debits == credits


def test_admin_can_reverse(client, store, asha, ravi, admin_token, transfer_id):
    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(admin_token, "admin-undo"))

    assert response.status_code == 201
    assert balance(store, asha[1]) == 1000
    assert balance(store, ravi[1]) == 0


def test_transfer_shows_who_reversed_it(client, store, asha, ravi, transfer_id):
    before = client.get(f"/transfers/{transfer_id}", headers=auth(ravi[0]))
    assert before.status_code == 200
    assert before.json() == {
        "transfer_id": transfer_id,
        "from_wallet_id": asha[1],
        "to_wallet_id": ravi[1],
        "amount": 100,
        "currency": "INR",
        "reversed_by": None,
    }

    reversal = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1")).json()

    after = client.get(f"/transfers/{transfer_id}", headers=auth(asha[0]))
    assert after.json()["reversed_by"] == reversal["reversal_id"]
    assert after.json()["amount"] == 100


def test_strangers_cannot_view_a_transfer(client, store, admin_token, transfer_id):
    stranger, _ = make_account(client, store, admin_token, "Meera", 0)

    response = client.get(f"/transfers/{transfer_id}", headers=auth(stranger))

    assert response.status_code == 403


def test_retry_with_same_key_reverses_once(client, store, asha, transfer_id):
    first = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))
    state = money_state(store)

    second = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))

    assert second.status_code == 201
    assert second.json() == first.json()
    assert money_state(store) == state


def test_admin_retry_with_same_key_reverses_once(client, store, admin_token, transfer_id):
    first = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(admin_token, "admin-undo"))
    state = money_state(store)

    second = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(admin_token, "admin-undo"))

    assert second.status_code == 201
    assert second.json() == first.json()
    assert money_state(store) == state


# Acceptance criterion 2: a second reversal of the same transfer is rejected.

def test_second_reversal_is_rejected(client, store, asha, transfer_id):
    client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))
    state = money_state(store)

    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-2"))

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "already_reversed"
    assert money_state(store) == state


def test_admin_cannot_reverse_after_sender_did(client, store, asha, admin_token, transfer_id):
    client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))
    state = money_state(store)

    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(admin_token, "admin-undo"))

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "already_reversed"
    assert money_state(store) == state


def test_eight_reversals_at_once_only_one_succeeds(tmp_path, store, asha, transfer_id):
    account_id = store.get_wallet(asha[1])["account_id"]
    before = count(store, "transactions")
    start = threading.Barrier(8)
    results = []

    def send(number):
        # Each thread has its own connection and its own key, so idempotency cannot help.
        own_store = SqliteStore(tmp_path / "test.db")
        try:
            start.wait()
            results.append(make_reversal(own_store, account_id, False, f"undo-{number}", transfer_id))
        finally:
            own_store.close()

    threads = [threading.Thread(target=send, args=(number,)) for number in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    statuses = sorted(status for status, _ in results)
    assert statuses == [201] + [409] * 7
    assert count(store, "transactions") == before + 1
    assert balance(store, asha[1]) == 1000


def test_reversal_of_a_reversal_is_rejected(client, store, asha, ravi, transfer_id):
    reversal = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1")).json()
    state = money_state(store)

    # Ravi was the sender of the reversal, but a reversal is not a transfer.
    response = client.post(f"/transfers/{reversal['reversal_id']}/reversal", headers=auth(ravi[0], "undo-2"))

    assert response.status_code == 404
    assert money_state(store) == state


def test_reversal_after_money_was_spent_is_rejected(client, store, asha, ravi, admin_token, transfer_id):
    _, meera_wallet = make_account(client, store, admin_token, "Meera", 0)
    spend = {"from_wallet_id": ravi[1], "to_wallet_id": meera_wallet, "amount": 60}
    assert client.post("/transfers", json=spend, headers=auth(ravi[0], "spend-1")).status_code == 201
    state = money_state(store)

    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "reversal_not_possible"
    assert money_state(store) == state
    assert balance(store, ravi[1]) == 40


def test_receiver_cannot_reverse(client, store, ravi, transfer_id):
    state = money_state(store)

    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(ravi[0], "undo-1"))

    assert response.status_code == 403
    assert money_state(store) == state
    assert count(store, "idempotency_keys") == 1  # only the transfer's key, nothing saved for Ravi


def test_funding_cannot_be_reversed(client, store, admin_token, asha):
    funding_id = 1  # Asha's starting balance was the first transaction
    assert store.get_transaction(funding_id)["kind"] == "funding"

    response = client.post(f"/transfers/{funding_id}/reversal", headers=auth(admin_token, "undo-1"))

    assert response.status_code == 404


def test_unknown_transfer_is_not_found(client, store, asha):
    response = client.post("/transfers/999/reversal", headers=auth(asha[0], "undo-1"))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.parametrize("key", [None, "", "   "])
def test_reversal_needs_idempotency_key(client, store, asha, transfer_id, key):
    state = money_state(store)

    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], key))

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "missing_idempotency_key"
    assert money_state(store) == state


def test_reversal_needs_valid_token(client, store, transfer_id):
    response = client.post(f"/transfers/{transfer_id}/reversal", headers=auth("not-a-real-token", "undo-1"))

    assert response.status_code == 401


@pytest.mark.parametrize("bad_id", ["0", "-1", "abc", str(2**63)])
def test_bad_transfer_id_is_rejected(client, store, asha, bad_id):
    response = client.post(f"/transfers/{bad_id}/reversal", headers=auth(asha[0], "undo-1"))

    assert response.status_code == 422


def test_reused_key_for_a_different_request_is_rejected(client, store, asha, ravi, transfer_id):
    second = {"from_wallet_id": asha[1], "to_wallet_id": ravi[1], "amount": 50}
    second_id = client.post("/transfers", json=second, headers=auth(asha[0], "transfer-2")).json()["transfer_id"]
    client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))
    state = money_state(store)

    response = client.post(f"/transfers/{second_id}/reversal", headers=auth(asha[0], "undo-1"))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "idempotency_key_reused"
    assert money_state(store) == state


# Acceptance criterion 3: attempts to edit or delete ledger records fail,
# including the indirect ways found in research (immutable-audit-trail-and-reversals note).

ENTRY_COLUMNS = "(id, transaction_id, wallet_id, direction, amount, prev_hash, hash, created_at)"


@pytest.mark.parametrize("sql", [
    "UPDATE ledger_entries SET amount = 1 WHERE id = 1",
    "DELETE FROM ledger_entries WHERE id = 1",
    "DELETE FROM ledger_entries",
    "UPDATE OR REPLACE ledger_entries SET amount = 1 WHERE id = 1",
    f"INSERT OR REPLACE INTO ledger_entries {ENTRY_COLUMNS} VALUES (1, 1, 1, 'debit', 1, 'x', 'y', 'now')",
    f"REPLACE INTO ledger_entries {ENTRY_COLUMNS} VALUES (1, 1, 1, 'debit', 1, 'x', 'y', 'now')",
    # REPLACE through the UNIQUE hash column instead of id.
    (
        f"INSERT OR REPLACE INTO ledger_entries {ENTRY_COLUMNS} "
        "SELECT 999, 1, 1, 'debit', 1, 'x', hash, 'now' FROM ledger_entries WHERE id = 1"
    ),
    (
        f"INSERT INTO ledger_entries {ENTRY_COLUMNS} VALUES (1, 1, 1, 'debit', 1, 'x', 'y', 'now') "
        "ON CONFLICT (id) DO UPDATE SET amount = 1"
    ),
    "UPDATE transactions SET kind = 'funding' WHERE id = 1",
    "DELETE FROM transactions WHERE id = 1",
    "REPLACE INTO transactions (id, kind) VALUES (1, 'funding')",
])
def test_ledger_records_cannot_be_edited_or_deleted(tmp_path, store, asha, transfer_id, sql):
    entries_before = rows(store, "SELECT * FROM ledger_entries ORDER BY id")
    transactions_before = rows(store, "SELECT * FROM transactions ORDER BY id")

    # A brand new connection from our own connect(), like any other code that opens the database.
    conn = connect(tmp_path / "test.db")
    try:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute(sql)
    finally:
        conn.close()

    assert rows(store, "SELECT * FROM ledger_entries ORDER BY id") == entries_before
    assert rows(store, "SELECT * FROM transactions ORDER BY id") == transactions_before


@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_api_has_no_way_to_edit_a_transfer(client, store, asha, transfer_id, method):
    state = money_state(store)

    response = client.request(method.upper(), f"/transfers/{transfer_id}", headers=auth(asha[0]))

    assert response.status_code == 405
    assert money_state(store) == state


# Acceptance criterion 4: a direct change to a past record is detected (ADR-0003).

def drop_triggers(store):
    """What an attacker with database access could do to get past FR-4.1."""
    store.conn.execute("DROP TRIGGER ledger_no_update")
    store.conn.execute("DROP TRIGGER ledger_no_delete")


def test_untouched_ledger_passes_the_check(client, store, asha, transfer_id):
    client.post(f"/transfers/{transfer_id}/reversal", headers=auth(asha[0], "undo-1"))

    assert find_tampered_entry(store) is None


def test_empty_ledger_passes_the_check(store):
    assert find_tampered_entry(store) is None


def test_edited_amount_is_detected(store, transfer_id):
    debit_id, credit_id = [entry["id"] for entry in store.get_entries(transfer_id)]
    drop_triggers(store)

    # A balanced edit: both legs changed by the same amount, so debits still equal credits.
    store.conn.execute("UPDATE ledger_entries SET amount = 900 WHERE id IN (?, ?)", (debit_id, credit_id))

    assert find_tampered_entry(store) == debit_id


def test_moved_money_to_another_wallet_is_detected(client, store, admin_token, transfer_id):
    _, meera_wallet = make_account(client, store, admin_token, "Meera", 0)
    credit_id = store.get_entries(transfer_id)[1]["id"]
    drop_triggers(store)

    store.conn.execute("UPDATE ledger_entries SET wallet_id = ? WHERE id = ?", (meera_wallet, credit_id))

    assert find_tampered_entry(store) == credit_id


def test_deleted_entry_is_detected(store, transfer_id):
    debit_id, credit_id = [entry["id"] for entry in store.get_entries(transfer_id)]
    drop_triggers(store)

    store.conn.execute("DELETE FROM ledger_entries WHERE id = ?", (debit_id,))

    # The next entry's prev_hash now points at an entry that is gone.
    assert find_tampered_entry(store) == credit_id


def test_edit_with_recomputed_hash_is_still_detected(store, transfer_id):
    """Fixing up the edited entry's own hash is not enough, because the next entry links to the old one."""
    debit_id = store.get_entries(transfer_id)[0]["id"]
    drop_triggers(store)
    entry = store.conn.execute("SELECT * FROM ledger_entries WHERE id = ?", (debit_id,)).fetchone()
    new_hash = entry_hash(entry["prev_hash"], entry["transaction_id"], entry["wallet_id"], "debit", 1, entry["created_at"])
    store.conn.execute("UPDATE ledger_entries SET amount = 1, hash = ? WHERE id = ?", (new_hash, debit_id))

    assert find_tampered_entry(store) == debit_id + 1
