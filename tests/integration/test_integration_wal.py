"""WAL mode (AGENTS.md storage rule, ADR-0004).

tests/test_storage.py already checks that our own connections report journal_mode=wal.
These tests check that WAL is really in use: it is saved in the database file, and a
reader with an open snapshot does not stop a writer from committing.
"""

import sqlite3

from app.ledger.transfers import make_transfer
from app.storage import SqliteStore


def test_wal_mode_is_saved_in_the_database_file(tmp_path, store, asha):
    # A plain connection that never runs PRAGMA journal_mode=WAL still sees it,
    # so WAL is a setting of the file and not just of our connections.
    plain = sqlite3.connect(tmp_path / "test.db")
    try:
        assert plain.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        plain.close()

    # The asha fixture wrote to the database, so the write-ahead log file exists.
    assert (tmp_path / "test.db-wal").exists()


def test_open_reader_does_not_block_a_writer(tmp_path, store, asha, ravi):
    # In the old rollback-journal mode, COMMIT has to wait until every reader is done.
    # In WAL mode the writer commits straight away and the reader keeps its old snapshot.
    reader = SqliteStore(tmp_path / "test.db")
    try:
        reader.conn.execute("BEGIN")
        assert reader.get_wallet(asha[1])["balance"] == 1000

        store.conn.execute("PRAGMA busy_timeout=0")  # fail at once instead of waiting
        status, _ = make_transfer(store, asha[0], "key-1", asha[1], ravi[1], 400)
        assert status == 201

        # Still inside its read transaction, so the reader sees the balance from before.
        assert reader.get_wallet(asha[1])["balance"] == 1000
        reader.conn.execute("COMMIT")
        assert reader.get_wallet(asha[1])["balance"] == 600
    finally:
        reader.close()
