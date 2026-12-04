"""Concurrency tests (FR-2, FR-3, FR-5) with real threads and the real SQLite file.

tests/test_fr3_concurrency.py sends its payments as HTTP requests. These tests go one
layer down: each thread opens its own SqliteStore connection to the same database
file and calls the ledger functions directly, so the race is on the BEGIN IMMEDIATE
lock itself (ADR-0004). After every test the FR-5 reconciliation check must pass.
"""

import threading
import time

import pytest

from app.ledger.reconcile import reconcile
from app.ledger.transfers import make_transfer
from app.ledger.wallets import create_account
from app.storage import SqliteStore


def open_inr_account(store, name, starting_balance):
    """Returns (account id, INR wallet id)."""
    created = create_account(store, name, [{"currency": "INR", "starting_balance": starting_balance}])
    return created["account_id"], created["wallets"][0]["wallet_id"]


def balance(store, wallet_id):
    return store.get_wallet(wallet_id)["balance"]


def run_at_once(db_path, jobs):
    """Run each job(store) in its own thread with its own connection, all starting together.

    Returns the results in the same order as the jobs. If any thread raised, the test fails.
    """
    stores = [SqliteStore(db_path) for _ in jobs]  # opened first, so only the jobs race
    start = threading.Barrier(len(jobs))
    results = [None] * len(jobs)
    errors = []

    def run(number):
        try:
            start.wait()
            results[number] = jobs[number](stores[number])
        except Exception as error:  # noqa: BLE001 - we report every error below
            errors.append(repr(error))

    threads = [threading.Thread(target=run, args=(number,)) for number in range(len(jobs))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    for own_store in stores:
        own_store.close()

    assert errors == []
    return results


def pay(account_id, key, from_wallet, to_wallet, amount):
    """A job for run_at_once() that makes one transfer and returns (status, body)."""
    return lambda own_store: make_transfer(own_store, account_id, key, from_wallet, to_wallet, amount)


# FR-3 criterion 1: 8 payments of 100 from a balance of 100. Exactly one wins, every time.

@pytest.mark.parametrize("run", [1, 2, 3, 4, 5])
def test_fr3_eight_payments_of_100_from_100_exactly_one_succeeds(tmp_path, store, run):
    asha_account, asha_wallet = open_inr_account(store, "Asha", 100)
    _, ravi_wallet = open_inr_account(store, "Ravi", 0)

    # A different key for each one, so these are 8 separate payments and not retries.
    jobs = [pay(asha_account, f"pay-{number}", asha_wallet, ravi_wallet, 100) for number in range(8)]
    results = run_at_once(tmp_path / "test.db", jobs)

    statuses = sorted(status for status, _ in results)
    assert statuses == [201] + [409] * 7
    assert balance(store, asha_wallet) == 0
    assert balance(store, ravi_wallet) == 100
    assert reconcile(store)["balanced"] is True


# FR-3: one wallet sends and receives at the same moment. No update may be lost.

def test_fr3_mixed_incoming_and_outgoing_on_one_wallet(tmp_path, store):
    asha_account, asha_wallet = open_inr_account(store, "Asha", 100)
    ravi_account, ravi_wallet = open_inr_account(store, "Ravi", 1000)
    meera_account, meera_wallet = open_inr_account(store, "Meera", 1000)

    # 4 outgoing payments of 30 (120 in total, more than Asha has at the start)
    # and 4 incoming payments of 20, so whether an outgoing one fits depends on the order.
    jobs = []
    for number in range(4):
        jobs.append(pay(asha_account, f"out-{number}", asha_wallet, ravi_wallet, 30))
    for number in range(2):
        jobs.append(pay(ravi_account, f"in-ravi-{number}", ravi_wallet, asha_wallet, 20))
        jobs.append(pay(meera_account, f"in-meera-{number}", meera_wallet, asha_wallet, 20))
    results = run_at_once(tmp_path / "test.db", jobs)

    outgoing = [status for status, _ in results[:4]]
    incoming = [status for status, _ in results[4:]]
    assert set(outgoing) <= {201, 409}
    assert incoming == [201] * 4  # Ravi and Meera always have enough
    sent = outgoing.count(201)
    # Asha could always pay at least 3 of the 4, because 3 * 30 = 90 fits in her first 100.
    assert sent >= 3

    assert balance(store, asha_wallet) == 100 - 30 * sent + 20 * 4
    assert balance(store, ravi_wallet) == 1000 + 30 * sent - 20 * 2
    assert balance(store, meera_wallet) == 1000 - 20 * 2
    assert reconcile(store)["balanced"] is True


# FR-2: 8 copies of the same request with the same idempotency key. Exactly one transfer.

def test_fr2_eight_requests_with_same_key_make_one_transfer(tmp_path, store):
    asha_account, asha_wallet = open_inr_account(store, "Asha", 1000)
    _, ravi_wallet = open_inr_account(store, "Ravi", 0)

    jobs = [pay(asha_account, "same-key", asha_wallet, ravi_wallet, 300) for _ in range(8)]
    results = run_at_once(tmp_path / "test.db", jobs)

    # Everyone gets the first answer back, with the same transfer id.
    assert all(status == 201 for status, _ in results)
    assert len({body["transfer_id"] for _, body in results}) == 1
    assert balance(store, asha_wallet) == 700
    assert balance(store, ravi_wallet) == 300
    transfers = store.conn.execute("SELECT COUNT(*) FROM transactions WHERE kind = 'transfer'").fetchone()[0]
    keys = store.conn.execute("SELECT COUNT(*) FROM idempotency_keys").fetchone()[0]
    assert transfers == 1
    assert keys == 1
    assert reconcile(store)["balanced"] is True


# FR-5 criterion 3: reconciliation run many times while payments happen gives no false alarms.

def test_fr5_no_false_alarms_while_payments_happen(tmp_path, store, monkeypatch):
    asha_account, asha_wallet = open_inr_account(store, "Asha", 1000)
    ravi_account, ravi_wallet = open_inr_account(store, "Ravi", 1000)
    stop = threading.Event()
    committed = []
    errors = []

    def keep_paying(account_id, from_wallet, to_wallet, name):
        writer = SqliteStore(tmp_path / "test.db")
        try:
            number = 0
            while not stop.is_set():
                status, _ = make_transfer(writer, account_id, f"{name}-{number}", from_wallet, to_wallet, 1)
                committed.append(status)
                number += 1
                time.sleep(0.002)  # keeps the ledger small so each check stays fast
        except Exception as error:  # noqa: BLE001 - reported below
            errors.append(repr(error))
        finally:
            writer.close()

    # Pause between reading the wallets and reading the entries, so a payment is very
    # likely to commit in between. The read snapshot must hide it (FR-5.3).
    real_list_wallets = store.list_wallets

    def slow_list_wallets():
        wallets = real_list_wallets()
        time.sleep(0.001)
        return wallets

    monkeypatch.setattr(store, "list_wallets", slow_list_wallets)

    writers = [
        threading.Thread(target=keep_paying, args=(asha_account, asha_wallet, ravi_wallet, "to-ravi")),
        threading.Thread(target=keep_paying, args=(ravi_account, ravi_wallet, asha_wallet, "to-asha")),
    ]
    for writer in writers:
        writer.start()
    try:
        payments_before = len(committed)
        results = [reconcile(store) for _ in range(200)]
        payments_during = len(committed) - payments_before
    finally:
        stop.set()
        for writer in writers:
            writer.join()

    assert errors == []
    false_alarms = [result["problems"] for result in results if not result["balanced"]]
    assert false_alarms == []
    # Make sure payments really were committing while the checks ran.
    assert payments_during > 0
    assert all(status == 201 for status in committed)
    assert balance(store, asha_wallet) + balance(store, ravi_wallet) == 2000
    assert reconcile(store)["balanced"] is True
