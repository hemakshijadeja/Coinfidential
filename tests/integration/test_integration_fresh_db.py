"""TQ-5: every test gets its own fresh SQLite file database from the store fixture."""

import pytest

from app.ledger.transfers import make_transfer
from app.ledger.wallets import create_account

# Filled in as the tests below run, so a later run can see what earlier runs used.
paths_seen = []


def database_file(store):
    """The file the store's connection has open. An empty string would mean :memory:."""
    return store.conn.execute("PRAGMA database_list").fetchone()["file"]


@pytest.mark.parametrize("run", [1, 2, 3])
def test_tq5_each_test_starts_with_a_fresh_database(tmp_path, store, run):
    # A fresh database has only the two system accounts and wallets (INR and USD), and no money moved.
    assert store.conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 2
    assert store.conn.execute("SELECT COUNT(*) FROM wallets").fetchone()[0] == 2
    assert store.conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0
    assert store.conn.execute("SELECT COUNT(*) FROM ledger_entries").fetchone()[0] == 0
    assert store.conn.execute("SELECT COUNT(*) FROM idempotency_keys").fetchone()[0] == 0

    # It is a real file in this test's own temporary folder, not :memory: and not a shared file.
    path = database_file(store)
    assert path != ""
    assert path == str(tmp_path / "test.db")
    assert path not in paths_seen
    paths_seen.append(path)

    # Now leave data behind. If the next run got the same database, its checks above would fail.
    asha = create_account(store, "Asha", [{"currency": "INR", "starting_balance": 1000}])
    ravi = create_account(store, "Ravi", [{"currency": "INR", "starting_balance": 0}])
    status, _ = make_transfer(
        store, asha["account_id"], "same-key-every-run",
        asha["wallets"][0]["wallet_id"], ravi["wallets"][0]["wallet_id"], 100,
    )
    assert status == 201
