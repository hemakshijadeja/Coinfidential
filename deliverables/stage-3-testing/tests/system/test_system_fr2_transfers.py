"""System tests for FR-2 (idempotent transfers), checked only through the API.

tests/test_fr2_transfers.py covers each criterion by reading the database, and
runs its "eight at once" test below the API. These tests use HTTP for everything.
"""

import pytest


@pytest.fixture
def people(api):
    """Asha has 1000 INR. Ravi has an empty INR wallet."""
    asha_token, asha = api.open_account("Asha", [{"currency": "INR", "starting_balance": 1000}])
    ravi_token, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 0}])
    return asha_token, asha["INR"], ravi_token, ravi["INR"]


# Acceptance criterion 1: a valid transfer moves the exact amount and creates two matching ledger records.

def test_transfer_is_visible_to_both_sides(api, people):
    asha_token, asha, ravi_token, ravi = people

    sent = api.send(asha_token, "t-1", asha, ravi, 250)

    assert sent.status_code == 201
    transfer_id = sent.json()["transfer_id"]
    assert api.balance(asha, asha_token) == 750
    assert api.balance(ravi, ravi_token) == 250
    # The receiver can look the transfer up too, and sees the same amount.
    seen = api.transfer(transfer_id, ravi_token)
    assert seen.status_code == 200
    assert seen.json() == {
        "transfer_id": transfer_id, "from_wallet_id": asha, "to_wallet_id": ravi,
        "amount": 250, "currency": "INR", "reversed_by": None,
    }
    assert api.reconcile()["balanced"] is True


@pytest.mark.parametrize("amount", [1, 999, 1000])
def test_exact_amounts_at_the_edges(api, people, amount):
    """The smallest amount, and the whole balance, move exactly with no rounding (TQ-6)."""
    asha_token, asha, _, ravi = people

    assert api.send(asha_token, f"edge-{amount}", asha, ravi, amount).status_code == 201

    assert api.balance(asha) == 1000 - amount
    assert api.balance(ravi) == amount
    assert api.reconcile()["balanced"] is True


def test_many_small_transfers_add_up_exactly(api, people):
    asha_token, asha, ravi_token, ravi = people

    for number in range(50):
        assert api.send(asha_token, f"small-{number}", asha, ravi, 7).status_code == 201
    for number in range(10):
        assert api.send(ravi_token, f"back-{number}", ravi, asha, 3).status_code == 201

    assert api.balance(asha) == 1000 - 350 + 30
    assert api.balance(ravi) == 350 - 30
    assert api.reconcile()["balanced"] is True


# Acceptance criterion 2: sending the same request again returns the same result, and no money moves.

def test_retry_after_balance_changed_still_returns_first_result(api, people):
    """Even if the wallet has less money now, the retry gives the saved answer and moves nothing."""
    asha_token, asha, _, ravi = people
    first = api.send(asha_token, "t-1", asha, ravi, 600)
    assert api.send(asha_token, "t-2", asha, ravi, 400).status_code == 201

    retry = api.send(asha_token, "t-1", asha, ravi, 600)

    assert retry.status_code == 201
    assert retry.json() == first.json()
    assert api.balance(asha) == 0
    assert api.balance(ravi) == 1000


def test_retry_of_a_rejected_transfer_stays_rejected(api, people):
    """BR-6: one key gives one outcome, even after the wallet gets enough money."""
    asha_token, asha, _, ravi = people
    first = api.send(asha_token, "too-much", asha, ravi, 5000)
    assert first.status_code == 409
    # Someone else sends Asha enough to cover it.
    rich_token, rich = api.open_account("Rich", [{"currency": "INR", "starting_balance": 10000}])
    assert api.send(rich_token, "gift", rich["INR"], asha, 9000).status_code == 201

    retry = api.send(asha_token, "too-much", asha, ravi, 5000)

    assert retry.status_code == 409
    assert retry.json() == first.json()
    assert api.balance(asha) == 10000
    # A new key is how the client tries again for real.
    assert api.send(asha_token, "too-much-2", asha, ravi, 5000).status_code == 201


def test_key_with_spaces_around_it_counts_as_the_same_key(api, people):
    asha_token, asha, _, ravi = people
    first = api.send(asha_token, "t-1", asha, ravi, 100)

    retry = api.send(asha_token, "  t-1  ", asha, ravi, 100)

    assert retry.json() == first.json()
    assert api.balance(asha) == 900


# Acceptance criterion 3: reusing a key with a different amount is rejected.

def test_key_reused_for_different_amount_after_a_rejection(api, people):
    asha_token, asha, _, ravi = people
    assert api.send(asha_token, "k", asha, ravi, 5000).status_code == 409

    response = api.send(asha_token, "k", asha, ravi, 500)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "idempotency_key_reused"
    assert api.balance(asha) == 1000


