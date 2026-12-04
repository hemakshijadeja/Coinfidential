"""Unit tests for money maths with integer minor units (TQ-6).

tests/test_storage.py already checks that store.credit() rejects 0, -5, 10.5, "100"
and True, so here we call check_amount() and the Pydantic models directly with
other values.
"""

from decimal import Decimal
from fractions import Fraction

import pytest
from pydantic import ValidationError

from app.api.schemas import MAX_AMOUNT, NewTransfer, NewWallet
from app.ledger.reconcile import add_to_totals, signed_amount
from app.storage.sqlite_store import check_amount


def test_million_additions_of_one_give_exactly_one_million():
    # TQ-6: adding 1 paisa a million times gives exactly 1,000,000, with no rounding.
    totals = {}
    for _ in range(1_000_000):
        add_to_totals(totals, "INR", {"direction": "credit", "amount": 1})

    assert totals["INR"]["credits"] == 1_000_000
    assert type(totals["INR"]["credits"]) is int


def test_floats_would_not_add_up_exactly():
    # TQ-6: this is why we never use floats. 0.1 rupees a million times is not exactly 100000.
    total = 0.0
    for _ in range(1_000_000):
        total += 0.1

    assert total != 100_000


def test_big_amounts_stay_exact():
    # TQ-6: Python ints never lose precision, even near the largest allowed amount.
    totals = {}
    add_to_totals(totals, "INR", {"direction": "debit", "amount": MAX_AMOUNT})
    add_to_totals(totals, "INR", {"direction": "debit", "amount": 1})

    assert totals["INR"]["debits"] == 1_000_000_000_001


def test_signed_amount_credit_adds_and_debit_takes_away():
    assert signed_amount({"direction": "credit", "amount": 250}) == 250
    assert signed_amount({"direction": "debit", "amount": 250}) == -250


@pytest.mark.parametrize("amount", [1, 100, MAX_AMOUNT])
def test_check_amount_accepts_whole_numbers(amount):
    check_amount(amount)  # does not raise


@pytest.mark.parametrize("amount", [10.0, 0.5, Decimal("100.50"), Decimal(100), Fraction(1, 2), None, False])
def test_check_amount_rejects_floats_and_fractions(amount):
    # TQ-6: 10.0 is a float even though it looks whole, so it is rejected too.
    with pytest.raises(ValueError):
        check_amount(amount)


@pytest.mark.parametrize("amount", [10.5, 10.0, 0.01, "100", True])
def test_transfer_model_rejects_non_integer_amount(amount):
    # TQ-6: StrictInt stops these before they reach the ledger.
    with pytest.raises(ValidationError):
        NewTransfer(from_wallet_id=1, to_wallet_id=2, amount=amount)


def test_transfer_model_keeps_integer_amount():
    body = NewTransfer(from_wallet_id=1, to_wallet_id=2, amount=1500)

    assert body.amount == 1500
    assert type(body.amount) is int


@pytest.mark.parametrize("balance", [99.99, 100.0, "100"])
def test_wallet_model_rejects_non_integer_starting_balance(balance):
    with pytest.raises(ValidationError):
        NewWallet(currency="INR", starting_balance=balance)
