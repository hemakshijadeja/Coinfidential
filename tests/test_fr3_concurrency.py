"""FR-3 (race-safe concurrent transfers) tests, one group per acceptance criterion.

The payments are real HTTP requests sent from 8 threads at the same moment. Each
request opens its own connection to the same database file, like on a real
server, so they really do race each other (ADR-0004).
"""

import threading

import pytest
from fastapi.testclient import TestClient

from app.api.auth import issue_token
from app.api.deps import get_store
from app.main import app
from app.storage import SqliteStore, sqlite_store
from app.storage.sqlite_store import GENESIS_HASH, entry_hash


def auth(token, key):
    return {"Authorization": f"Bearer {token}", "Idempotency-Key": key}


def count(store, table):
    return store.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def balance(store, wallet_id):
    return store.get_wallet(wallet_id)["balance"]


def money_state(store):
    """Everything a transfer could change, so tests can check that nothing moved."""
    balances = [tuple(row) for row in store.conn.execute("SELECT id, balance FROM wallets ORDER BY id")]
    return balances, count(store, "transactions"), count(store, "ledger_entries")


def check_ledger(store):
    """Our own ledger check, until FR-5 adds the real one."""
    # Every transaction has total debits equal to total credits (BR-1).
    rows = store.conn.execute(
        "SELECT transaction_id, "
        "SUM(CASE WHEN direction = 'debit' THEN amount ELSE 0 END) AS debits, "
        "SUM(CASE WHEN direction = 'credit' THEN amount ELSE 0 END) AS credits "
        "FROM ledger_entries GROUP BY transaction_id"
    ).fetchall()
    for row in rows:
        assert row["debits"] == row["credits"], f"transaction {row['transaction_id']} is not balanced"

    # Every wallet's balance matches its ledger entries, so no payment was lost.
    rows = store.conn.execute(
        "SELECT wallets.id, wallets.balance, accounts.is_system, "
        "COALESCE(SUM(CASE WHEN direction = 'credit' THEN amount ELSE -amount END), 0) AS from_ledger "
        "FROM wallets "
        "JOIN accounts ON accounts.id = wallets.account_id "
        "LEFT JOIN ledger_entries ON ledger_entries.wallet_id = wallets.id "
        "GROUP BY wallets.id"
    ).fetchall()
    for row in rows:
        assert row["balance"] == row["from_ledger"], f"wallet {row['id']} does not match the ledger"
        # Only system wallets may go negative (FR-3.2, BR-2).
        if not row["is_system"]:
            assert row["balance"] >= 0, f"wallet {row['id']} went below zero"

    # The hash chain is unbroken (ADR-0003).
    prev_hash = GENESIS_HASH
    for row in store.conn.execute("SELECT * FROM ledger_entries ORDER BY id"):
        assert row["prev_hash"] == prev_hash
        assert row["hash"] == entry_hash(
            prev_hash, row["transaction_id"], row["wallet_id"], row["direction"], row["amount"], row["created_at"]
        )
        prev_hash = row["hash"]


def assert_no_internal_errors(responses):
    """Every payment either went through or was cleanly rejected (criterion 3)."""
    for response in responses:
        assert response.status_code in (201, 409), response.text
        if response.status_code == 409:
            assert response.json()["error"]["code"] == "insufficient_funds"
        assert "sqlite" not in response.text.lower()
        assert "locked" not in response.text.lower()


@pytest.fixture
def client(tmp_path, store):
    """Like the client in conftest.py, but each request gets its own connection to the test database."""
    db_path = tmp_path / "test.db"

    def own_store():
        request_store = SqliteStore(db_path)
        try:
            yield request_store
        finally:
            request_store.close()

    app.dependency_overrides[get_store] = own_store
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def make_account(client, store, name, starting_balance):
    """Create an account with one INR wallet. Returns (user token, wallet id)."""
    admin_token = issue_token(store, "admin")
    body = {"name": name, "wallets": [{"currency": "INR", "starting_balance": starting_balance}]}
    response = client.post("/accounts", json=body, headers={"Authorization": f"Bearer {admin_token}"})
    assert response.status_code == 201
    created = response.json()
    return issue_token(store, "user", created["account_id"]), created["wallets"][0]["wallet_id"]


