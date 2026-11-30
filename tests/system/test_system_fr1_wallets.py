"""System tests for FR-1 (wallet initialization), checked only through the API.

tests/test_fr1_wallets.py reads the database to check each criterion. These tests
check the same criteria the way a client would see them, plus cases it does not cover.
"""

import pytest

ASHA_WALLETS = [
    {"currency": "INR", "starting_balance": 100000},
    {"currency": "USD", "starting_balance": 0},
]


def next_wallet_id(api):
    """Open a throwaway account and return the id after its wallet, so we can see if a wallet was created later."""
    _, wallets = api.open_account("Probe", [{"currency": "INR", "starting_balance": 0}])
    return wallets["INR"] + 1


def ledger_view(api):
    """What a client can learn about the money: both system wallets and the reconciliation result."""
    return api.balance(api.system_wallet("INR")), api.balance(api.system_wallet("USD")), api.reconcile()["balanced"]


# Acceptance criterion 1: 100,000 paise in INR and nothing in USD gives two wallets,
# backed by exactly two matching ledger records for the INR amount.

def test_new_user_sees_both_wallets_with_the_right_balances(api):
    token, wallets = api.open_account("Asha", ASHA_WALLETS)

    assert api.balance(wallets["INR"], token) == 100000
    assert api.balance(wallets["USD"], token) == 0
    # Both wallets belong to the same account.
    inr = api.client.get(f"/wallets/{wallets['INR']}", headers=api.headers(token)).json()
    usd = api.client.get(f"/wallets/{wallets['USD']}", headers=api.headers(token)).json()
    assert inr["account_id"] == usd["account_id"]
    assert (inr["currency"], usd["currency"]) == ("INR", "USD")


def test_starting_balance_is_matched_by_the_system_wallet(api):
    """The matching debit is visible as the INR system wallet going down by the same amount (FR-1.2)."""
    api.open_account("Asha", ASHA_WALLETS)

    assert api.balance(api.system_wallet("INR")) == -100000
    assert api.balance(api.system_wallet("USD")) == 0
    result = api.reconcile()
    assert result["balanced"] is True
    assert result["problems"] == []


def test_several_accounts_keep_the_ledger_balanced(api):
    api.open_account("Asha", ASHA_WALLETS)
    api.open_account("Ravi", [{"currency": "USD", "starting_balance": 2500}])
    api.open_account("Meera", [{"currency": "INR", "starting_balance": 1}, {"currency": "USD", "starting_balance": 10**12}])

    assert api.balance(api.system_wallet("INR")) == -100001
    assert api.balance(api.system_wallet("USD")) == -(10**12 + 2500)
    assert api.reconcile()["balanced"] is True


def test_account_with_only_empty_wallets_moves_no_money(api):
    token, wallets = api.open_account("Asha", [
        {"currency": "INR", "starting_balance": 0},
        {"currency": "USD", "starting_balance": 0},
    ])

    assert api.balance(wallets["INR"], token) == 0
    assert api.balance(wallets["USD"], token) == 0
    assert api.balance(api.system_wallet("INR")) == 0
    assert api.reconcile()["balanced"] is True


# Acceptance criterion 2: repeated currencies, or starting balances of -1, 10.5, "100"
# or true, are rejected and nothing is created.

@pytest.mark.parametrize("wallets", [
    # A good INR wallet next to a bad USD one: the good one must not be created either (FR-1.1).
    [{"currency": "INR", "starting_balance": 500}, {"currency": "USD", "starting_balance": -1}],
    [{"currency": "INR", "starting_balance": 500}, {"currency": "USD", "starting_balance": 10.5}],
    [{"currency": "INR", "starting_balance": 500}, {"currency": "USD", "starting_balance": "100"}],
    [{"currency": "INR", "starting_balance": 500}, {"currency": "USD", "starting_balance": True}],
    # The repeat is not next to the first one.
    [
        {"currency": "INR", "starting_balance": 500},
        {"currency": "USD", "starting_balance": 0},
        {"currency": "INR", "starting_balance": 0},
    ],
    [{"currency": "INR", "starting_balance": None}],
    [{"currency": "INR"}],
    [{"currency": "inr", "starting_balance": 500}],
])
def test_rejected_account_leaves_nothing_behind(api, wallets):
    first_free_id = next_wallet_id(api)
    before = ledger_view(api)

    response = api.client.post("/accounts", json={"name": "Asha", "wallets": wallets}, headers=api.headers(api.admin))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    # No wallet was created, not even the valid one, and no money moved.
    missing = api.client.get(f"/wallets/{first_free_id}", headers=api.headers(api.admin))
    assert missing.status_code == 404
    assert ledger_view(api) == before


def test_account_can_be_created_after_a_rejected_one(api):
    """A rejection does not leave anything half-done that blocks the corrected request."""
    bad = {"name": "Asha", "wallets": [{"currency": "INR", "starting_balance": 10.5}]}
    assert api.client.post("/accounts", json=bad, headers=api.headers(api.admin)).status_code == 422

    token, wallets = api.open_account("Asha", [{"currency": "INR", "starting_balance": 1050}])

    assert api.balance(wallets["INR"], token) == 1050
    assert api.reconcile()["balanced"] is True


# Acceptance criterion 3: requests without a valid token are rejected.

def test_changed_token_is_rejected(api):
    """A real admin token with one character changed must not work."""
    last = api.admin[-1]
    forged = api.admin[:-1] + ("A" if last != "A" else "B")
    before = ledger_view(api)

    response = api.client.post(
        "/accounts", json={"name": "Asha", "wallets": ASHA_WALLETS}, headers=api.headers(forged)
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_token"
    assert ledger_view(api) == before


def test_token_without_bearer_word_is_rejected(api):
    response = api.client.post(
        "/accounts", json={"name": "Asha", "wallets": ASHA_WALLETS}, headers={"Authorization": api.admin}
    )

    assert response.status_code == 401


def test_bad_body_without_token_gets_401_not_422(api):
    """Without a token, a client should not learn anything about what a valid body looks like."""
    response = api.client.post("/accounts", json={"wallets": "nonsense"})

    assert response.status_code == 401


def test_new_users_token_only_opens_their_own_wallets(api):
    asha_token, asha_wallets = api.open_account("Asha", ASHA_WALLETS)
    ravi_token, ravi_wallets = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 10}])

    assert api.client.get(f"/wallets/{ravi_wallets['INR']}", headers=api.headers(asha_token)).status_code == 403
    assert api.client.get(f"/wallets/{asha_wallets['USD']}", headers=api.headers(ravi_token)).status_code == 403
