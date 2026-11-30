"""System tests for FR-4 (immutable ledger and reversals), checked through the API.

tests/test_fr4_reversals.py checks most criteria by reading the database and only
tampers with transfer entries. These tests check what a client can see, and tamper
with fundings and reversals too.
"""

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


# Acceptance criterion 1: reversing a transfer of 100 restores both balances,
# and the original two records remain unchanged.

def test_both_sides_see_the_reversal_and_the_original(api, sent):
    asha_token, asha, ravi_token, ravi, transfer_id = sent
    original = api.transfer(transfer_id, asha_token).json()

    reversal = api.reverse(asha_token, "undo-1", transfer_id)

    assert reversal.status_code == 201
    body = reversal.json()
    assert (body["reverses"], body["amount"], body["currency"]) == (transfer_id, 100, "INR")
    assert api.balance(asha, asha_token) == 1000
    assert api.balance(ravi, ravi_token) == 0
    # The original transfer looks exactly the same, apart from now saying who reversed it.
    for token in (asha_token, ravi_token, api.admin):
        now = api.transfer(transfer_id, token).json()
        assert now == {**original, "reversed_by": body["reversal_id"]}
    assert api.reconcile()["balanced"] is True


def test_sender_can_spend_the_returned_money(api, sent):
    asha_token, asha, _, ravi, transfer_id = sent
    api.reverse(asha_token, "undo-1", transfer_id)

    response = api.send(asha_token, "t-2", asha, ravi, 1000)

    assert response.status_code == 201
    assert api.balance(asha) == 0
    assert api.reconcile()["balanced"] is True


def test_crash_during_reversal_then_retry(api, store, sent, monkeypatch):
    """FR-4 also moves money, so a crash halfway must leave no trace and a retry must work once."""
    asha_token, asha, _, ravi, transfer_id = sent
    real_credit = store.credit

    def crash(*args):
        raise RuntimeError("power cut")

    monkeypatch.setattr(store, "credit", crash)
    failed = api.reverse(asha_token, "undo-1", transfer_id)

    assert failed.status_code == 500
    assert "power cut" not in failed.text
    assert (api.balance(asha), api.balance(ravi)) == (900, 100)
    assert api.transfer(transfer_id).json()["reversed_by"] is None
    assert api.reconcile()["balanced"] is True

    monkeypatch.setattr(store, "credit", real_credit)
    retry = api.reverse(asha_token, "undo-1", transfer_id)
    again = api.reverse(asha_token, "undo-1", transfer_id)

    assert retry.status_code == 201
    assert again.json() == retry.json()
    assert (api.balance(asha), api.balance(ravi)) == (1000, 0)
    assert api.reconcile()["balanced"] is True


# Acceptance criterion 2: a second reversal of the same transfer is rejected.

def test_second_reversal_is_rejected_even_when_the_receiver_has_money_again(api, sent):
    """The refusal comes from "already reversed", not from the receiver being empty."""
    asha_token, asha, _, ravi, transfer_id = sent
    api.reverse(asha_token, "undo-1", transfer_id)
    rich_token, rich = api.open_account("Rich", [{"currency": "INR", "starting_balance": 5000}])
    assert api.send(rich_token, "gift", rich["INR"], ravi, 5000).status_code == 201

    second = api.reverse(asha_token, "undo-2", transfer_id)
    by_admin = api.reverse(api.admin, "undo-3", transfer_id)

    for response in (second, by_admin):
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "already_reversed"
    assert (api.balance(asha), api.balance(ravi)) == (1000, 5000)
    assert api.reconcile()["balanced"] is True


def test_same_amount_sent_again_is_a_new_transfer_that_can_be_reversed(api, sent):
    """"Once" means once per transfer, not once per pair of wallets."""
    asha_token, asha, _, ravi, transfer_id = sent
    api.reverse(asha_token, "undo-1", transfer_id)
    again = api.send(asha_token, "t-2", asha, ravi, 100).json()["transfer_id"]

    response = api.reverse(asha_token, "undo-2", again)

    assert again != transfer_id
    assert response.status_code == 201
    assert (api.balance(asha), api.balance(ravi)) == (1000, 0)


# Acceptance criterion 3: attempts to edit or delete ledger records fail.
# tests/test_fr4_reversals.py covers SQL tricks and PUT/PATCH/DELETE on /transfers/{id}.
# Here we try every other path a client could use.

@pytest.mark.parametrize("method, path", [
    ("PUT", "/transfers/{transfer_id}/reversal"),
    ("PATCH", "/transfers/{transfer_id}/reversal"),
    ("DELETE", "/transfers/{transfer_id}/reversal"),
    ("PUT", "/wallets/{wallet_id}"),
    ("PATCH", "/wallets/{wallet_id}"),
    ("DELETE", "/wallets/{wallet_id}"),
    ("PUT", "/accounts"),
    ("DELETE", "/accounts"),
    ("POST", "/wallets/{wallet_id}"),
    ("DELETE", "/transfers"),
])
def test_no_endpoint_can_change_past_records(api, sent, method, path):
    asha_token, asha, _, ravi, transfer_id = sent
    url = path.format(transfer_id=transfer_id, wallet_id=asha)

    for token in (asha_token, api.admin):
        response = api.client.request(method, url, headers=api.headers(token, "edit-1"), json={"balance": 10**9})
        assert response.status_code == 405
        assert response.json()["error"]["code"] == "method_not_allowed"

    assert (api.balance(asha), api.balance(ravi)) == (900, 100)
    assert api.transfer(transfer_id).json()["amount"] == 100
    assert api.reconcile()["balanced"] is True


# Acceptance criterion 4: a direct change to a past record is detected.
# tests/test_fr4_reversals.py edits transfer entries. Here we edit fundings and reversals.

def test_changed_time_on_a_funding_record_is_detected(api, store, sent):
    """Changing only the time moves no money, so only the hash chain can catch it."""
    drop_triggers(store)
    first = store.conn.execute("SELECT id FROM ledger_entries ORDER BY id LIMIT 1").fetchone()["id"]
    store.conn.execute("UPDATE ledger_entries SET created_at = '2000-01-01 00:00:00' WHERE id = ?", (first,))

    result = api.reconcile()

    assert result["balanced"] is False
    assert {"check": "hash_chain", "entry_id": first} in result["problems"]
    # No money moved, so none of the sum checks see it.
    found = {problem["check"] for problem in result["problems"]}
    assert found == {"hash_chain", "triggers"}


def test_redirected_reversal_record_is_detected(api, store, sent):
    """Someone points the reversal's credit at Ravi instead of Asha, and fixes both balances to match."""
    asha_token, asha, _, ravi, transfer_id = sent
    reversal_id = api.reverse(asha_token, "undo-1", transfer_id).json()["reversal_id"]
    drop_triggers(store)
    credit = store.conn.execute(
        "SELECT id FROM ledger_entries WHERE transaction_id = ? AND direction = 'credit'", (reversal_id,)
    ).fetchone()["id"]
    store.conn.execute("UPDATE ledger_entries SET wallet_id = ? WHERE id = ?", (ravi, credit))
    store.conn.execute("UPDATE wallets SET balance = 900 WHERE id = ?", (asha,))
    store.conn.execute("UPDATE wallets SET balance = 100 WHERE id = ?", (ravi,))

    result = api.reconcile()

    assert result["balanced"] is False
    assert {"check": "hash_chain", "entry_id": credit} in result["problems"]
