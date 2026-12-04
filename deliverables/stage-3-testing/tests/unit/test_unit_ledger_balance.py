"""Unit tests for the ledger balance check: total debits must equal total credits (TQ-1).

These call the helpers in app/ledger/reconcile.py directly with plain dicts, so no
database is needed. The full reconcile() check is tested in tests/test_fr5_reconciliation.py.
"""

from app.ledger.reconcile import add_to_totals, signed_amount


def entry(direction, amount):
    return {"direction": direction, "amount": amount}


def test_balanced_transfer_has_equal_debits_and_credits():
    # TQ-1: a transfer of 500 is one debit of 500 and one credit of 500.
    totals = {}
    add_to_totals(totals, "INR", entry("debit", 500))
    add_to_totals(totals, "INR", entry("credit", 500))

    assert totals["INR"] == {"debits": 500, "credits": 500}


def test_balanced_transfer_signed_amounts_add_up_to_zero():
    entries = [entry("debit", 500), entry("credit", 500)]

    assert sum(signed_amount(e) for e in entries) == 0


def test_one_sided_transfer_is_not_balanced():
    # TQ-1: a missing credit leaves the totals unequal.
    totals = {}
    add_to_totals(totals, "INR", entry("debit", 500))

    assert totals["INR"]["debits"] != totals["INR"]["credits"]


def test_unequal_amounts_are_not_balanced():
    totals = {}
    add_to_totals(totals, "INR", entry("debit", 500))
    add_to_totals(totals, "INR", entry("credit", 499))

    assert totals["INR"] == {"debits": 500, "credits": 499}


def test_many_transactions_stay_balanced():
    # Fund 1000, transfer 300, reverse the 300. Debits and credits still match.
    totals = {}
    for amount in [1000, 300, 300]:
        add_to_totals(totals, "INR", entry("debit", amount))
        add_to_totals(totals, "INR", entry("credit", amount))

    assert totals["INR"] == {"debits": 1600, "credits": 1600}


def test_currencies_are_counted_separately():
    # A USD debit must not cancel out an INR credit (ADR-0001).
    totals = {}
    add_to_totals(totals, "USD", entry("debit", 100))
    add_to_totals(totals, "INR", entry("credit", 100))

    assert totals["USD"] == {"debits": 100, "credits": 0}
    assert totals["INR"] == {"debits": 0, "credits": 100}


def test_transactions_are_counted_separately():
    # Two half-broken transactions must not hide each other, so each one is checked on its own.
    totals = {}
    add_to_totals(totals, (1, "INR"), entry("debit", 100))
    add_to_totals(totals, (2, "INR"), entry("credit", 100))

    assert totals[(1, "INR")]["debits"] != totals[(1, "INR")]["credits"]
    assert totals[(2, "INR")]["debits"] != totals[(2, "INR")]["credits"]
