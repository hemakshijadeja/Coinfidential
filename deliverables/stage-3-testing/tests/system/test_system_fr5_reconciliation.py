"""System tests for FR-5 (ledger reconciliation) through GET /admin/reconcile.

tests/test_fr5_reconciliation.py covers the empty and correct ledgers, a changed user
balance, a missing credit record, and 300 checks against payments made below the API.
These tests cover the other cases, and run the 300 checks against real HTTP payments.
"""

import threading

import pytest


@pytest.fixture
def sent(api):
    """Asha (1000 INR) sends 100 to Ravi. Returns (asha token, asha wallet, ravi token, ravi wallet, transfer id)."""
    asha_token, asha = api.open_account("Asha", [{"currency": "INR", "starting_balance": 1000}])
    ravi_token, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 0}])
    response = api.send(asha_token, "t-1", asha["INR"], ravi["INR"], 100)
    assert response.status_code == 201
    return asha_token, asha["INR"], ravi_token, ravi["INR"], response.json()["transfer_id"]


def drop_triggers(store):
    """What an attacker with direct database access could do to get past FR-4.1."""
    store.conn.execute("DROP TRIGGER ledger_no_update")
    store.conn.execute("DROP TRIGGER ledger_no_delete")


def entry_id(store, transaction_id, direction):
    return store.conn.execute(
        "SELECT id FROM ledger_entries WHERE transaction_id = ? AND direction = ?", (transaction_id, direction)
    ).fetchone()["id"]


# Acceptance criterion 1: a correct ledger passes.

def test_ledger_passes_after_many_rejected_requests(api, store, sent, monkeypatch):
    """Rejected and crashed requests must leave no half-written records behind."""
    asha_token, asha, ravi_token, ravi, transfer_id = sent
    assert api.send(asha_token, "r-1", asha, ravi, 5000).status_code == 409  # not enough money
    assert api.send(asha_token, "r-2", ravi, asha, 10).status_code == 403  # not her wallet
    assert api.send(asha_token, "r-3", asha, asha, 10).status_code == 422  # to herself
    assert api.send(asha_token, "r-1", asha, ravi, 1).status_code == 422  # key reused
    assert api.reverse(ravi_token, "r-4", transfer_id).status_code == 403  # receiver cannot reverse
    assert api.send(ravi_token, "r-5", ravi, asha, 100).status_code == 201
    assert api.reverse(asha_token, "r-6", transfer_id).status_code == 409  # Ravi spent it
    monkeypatch.setattr(store, "save_idempotency", lambda *args: 1 / 0)
    assert api.send(asha_token, "r-7", asha, ravi, 10).status_code == 500  # crash
    monkeypatch.undo()

    result = api.reconcile()

    assert result["balanced"] is True
    assert result["problems"] == []
    assert (api.balance(asha), api.balance(ravi)) == (1000, 0)


# Acceptance criterion 2: a wrongly changed balance, and a transfer missing one of its
# two records, are both reported, with where the problem is.

def test_changed_system_wallet_balance_is_reported(api, store, sent):
    system_inr = api.system_wallet("INR")
    store.conn.execute("UPDATE wallets SET balance = 0 WHERE id = ?", (system_inr,))

    result = api.reconcile()

    assert result["balanced"] is False
    assert result["problems"] == [
        {"check": "wallet_balance", "wallet_id": system_inr, "stored_balance": 0, "ledger_balance": -1000}
    ]


def test_transfer_missing_its_debit_record_is_reported(api, store, sent):
    _, asha, _, _, transfer_id = sent
    debit = entry_id(store, transfer_id, "debit")
    drop_triggers(store)
    store.conn.execute("DELETE FROM ledger_entries WHERE id = ?", (debit,))

    problems = api.reconcile()["problems"]

    assert {"check": "transaction_balance", "transaction_id": transfer_id, "currency": "INR",
            "debits": 0, "credits": 100} in problems
    assert {"check": "wallet_balance", "wallet_id": asha, "stored_balance": 900, "ledger_balance": 1000} in problems
    assert {"check": "currency_totals", "currency": "INR", "debits": 1000, "credits": 1100} in problems


def test_reversal_missing_one_record_is_reported(api, store, sent):
    asha_token, _, _, ravi, transfer_id = sent
    reversal_id = api.reverse(asha_token, "undo-1", transfer_id).json()["reversal_id"]
    drop_triggers(store)
    store.conn.execute("DELETE FROM ledger_entries WHERE id = ?", (entry_id(store, reversal_id, "debit"),))

    problems = api.reconcile()["problems"]

    assert {"check": "transaction_balance", "transaction_id": reversal_id, "currency": "INR",
            "debits": 0, "credits": 100} in problems
    assert {"check": "wallet_balance", "wallet_id": ravi, "stored_balance": 0, "ledger_balance": 100} in problems


# Acceptance criterion 3: no false alarms in 300 checks run while payments are being made.

def test_no_false_alarms_in_300_checks_during_http_payments(parallel_api):
    api = parallel_api
    asha_token, asha = api.open_account("Asha", [{"currency": "INR", "starting_balance": 1000}])
    ravi_token, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 1000}])
    stop = threading.Event()
    statuses = []

    def pay_back_and_forth():
        number = 0
        while not stop.is_set():
            number += 1
            statuses.append(api.send(asha_token, f"a-{number}", asha["INR"], ravi["INR"], 3).status_code)
            statuses.append(api.send(ravi_token, f"r-{number}", ravi["INR"], asha["INR"], 2).status_code)
            # A short pause so the ledger does not grow so big that each check gets slow.
            stop.wait(0.05)

    payer = threading.Thread(target=pay_back_and_forth)
    payer.start()
    try:
        results = [api.reconcile() for _ in range(300)]
    finally:
        stop.set()
        payer.join()

    assert [result["problems"] for result in results if not result["balanced"]] == []
    # Payments really were happening during the checks.
    assert len(statuses) > 10
    assert set(statuses) == {201}
    assert api.balance(asha["INR"]) + api.balance(ravi["INR"]) == 2000
    assert api.reconcile()["balanced"] is True


# Acceptance criterion 4: regular users cannot run the check.

def test_users_cannot_see_problems_even_in_their_own_wallets(api, store, sent):
    asha_token, asha, ravi_token, _, _ = sent
    store.conn.execute("UPDATE wallets SET balance = 999999 WHERE id = ?", (asha,))

    for token in (asha_token, ravi_token):
        response = api.client.get("/admin/reconcile", headers=api.headers(token))
        assert response.status_code == 403
        assert set(response.json()) == {"error"}
        assert "999999" not in response.text

    # The admin still sees it, so the problem was really there.
    assert api.reconcile()["balanced"] is False
