"""FR-4.3: detect changes to past ledger entries with the hash chain (ADR-0003).

Each entry stores hash = SHA-256(prev_hash + its own fields). If someone gets past
the triggers and edits, deletes or inserts an entry, the chain breaks at that
point. The FR-5 reconciliation check (app/ledger/reconcile.py) calls find_tampered_entry().
"""

from app.storage import GENESIS_HASH, WalletStore, entry_hash


def find_tampered_entry(store: WalletStore) -> int | None:
    """Recompute the chain and return the id of the first broken entry, or None if it is intact."""
    expected_prev = GENESIS_HASH
    for entry in store.list_entries():
        # A deleted or inserted entry shows up as a prev_hash that does not link up.
        if entry["prev_hash"] != expected_prev:
            return entry["id"]
        # An edited field shows up as a hash that does not match the fields any more.
        recomputed = entry_hash(
            entry["prev_hash"], entry["transaction_id"], entry["wallet_id"],
            entry["direction"], entry["amount"], entry["created_at"],
        )
        if entry["hash"] != recomputed:
            return entry["id"]
        expected_prev = entry["hash"]
    return None
