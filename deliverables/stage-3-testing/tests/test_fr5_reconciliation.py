"""FR-5 (ledger reconciliation) tests, one group per acceptance criterion."""

import threading
import time

import pytest

from app.api.auth import issue_token
from app.ledger.reconcile import reconcile
from app.ledger.transfers import make_transfer
from app.storage import SqliteStore


def auth(token, key=None):
    headers = {"Authorization": f"Bearer {token}"}
    if key is not None:
        headers["Idempotency-Key"] = key
    return headers


def whole_database(store):
    """Every row of every table, so a test can check that nothing changed at all."""
    return list(store.conn.iterdump())


def checks_found(body):
    return {problem["check"] for problem in body["problems"]}


def drop_triggers(store):
    """What an attacker with database access could do to get past FR-4.1."""
    store.conn.execute("DROP TRIGGER ledger_no_update")
    store.conn.execute("DROP TRIGGER ledger_no_delete")


@pytest.fixture
def admin_token(store):
    return issue_token(store, "admin")


def make_account(client, store, admin_token, name, starting_balance, currency="INR"):
    """Create an account with one wallet and return (user token, wallet id)."""
    body = {"name": name, "wallets": [{"currency": currency, "starting_balance": starting_balance}]}
    response = client.post("/accounts", json=body, headers=auth(admin_token))
    assert response.status_code == 201
    created = response.json()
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


def run_check(client, admin_token):
    response = client.get("/admin/reconcile", headers=auth(admin_token))
    assert response.status_code == 200
    return response.json()


# Acceptance criterion 1: a correct ledger, and an empty one, both pass.

def test_empty_ledger_passes(client, admin_token):
    body = run_check(client, admin_token)

    assert body["balanced"] is True
    assert body["problems"] == []
    assert body["checked_at"].endswith("Z")


def test_correct_ledger_passes(client, store, admin_token, asha, ravi, transfer_id):
    # Some of everything: fundings in two currencies, transfers and a reversal.
    make_account(client, store, admin_token, "Meera", 500, currency="USD")
    back = {"from_wallet_id": ravi[1], "to_wallet_id": asha[1], "amount": 30}
    assert client.post("/transfers", json=back, headers=auth(ravi[0], "back-1")).status_code == 201
    second = {"from_wallet_id": asha[1], "to_wallet_id": ravi[1], "amount": 50}
    second_id = client.post("/transfers", json=second, headers=auth(asha[0], "transfer-2")).json()["transfer_id"]
    assert client.post(f"/transfers/{second_id}/reversal", headers=auth(asha[0], "undo-1")).status_code == 201

    body = run_check(client, admin_token)

    assert body["balanced"] is True
    assert body["problems"] == []


def test_check_works_without_the_api(store, transfer_id):
    result = reconcile(store)

    assert result["balanced"] is True
    assert result["problems"] == []


# Acceptance criterion 2: a wrongly changed balance, and a transfer missing one of
# its two records, are both reported.

def test_wrongly_changed_balance_is_reported(client, store, admin_token, asha, transfer_id):
    # wallets.balance has no trigger, so a bug or a bad manual fix could do this.
    store.conn.execute("UPDATE wallets SET balance = 950 WHERE id = ?", (asha[1],))

    body = run_check(client, admin_token)

    assert body["balanced"] is False
    assert body["problems"] == [
        {"check": "wallet_balance", "wallet_id": asha[1], "stored_balance": 950, "ledger_balance": 900}
    ]


def test_transfer_missing_one_record_is_reported(client, store, admin_token, asha, ravi, transfer_id):
    credit_id = store.get_entries(transfer_id)[1]["id"]
    drop_triggers(store)
    store.conn.execute("DELETE FROM ledger_entries WHERE id = ?", (credit_id,))

    body = run_check(client, admin_token)

    assert body["balanced"] is False
    problems = body["problems"]
    assert {"check": "currency_totals", "currency": "INR", "debits": 1100, "credits": 1000} in problems
    assert {
        "check": "transaction_balance", "transaction_id": transfer_id, "currency": "INR", "debits": 100, "credits": 0,
    } in problems
    # Ravi still has 100, but the ledger no longer shows him receiving it.
    assert {"check": "wallet_balance", "wallet_id": ravi[1], "stored_balance": 100, "ledger_balance": 0} in problems


def test_missing_record_in_the_middle_breaks_the_hash_chain(client, store, admin_token, asha, ravi, transfer_id):
    debit_id = store.get_entries(transfer_id)[0]["id"]
    drop_triggers(store)
    store.conn.execute("DELETE FROM ledger_entries WHERE id = ?", (debit_id,))

    body = run_check(client, admin_token)

    # The credit entry now links to an entry that is gone.
    assert {"check": "hash_chain", "entry_id": debit_id + 1} in body["problems"]