def test_transfer_key_cannot_be_reused_for_a_reversal(api, people):
    """A key belongs to one request. Using it for a reversal must not undo or repeat anything."""
    asha_token, asha, _, ravi = people
    transfer_id = api.send(asha_token, "k", asha, ravi, 100).json()["transfer_id"]

    response = api.reverse(asha_token, "k", transfer_id)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "idempotency_key_reused"
    assert api.balance(asha) == 900
    assert api.transfer(transfer_id).json()["reversed_by"] is None


# Acceptance criterion 4: eight identical requests sent at the same moment give exactly one transfer.

def test_eight_identical_http_requests_make_one_transfer(parallel_api):
    api = parallel_api
    asha_token, asha = api.open_account("Asha", [{"currency": "INR", "starting_balance": 1000}])
    _, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 0}])

    responses = api.all_at_once([
        lambda: api.send(asha_token, "same-key", asha["INR"], ravi["INR"], 300) for _ in range(8)
    ])

    for response in responses:
        api.assert_clean(response)
        assert response.status_code == 201
    assert len({response.json()["transfer_id"] for response in responses}) == 1
    assert api.balance(asha["INR"]) == 700
    assert api.balance(ravi["INR"]) == 300
    assert api.reconcile()["balanced"] is True


# Acceptance criterion 5: if the system fails before finishing, a retry completes the transfer exactly once.

@pytest.mark.parametrize("step", ["credit", "save_idempotency"])
def test_crash_at_a_late_step_then_retry(api, store, people, monkeypatch, step):
    """tests/test_fr2_transfers.py crashes while writing ledger entries. Here the crash
    happens at other steps, including the very last write before COMMIT."""
    asha_token, asha, _, ravi = people
    real = getattr(store, step)

    def crash(*args):
        raise RuntimeError("power cut")

    monkeypatch.setattr(store, step, crash)
    failed = api.send(asha_token, "t-1", asha, ravi, 400)

    assert failed.status_code == 500
    assert failed.json()["error"]["code"] == "internal_error"
    assert "power cut" not in failed.text
    assert api.balance(asha) == 1000
    assert api.balance(ravi) == 0
    assert api.reconcile()["balanced"] is True

    monkeypatch.setattr(store, step, real)
    retry = api.send(asha_token, "t-1", asha, ravi, 400)
    again = api.send(asha_token, "t-1", asha, ravi, 400)

    assert retry.status_code == 201
    assert again.json() == retry.json()
    assert api.balance(asha) == 600
    assert api.balance(ravi) == 400
    assert api.reconcile()["balanced"] is True


# Acceptance criterion 6: 10^12 is accepted when funds allow, and any larger amount is rejected.

def test_largest_amount_without_enough_money_is_insufficient_funds(api, people):
    """10^12 is a valid amount, so the answer is 409 (not enough money), not 422 (bad amount)."""
    asha_token, asha, _, ravi = people

    response = api.send(asha_token, "big", asha, ravi, 10**12)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "insufficient_funds"
    assert api.balance(asha) == 1000


def test_over_limit_is_rejected_even_when_funds_allow(api):
    """A wallet can hold more than 10^12 in total, but one transfer still cannot be bigger."""
    token, rich = api.open_account("Rich", [{"currency": "INR", "starting_balance": 10**12}])
    giver_token, giver = api.open_account("Giver", [{"currency": "INR", "starting_balance": 10**12}])
    _, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 0}])
    assert api.send(giver_token, "gift", giver["INR"], rich["INR"], 10**12).status_code == 201
    assert api.balance(rich["INR"]) == 2 * 10**12

    too_big = api.send(token, "too-big", rich["INR"], ravi["INR"], 10**12 + 1)
    biggest = api.send(token, "biggest", rich["INR"], ravi["INR"], 10**12)

    assert too_big.status_code == 422
    assert biggest.status_code == 201
    assert api.balance(rich["INR"]) == 10**12
    assert api.balance(ravi["INR"]) == 10**12
    assert api.reconcile()["balanced"] is True


# FR-2.4 and BR-3 through the API: rejected transfers leave both balances alone.

def test_sending_to_a_wallet_in_another_currency_of_my_own_account(api):
    """Even between two wallets of the same person, a transfer stays in one currency."""
    token, wallets = api.open_account("Asha", [
        {"currency": "INR", "starting_balance": 1000},
        {"currency": "USD", "starting_balance": 0},
    ])

    response = api.send(token, "fx", wallets["INR"], wallets["USD"], 100)

    assert response.status_code == 422
    assert api.balance(wallets["INR"]) == 1000
    assert api.balance(wallets["USD"]) == 0
