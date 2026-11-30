"""System tests for FR-3 (race-safe concurrent transfers), checked only through the API.

Every request opens its own database connection (the parallel_api fixture), like
on a real server, so the requests really race. tests/test_fr3_concurrency.py covers
the exact numbers in the SRS and checks the ledger with its own SQL. These tests
cover other races, and always finish with the real GET /admin/reconcile check
(criterion 3).
"""

import pytest


def assert_ledger_ok(api):
    result = api.reconcile()
    assert result["balanced"] is True, result["problems"]


# Acceptance criteria 1 and 2: payments that only partly fit the balance.

@pytest.mark.parametrize("run", [1, 2, 3, 4, 5])
def test_eight_payments_of_30_from_100_only_three_succeed(parallel_api, run):
    api = parallel_api
    token, asha = api.open_account("Asha", [{"currency": "INR", "starting_balance": 100}])
    _, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 0}])

    responses = api.all_at_once([
        (lambda n=n: api.send(token, f"pay-{n}", asha["INR"], ravi["INR"], 30)) for n in range(8)
    ])

    for response in responses:
        api.assert_clean(response)
    codes = sorted(response.status_code for response in responses)
    assert codes == [201] * 3 + [409] * 5
    assert api.balance(asha["INR"]) == 10
    assert api.balance(ravi["INR"]) == 90
    assert_ledger_ok(api)


def test_retries_racing_with_their_own_first_try(parallel_api):
    """8 payments of 10 from 100, each sent twice at the same moment with the same key.
    All 8 should go through once each, leaving 20 (criterion 2 plus FR-2.3)."""
    api = parallel_api
    token, asha = api.open_account("Asha", [{"currency": "INR", "starting_balance": 100}])
    _, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 0}])

    calls = []
    for n in range(8):
        for _ in range(2):
            calls.append(lambda n=n: api.send(token, f"pay-{n}", asha["INR"], ravi["INR"], 10))
    responses = api.all_at_once(calls)

    for response in responses:
        api.assert_clean(response)
        assert response.status_code == 201
    assert len({response.json()["transfer_id"] for response in responses}) == 8
    assert api.balance(asha["INR"]) == 20
    assert api.balance(ravi["INR"]) == 80
    assert_ledger_ok(api)


# Acceptance criterion 3: no internal errors, and the ledger check passes afterwards.

def test_payments_in_a_circle_at_the_same_moment(parallel_api):
    """Asha pays Ravi, Ravi pays Meera and Meera pays Asha, several times, all at once.
    Money only moves around, so the total never changes and no wallet goes below zero."""
    api = parallel_api
    people = []
    for name in ("Asha", "Ravi", "Meera"):
        token, wallets = api.open_account(name, [{"currency": "INR", "starting_balance": 50}])
        people.append((token, wallets["INR"]))

    calls = []
    for n in range(4):
        for i, (token, wallet) in enumerate(people):
            _, next_wallet = people[(i + 1) % 3]
            calls.append(lambda token=token, wallet=wallet, to=next_wallet, n=n: api.send(token, f"c-{n}", wallet, to, 20))
    responses = api.all_at_once(calls)

    for response in responses:
        api.assert_clean(response)
        assert response.status_code in (201, 409)
    balances = [api.balance(wallet) for _, wallet in people]
    assert sum(balances) == 150
    assert all(balance >= 0 for balance in balances)
    assert_ledger_ok(api)


def test_reversal_racing_with_the_receiver_spending_the_money(parallel_api):
    """Ravi has exactly the 100 Asha sent him. At the same moment Asha reverses the
    transfer and Ravi spends the 100. Only one can win (FR-3.1 with BR-9)."""
    api = parallel_api
    asha_token, asha = api.open_account("Asha", [{"currency": "INR", "starting_balance": 100}])
    ravi_token, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 0}])
    _, meera = api.open_account("Meera", [{"currency": "INR", "starting_balance": 0}])
    transfer_id = api.send(asha_token, "t-1", asha["INR"], ravi["INR"], 100).json()["transfer_id"]

    reversal, spend = api.all_at_once([
        lambda: api.reverse(asha_token, "undo-1", transfer_id),
        lambda: api.send(ravi_token, "spend-1", ravi["INR"], meera["INR"], 100),
    ])

    api.assert_clean(reversal)
    api.assert_clean(spend)
    assert sorted([reversal.status_code, spend.status_code]) == [201, 409]
    assert api.balance(ravi["INR"]) == 0
    if reversal.status_code == 201:
        assert (api.balance(asha["INR"]), api.balance(meera["INR"])) == (100, 0)
    else:
        assert reversal.json()["error"]["code"] == "reversal_not_possible"
        assert (api.balance(asha["INR"]), api.balance(meera["INR"])) == (0, 100)
    assert_ledger_ok(api)


def test_many_accounts_opened_at_the_same_moment(parallel_api):
    """Every new wallet is funded from the same system wallet, so this is a race on one row."""
    api = parallel_api

    responses = api.all_at_once([
        (lambda n=n: api.client.post(
            "/accounts",
            json={"name": f"User {n}", "wallets": [{"currency": "INR", "starting_balance": 1000 + n}]},
            headers=api.headers(api.admin),
        ))
        for n in range(8)
    ])

    for response in responses:
        api.assert_clean(response)
        assert response.status_code == 201
    assert api.balance(api.system_wallet("INR")) == -sum(1000 + n for n in range(8))
    assert_ledger_ok(api)