def test_balanced_edit_is_caught_by_the_hash_chain(client, store, admin_token, asha, ravi, transfer_id):
    """Both legs and both balances changed together, so only the hash chain can see it (ADR-0003)."""
    debit_id, credit_id = [entry["id"] for entry in store.get_entries(transfer_id)]
    drop_triggers(store)
    store.conn.execute("UPDATE ledger_entries SET amount = 300 WHERE id IN (?, ?)", (debit_id, credit_id))
    store.conn.execute("UPDATE wallets SET balance = 700 WHERE id = ?", (asha[1],))
    store.conn.execute("UPDATE wallets SET balance = 300 WHERE id = ?", (ravi[1],))

    body = run_check(client, admin_token)

    assert body["balanced"] is False
    assert {"check": "hash_chain", "entry_id": debit_id} in body["problems"]
    assert "wallet_balance" not in checks_found(body)
    assert "currency_totals" not in checks_found(body)


def test_mixed_currency_transaction_is_reported(client, store, admin_token, asha, transfer_id):
    """A debit in INR against a credit in USD of the same size (ADR-0001)."""
    _, usd_wallet = make_account(client, store, admin_token, "Meera", 0, currency="USD")
    credit_id = store.get_entries(transfer_id)[1]["id"]
    drop_triggers(store)
    store.conn.execute("UPDATE ledger_entries SET wallet_id = ? WHERE id = ?", (usd_wallet, credit_id))

    body = run_check(client, admin_token)

    found = checks_found(body)
    assert "currency_totals" in found
    assert "transaction_balance" in found


def test_dropped_trigger_is_reported(client, store, admin_token, transfer_id):
    store.conn.execute("DROP TRIGGER ledger_no_delete")

    body = run_check(client, admin_token)

    assert body["balanced"] is False
    assert body["problems"] == [{"check": "triggers", "trigger": "ledger_no_delete"}]


# FR-5.5: the check only reports problems and never changes any data.

def test_check_changes_nothing_on_a_correct_ledger(client, store, admin_token, transfer_id):
    before = whole_database(store)

    run_check(client, admin_token)

    assert whole_database(store) == before


def test_check_does_not_fix_a_faulty_ledger(client, store, admin_token, asha, transfer_id):
    store.conn.execute("UPDATE wallets SET balance = 950 WHERE id = ?", (asha[1],))
    before = whole_database(store)

    first = run_check(client, admin_token)
    second = run_check(client, admin_token)

    assert whole_database(store) == before
    assert first["problems"] == second["problems"]


# Acceptance criterion 3: no false alarms occur in 300 checks run while payments are being made.

def test_no_false_alarms_in_300_checks_during_payments(tmp_path, client, store, admin_token, asha, ravi, monkeypatch):
    asha_account = store.get_wallet(asha[1])["account_id"]
    ravi_account = store.get_wallet(ravi[1])["account_id"]
    stop = threading.Event()
    committed = []

    def make_payments():
        # Its own connection, like a second request on a real server.
        writer = SqliteStore(tmp_path / "test.db")
        number = 0
        try:
            while not stop.is_set():
                number += 1
                status, _ = make_transfer(writer, asha_account, f"to-ravi-{number}", asha[1], ravi[1], 1)
                committed.append(status)
                status, _ = make_transfer(writer, ravi_account, f"to-asha-{number}", ravi[1], asha[1], 1)
                committed.append(status)
                # A short pause so the ledger does not grow so big that the checks get slow.
                time.sleep(0.02)
        finally:
            writer.close()

    # Wait a little between reading the wallets and reading the entries, like the research
    # did, so a payment is very likely to commit in between. The snapshot must hide it.
    real_list_wallets = store.list_wallets

    def slow_list_wallets():
        wallets = real_list_wallets()
        time.sleep(0.001)
        return wallets

    monkeypatch.setattr(store, "list_wallets", slow_list_wallets)

    writer_thread = threading.Thread(target=make_payments)
    writer_thread.start()
    try:
        results = [run_check(client, admin_token) for _ in range(300)]
    finally:
        stop.set()
        writer_thread.join()

    false_alarms = [result["problems"] for result in results if not result["balanced"]]
    assert false_alarms == []
    # Make sure payments really were being made during the checks.
    assert len(committed) > 0
    assert all(status == 201 for status in committed)
    assert reconcile(store)["balanced"] is True


# Acceptance criterion 4: regular users cannot run the check.

def test_regular_user_cannot_run_the_check(client, asha):
    response = client.get("/admin/reconcile", headers=auth(asha[0]))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"
    assert "problems" not in response.json()


@pytest.mark.parametrize("headers", [
    {},
    {"Authorization": "Bearer not-a-real-token"},
    {"Authorization": "Basic abc"},
])
def test_check_needs_a_valid_token(client, headers):
    response = client.get("/admin/reconcile", headers=headers)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_token"


def test_expired_admin_token_is_rejected(client, store):
    expired = issue_token(store, "admin", hours=-1)

    response = client.get("/admin/reconcile", headers=auth(expired))

    assert response.status_code == 401


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
def test_check_cannot_be_called_with_other_methods(client, admin_token, method):
    response = client.request(method.upper(), "/admin/reconcile", headers=auth(admin_token))

    assert response.status_code == 405
