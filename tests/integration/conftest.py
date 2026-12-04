"""Fixtures for the integration tests. These call the ledger code with a real SQLite file database."""

import pytest

from app.ledger.wallets import create_account

TABLES = ["accounts", "wallets", "transactions", "ledger_entries", "idempotency_keys", "tokens"]


@pytest.fixture
def snapshot(store):
    """Returns a function that reads every row of every table, to check that nothing at all changed."""
    def read_everything():
        return {
            table: [tuple(row) for row in store.conn.execute(f"SELECT * FROM {table} ORDER BY rowid")]
            for table in TABLES
        }
    return read_everything


@pytest.fixture
def crash_on(monkeypatch, store):
    """Returns a function that makes store.<method> raise on its n-th call. Earlier calls work as normal."""
    def make_it_crash(method, call_number):
        real = getattr(store, method)
        calls = []

        def crashing(*args, **kwargs):
            calls.append(1)
            if len(calls) == call_number:
                raise RuntimeError(f"forced failure in {method}")
            return real(*args, **kwargs)

        monkeypatch.setattr(store, method, crashing)
    return make_it_crash


@pytest.fixture
def asha(store):
    """Asha's (account id, INR wallet id), with 1000 paise to start with."""
    created = create_account(store, "Asha", [{"currency": "INR", "starting_balance": 1000}])
    return created["account_id"], created["wallets"][0]["wallet_id"]


@pytest.fixture
def ravi(store):
    """Ravi's (account id, INR wallet id), with nothing in it."""
    created = create_account(store, "Ravi", [{"currency": "INR", "starting_balance": 0}])
    return created["account_id"], created["wallets"][0]["wallet_id"]
