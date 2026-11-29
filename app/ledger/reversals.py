"""FR-4: undo a transfer with a reversal. The original records are never changed.

A reversal always moves back the full amount, and each transfer can be reversed
only once (ADR-0002). Only normal transfers can be reversed, not fundings or
other reversals (docs/database-design.md section 7).
"""

import hashlib
import json
from datetime import UTC, datetime

from app.errors import (
    AlreadyReversed,
    AppError,
    Forbidden,
    IdempotencyKeyReused,
    NotFound,
    ReversalNotPossible,
    error_body,
)
from app.storage import WalletStore


def reversal_request_hash(transfer_id: int) -> str:
    """Fingerprint of a reversal request. "action" keeps it different from any transfer's fingerprint."""
    text = json.dumps({"action": "reversal", "transfer_id": transfer_id}, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_transfer(store: WalletStore, transfer_id: int) -> dict | None:
    """Return a transfer with its two wallets, or None if there is no transfer with this id."""
    transaction = store.get_transaction(transfer_id)
    if transaction is None or transaction["kind"] != "transfer":
        return None

    # transfer() always writes the debit entry first and the credit entry second.
    debit, credit = store.get_entries(transfer_id)
    sender = store.get_wallet(debit["wallet_id"])

    return {
        "transfer_id": transfer_id,
        "from_wallet_id": debit["wallet_id"],
        "to_wallet_id": credit["wallet_id"],
        "sender_account_id": sender["account_id"],
        "amount": debit["amount"],
        "currency": sender["currency"],
        "created_at": transaction["created_at"],
    }


def make_reversal(
    store: WalletStore,
    account_id: int | None,
    is_admin: bool,
    idem_key: str,
    transfer_id: int,
) -> tuple[int, dict]:
    """Reverse a transfer once per idempotency key. Returns (status code, response body).

    Everything runs in one BEGIN IMMEDIATE transaction, like make_transfer(), so two
    reversals of the same transfer wait in line and the second one sees the first.

    Admin tokens have no account, so the key is always saved under the account
    that sent the original transfer. The permission check comes first, so nobody
    else can read or fill that account's keys.
    """
    fingerprint = reversal_request_hash(transfer_id)

    with store.write_transaction():
        original = load_transfer(store, transfer_id)
        if original is None:
            raise NotFound("The transfer does not exist.")
        # Only the sender or an administrator may reverse (BR-8).
        if not is_admin and original["sender_account_id"] != account_id:
            raise Forbidden("Only the sender or an administrator can reverse this transfer.")

        key_owner = original["sender_account_id"]
        saved = store.get_idempotency(key_owner, idem_key)
        if saved is not None:
            if saved["request_hash"] != fingerprint:
                raise IdempotencyKeyReused()
            # Same key, same request: give back the first answer and move no money.
            return saved["status_code"], json.loads(saved["response_body"])

        try:
            body = reverse(store, original)
            status_code = 201
            transaction_id = body["reversal_id"]
        except AppError as error:
            # reverse() only raises AppError before it writes anything.
            status_code = error.status_code
            body = error_body(error.code, error.message)
            transaction_id = None

        store.save_idempotency(key_owner, idem_key, fingerprint, transaction_id, status_code, json.dumps(body))

    return status_code, body


def reverse(store: WalletStore, original: dict) -> dict:
    """Move the full amount back from the receiver to the sender. Must be called inside write_transaction().

    All the checks come first. The first write is the guarded debit, so if any
    check fails nothing has been written yet.
    """
    if store.get_reversal_id(original["transfer_id"]) is not None:
        raise AlreadyReversed()  # FR-4.2

    amount = original["amount"]
    # Guarded UPDATE: refuse if the receiver has already spent the money (BR-9, OD-8).
    if not store.debit(original["to_wallet_id"], amount):
        raise ReversalNotPossible()

    # From here on nothing raises AppError. UNIQUE(reverses) is a second guard against reversing twice.
    reversal_id = store.add_transaction("reversal", reverses=original["transfer_id"])
    store.credit(original["from_wallet_id"], amount)
    # The original entries flipped: debit the receiver, credit the sender.
    store.add_entry(reversal_id, original["to_wallet_id"], "debit", amount)
    store.add_entry(reversal_id, original["from_wallet_id"], "credit", amount)

    return {
        "reversal_id": reversal_id,
        "reverses": original["transfer_id"],
        "amount": amount,
        "currency": original["currency"],
        "created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def get_transfer(store: WalletStore, account_id: int | None, is_admin: bool, transfer_id: int) -> dict:
    """Show a transfer and whether it was reversed. Only the sender, the receiver or an admin may see it."""
    original = load_transfer(store, transfer_id)
    if original is None:
        raise NotFound("The transfer does not exist.")

    receiver = store.get_wallet(original["to_wallet_id"])
    if not is_admin and account_id not in (original["sender_account_id"], receiver["account_id"]):
        raise Forbidden("This transfer belongs to someone else.")

    return {
        "transfer_id": original["transfer_id"],
        "from_wallet_id": original["from_wallet_id"],
        "to_wallet_id": original["to_wallet_id"],
        "amount": original["amount"],
        "currency": original["currency"],
        "reversed_by": store.get_reversal_id(transfer_id),
    }
