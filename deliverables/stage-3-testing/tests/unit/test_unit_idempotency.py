"""Unit tests for idempotency key fingerprints (TQ-1).

tests/test_fr2_transfers.py::test_request_hash_changes_with_the_request already checks
the basic same / different amount / swapped wallets cases for request_hash(). These
tests cover the rest: the format, many amounts, and the reversal fingerprint.
"""

import hashlib
import json

from app.ledger.reversals import reversal_request_hash
from app.ledger.transfers import request_hash


def test_fingerprint_is_a_sha256_hex_string():
    fingerprint = request_hash(1, 2, 100)

    assert len(fingerprint) == 64
    assert all(c in "0123456789abcdef" for c in fingerprint)


def test_fingerprint_does_not_change_between_runs():
    # The saved hash in the database must still match after the server restarts,
    # so it must not depend on anything random. We work it out by hand here.
    text = json.dumps({"amount": 100, "from_wallet_id": 1, "to_wallet_id": 2})
    expected = hashlib.sha256(text.encode("utf-8")).hexdigest()

    assert request_hash(1, 2, 100) == expected


def test_every_amount_gives_a_different_fingerprint():
    # TQ-1: a retry with a different amount must never look like the same request.
    fingerprints = {request_hash(1, 2, amount) for amount in range(1, 1001)}

    assert len(fingerprints) == 1000


def test_amount_one_paisa_off_gives_a_different_fingerprint():
    assert request_hash(1, 2, 1_000_000) != request_hash(1, 2, 999_999)


def test_wallet_ids_cannot_run_together():
    # 1 -> 12 and 11 -> 2 would both be "112" if the numbers were just glued together.
    assert request_hash(1, 12, 100) != request_hash(11, 2, 100)


def test_same_reversal_gives_the_same_fingerprint():
    assert reversal_request_hash(5) == reversal_request_hash(5)


def test_different_reversal_gives_a_different_fingerprint():
    assert reversal_request_hash(5) != reversal_request_hash(6)


def test_reversal_fingerprint_never_matches_a_transfer_fingerprint():
    # The same key used for a transfer and then a reversal must be caught as reused.
    transfer_fingerprints = {request_hash(1, 2, amount) for amount in range(1, 101)}

    assert reversal_request_hash(1) not in transfer_fingerprints
    assert reversal_request_hash(2) not in transfer_fingerprints
