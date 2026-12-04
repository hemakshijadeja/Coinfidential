"""NFR-1: a money movement either commits completely or leaves no trace.

We force a failure at each step of a transfer, a reversal and a wallet creation,
then check that every table is exactly as it was before. We also check that the
connection is not left inside an open transaction.

Some steps are already crashed in other files, so they are not repeated here:
- transfer at the 2nd add_entry: tests/test_fr2_transfers.py
- transfer at credit and save_idempotency: tests/system/test_system_fr2_transfers.py
- reversal at credit: tests/system/test_system_fr4_reversals.py
- wallet creation at the 2nd create_wallet: tests/test_fr1_wallets.py
"""

import sqlite3

import pytest

from app.errors import StoreError
from app.ledger.reversals import make_reversal
from app.ledger.transfers import make_transfer
from app.ledger.wallets import create_account


class CommitFails:
    """Wraps the real connection, but COMMIT fails like a full disk would."""

    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, *args):
        if sql == "COMMIT":
            raise sqlite3.OperationalError("disk I/O error")
        return self.conn.execute(sql, *args)

    def __getattr__(self, name):
        return getattr(self.conn, name)


def check_nothing_changed(store, before, snapshot):
    assert snapshot() == before
    assert not store.conn.in_transaction


# Transfer (FR-2). The steps in the order make_transfer() runs them.

@pytest.mark.parametrize("method, call_number", [
    ("get_idempotency", 1),
    ("get_wallet", 1),  # sender
    ("get_wallet", 2),  # receiver
    ("debit", 1),
    ("add_transaction", 1),
    ("add_entry", 1),  # the debit entry
])
def test_nfr1_transfer_failure_at_each_step_leaves_no_trace(store, asha, ravi, snapshot, crash_on, method, call_number):
    before = snapshot()
    crash_on(method, call_number)

    with pytest.raises(RuntimeError, match="forced failure"):
        make_transfer(store, asha[0], "key-1", asha[1], ravi[1], 400)

    check_nothing_changed(store, before, snapshot)


def test_nfr1_transfer_failure_at_commit_leaves_no_trace(store, asha, ravi, snapshot):
    before = snapshot()
    real_conn = store.conn
    store.conn = CommitFails(real_conn)

    with pytest.raises(StoreError):
        make_transfer(store, asha[0], "key-1", asha[1], ravi[1], 400)

    store.conn = real_conn
    check_nothing_changed(store, before, snapshot)


# Reversal (FR-4). The steps in the order make_reversal() runs them.

@pytest.fixture
def transfer_id(store, asha, ravi):
    status, body = make_transfer(store, asha[0], "send-1", asha[1], ravi[1], 400)
    assert status == 201
    return body["transfer_id"]


@pytest.mark.parametrize("method, call_number", [
    ("get_transaction", 1),
    ("get_entries", 1),
    ("get_wallet", 1),
    ("get_idempotency", 1),
    ("get_reversal_id", 1),
    ("debit", 1),
    ("add_transaction", 1),
    ("add_entry", 1),
    ("add_entry", 2),
    ("save_idempotency", 1),
])
def test_nfr1_reversal_failure_at_each_step_leaves_no_trace(
    store, asha, transfer_id, snapshot, crash_on, method, call_number
):
    before = snapshot()
    crash_on(method, call_number)

    with pytest.raises(RuntimeError, match="forced failure"):
        make_reversal(store, asha[0], False, "undo-1", transfer_id)

    check_nothing_changed(store, before, snapshot)


def test_nfr1_reversal_failure_at_commit_leaves_no_trace(store, asha, transfer_id, snapshot):
    before = snapshot()
    real_conn = store.conn
    store.conn = CommitFails(real_conn)

    with pytest.raises(StoreError):
        make_reversal(store, asha[0], False, "undo-1", transfer_id)

    store.conn = real_conn
    check_nothing_changed(store, before, snapshot)


# Wallet creation (FR-1). Two funded wallets, so the INR wallet is done before the USD one starts.

TWO_WALLETS = [
    {"currency": "INR", "starting_balance": 500},
    {"currency": "USD", "starting_balance": 300},
]


@pytest.mark.parametrize("method, call_number", [
    ("create_account", 1),
    ("create_wallet", 1),
    ("system_wallet_id", 1),
    ("add_transaction", 1),
    ("debit", 1),
    ("credit", 1),
    ("add_entry", 1),
    ("add_entry", 2),
    ("add_entry", 4),  # the very last write, for the USD wallet
])
def test_nfr1_wallet_creation_failure_at_each_step_leaves_no_trace(store, snapshot, crash_on, method, call_number):
    before = snapshot()
    crash_on(method, call_number)

    with pytest.raises(RuntimeError, match="forced failure"):
        create_account(store, "Meera", TWO_WALLETS)

    check_nothing_changed(store, before, snapshot)


def test_nfr1_wallet_creation_failure_at_commit_leaves_no_trace(store, snapshot):
    before = snapshot()
    real_conn = store.conn
    store.conn = CommitFails(real_conn)

    with pytest.raises(StoreError):
        create_account(store, "Meera", TWO_WALLETS)

    store.conn = real_conn
    check_nothing_changed(store, before, snapshot)
