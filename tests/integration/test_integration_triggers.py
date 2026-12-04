"""FR-4.1: the ledger is append-only, even for connections that did not come from our code.

tests/test_fr4_reversals.py already tries many edits through our own connect(), which
turns recursive_triggers ON. Someone using the sqlite3 command line, a DB browser or
their own script gets a plain connection where it is OFF. Before defect D-01 was fixed,
INSERT OR REPLACE on such a connection quietly rewrote a ledger entry.
"""

import sqlite3

import pytest

from app.ledger.reconcile import reconcile
from app.ledger.reversals import make_reversal
from app.ledger.transfers import make_transfer

COLUMNS = "(id, transaction_id, wallet_id, direction, amount, prev_hash, hash, created_at)"


@pytest.fixture
def reversed_transfer(store, asha, ravi):
    """A transfer from Asha to Ravi that was then reversed, so every kind of row exists."""
    _, sent = make_transfer(store, asha[0], "send-1", asha[1], ravi[1], 400)
    status, _ = make_reversal(store, asha[0], False, "undo-1", sent["transfer_id"])
    assert status == 201


def read_ledger(store):
    entries = [tuple(row) for row in store.conn.execute("SELECT * FROM ledger_entries ORDER BY id")]
    transactions = [tuple(row) for row in store.conn.execute("SELECT * FROM transactions ORDER BY id")]
    return entries, transactions


@pytest.mark.parametrize("sql", [
    "UPDATE ledger_entries SET amount = 1 WHERE id = 1",
    "DELETE FROM ledger_entries WHERE id = 1",
    # The indirect ways: REPLACE deletes the old row and inserts a new one.
    f"INSERT OR REPLACE INTO ledger_entries {COLUMNS} VALUES (1, 1, 1, 'debit', 999, 'x', 'y', 'now')",
    f"REPLACE INTO ledger_entries {COLUMNS} VALUES (1, 1, 1, 'debit', 999, 'x', 'y', 'now')",
    # REPLACE that clashes on the UNIQUE hash column instead of the id.
    (
        f"INSERT OR REPLACE INTO ledger_entries {COLUMNS} SELECT 999, 1, 1, 'debit', 999, 'x', hash, 'now' "
        "FROM ledger_entries WHERE id = 1"
    ),
    "UPDATE transactions SET kind = 'funding' WHERE id = 1",
    "DELETE FROM transactions WHERE id = 1",
    "REPLACE INTO transactions (id, kind) VALUES (1, 'transfer')",
    # REPLACE that clashes on UNIQUE(reverses), which would delete the existing reversal.
    (
        "REPLACE INTO transactions (id, kind, reverses) "
        "SELECT 999, 'reversal', reverses FROM transactions WHERE kind = 'reversal'"
    ),
])
def test_fr4_plain_connection_cannot_change_ledger(tmp_path, store, reversed_transfer, sql):
    before = read_ledger(store)

    plain = sqlite3.connect(tmp_path / "test.db")
    try:
        # Make sure this really is the risky case: a connection with recursive_triggers OFF.
        assert plain.execute("PRAGMA recursive_triggers").fetchone()[0] == 0
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            plain.execute(sql)
        plain.commit()
    finally:
        plain.close()

    assert read_ledger(store) == before
    assert reconcile(store)["balanced"] is True


@pytest.mark.parametrize("trigger", ["ledger_no_replace", "transactions_no_replace"])
def test_fr4_dropped_replace_trigger_is_reported(store, reversed_transfer, trigger):
    store.conn.execute(f"DROP TRIGGER {trigger}")

    result = reconcile(store)

    assert result["balanced"] is False
    assert {"check": "triggers", "trigger": trigger} in result["problems"]