def send_at_once(client, payments):
    """Send each (token, key, body) payment from its own thread, all at the same moment."""
    start = threading.Barrier(len(payments))
    responses = [None] * len(payments)

    def send(number, token, key, body):
        start.wait()
        responses[number] = client.post("/transfers", json=body, headers=auth(token, key))

    threads = [threading.Thread(target=send, args=(number, *payment)) for number, payment in enumerate(payments)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return responses


# Acceptance criterion 1: eight payments of 100 from a balance of 100 give exactly one
# success and a final balance of 0, every time in five test runs.

@pytest.mark.parametrize("run", [1, 2, 3, 4, 5])
def test_eight_payments_of_100_from_100_only_one_succeeds(client, store, run):
    asha_token, asha_wallet = make_account(client, store, "Asha", 100)
    _, ravi_wallet = make_account(client, store, "Ravi", 0)
    transfers_before = count(store, "transactions")
    body = {"from_wallet_id": asha_wallet, "to_wallet_id": ravi_wallet, "amount": 100}

    # A different key for each payment, so these are 8 separate payments and not retries.
    responses = send_at_once(client, [(asha_token, f"pay-{number}", body) for number in range(8)])

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201] + [409] * 7
    assert balance(store, asha_wallet) == 0
    assert balance(store, ravi_wallet) == 100
    assert count(store, "transactions") == transfers_before + 1
    assert_no_internal_errors(responses)
    check_ledger(store)


# Acceptance criterion 2: eight payments of 10 from a balance of 100 all succeed, leaving 20.

def test_eight_payments_of_10_from_100_all_succeed(client, store):
    asha_token, asha_wallet = make_account(client, store, "Asha", 100)
    _, ravi_wallet = make_account(client, store, "Ravi", 0)
    body = {"from_wallet_id": asha_wallet, "to_wallet_id": ravi_wallet, "amount": 10}

    responses = send_at_once(client, [(asha_token, f"pay-{number}", body) for number in range(8)])

    assert all(response.status_code == 201 for response in responses)
    assert len({response.json()["transfer_id"] for response in responses}) == 8
    assert balance(store, asha_wallet) == 20
    assert balance(store, ravi_wallet) == 80
    assert_no_internal_errors(responses)
    check_ledger(store)


# Acceptance criterion 3: no user ever sees an internal database error, and the ledger
# check passes afterwards. The two tests above also check this for every response.

def test_incoming_and_outgoing_payments_at_once(client, store):
    # The brief says "incoming/outgoing", so both wallets send and receive at the same time.
    asha_token, asha_wallet = make_account(client, store, "Asha", 100)
    ravi_token, ravi_wallet = make_account(client, store, "Ravi", 100)
    to_ravi = {"from_wallet_id": asha_wallet, "to_wallet_id": ravi_wallet, "amount": 30}
    to_asha = {"from_wallet_id": ravi_wallet, "to_wallet_id": asha_wallet, "amount": 30}
    payments = []
    for number in range(4):
        payments.append((asha_token, f"to-ravi-{number}", to_ravi))
        payments.append((ravi_token, f"to-asha-{number}", to_asha))

    responses = send_at_once(client, payments)

    assert_no_internal_errors(responses)
    sent_by_asha = sum(1 for response in responses[0::2] if response.status_code == 201)
    sent_by_ravi = sum(1 for response in responses[1::2] if response.status_code == 201)
    assert balance(store, asha_wallet) == 100 - 30 * sent_by_asha + 30 * sent_by_ravi
    assert balance(store, ravi_wallet) == 100 - 30 * sent_by_ravi + 30 * sent_by_asha
    check_ledger(store)


def test_busy_database_asks_client_to_retry_and_changes_nothing(client, store, tmp_path, monkeypatch):
    asha_token, asha_wallet = make_account(client, store, "Asha", 100)
    _, ravi_wallet = make_account(client, store, "Ravi", 0)
    body = {"from_wallet_id": asha_wallet, "to_wallet_id": ravi_wallet, "amount": 40}
    before = money_state(store)

    # Another connection holds the write lock for longer than the busy timeout.
    blocker = SqliteStore(tmp_path / "test.db")
    monkeypatch.setattr(sqlite_store, "BUSY_TIMEOUT_MS", 100)
    try:
        with blocker.write_transaction():
            response = client.post("/transfers", json=body, headers=auth(asha_token, "pay-1"))
    finally:
        blocker.close()

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "busy"
    assert "sqlite" not in response.text.lower()
    assert "locked" not in response.text.lower()
    assert money_state(store) == before
    # The busy reply is not saved under the key, so the same key can be retried.
    assert count(store, "idempotency_keys") == 0

    retry = client.post("/transfers", json=body, headers=auth(asha_token, "pay-1"))
    again = client.post("/transfers", json=body, headers=auth(asha_token, "pay-1"))

    assert retry.status_code == 201
    assert again.json() == retry.json()
    assert balance(store, asha_wallet) == 60
    assert balance(store, ravi_wallet) == 40
    check_ledger(store)
