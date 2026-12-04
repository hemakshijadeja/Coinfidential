"""FR-5: the reconciliation check. It adds up the whole ledger and reports anything that does not match.

It only reads and never fixes anything (FR-5.5). Everything is read inside one
read_snapshot(), so all the numbers come from the same moment (FR-5.3).

Money is added up with Python ints, which are exact and never overflow.
"""

from datetime import UTC, datetime

from app.ledger.tamper import find_tampered_entry
from app.storage import WalletStore

# The append-only triggers from schema.sql. If one is missing, someone dropped it (ADR-0003).
LEDGER_TRIGGERS = [
    "ledger_no_update",
    "ledger_no_delete",
    "transactions_no_update",
    "transactions_no_delete",
    "ledger_no_replace",
    "transactions_no_replace",
]


def signed_amount(entry: dict) -> int:
    """A credit adds to a wallet's balance and a debit takes away from it."""
    if entry["direction"] == "credit":
        return entry["amount"]
    return -entry["amount"]


def add_to_totals(totals: dict, key, entry: dict) -> None:
    """Add one entry to totals[key], which is {"debits": ..., "credits": ...}."""
    if key not in totals:
        totals[key] = {"debits": 0, "credits": 0}
    if entry["direction"] == "debit":
        totals[key]["debits"] += entry["amount"]
    else:
        totals[key]["credits"] += entry["amount"]


def reconcile(store: WalletStore) -> dict:
    """Run every check and return {"balanced", "checked_at", "problems"} (docs/api.md section 3.4)."""
    problems = []

    with store.read_snapshot():
        wallets = store.list_wallets()
        entries = store.list_entries()
        broken_entry = find_tampered_entry(store)
        triggers = store.list_triggers()

    wallet_by_id = {wallet["id"]: wallet for wallet in wallets}
    ledger_balance = {wallet["id"]: 0 for wallet in wallets}
    currency_totals = {}
    transaction_totals = {}

    for entry in entries:
        wallet = wallet_by_id.get(entry["wallet_id"])
        if wallet is None:
            # The entry points at a wallet that does not exist, so it has no currency to count in.
            problems.append({"check": "unknown_wallet", "entry_id": entry["id"], "wallet_id": entry["wallet_id"]})
            continue
        ledger_balance[wallet["id"]] += signed_amount(entry)
        add_to_totals(currency_totals, wallet["currency"], entry)
        # Grouped by currency too, so a USD debit against an INR credit is caught (ADR-0001).
        add_to_totals(transaction_totals, (entry["transaction_id"], wallet["currency"]), entry)

    # FR-5.1: total credits equal total debits, for each currency.
    for currency, totals in sorted(currency_totals.items()):
        if totals["debits"] != totals["credits"]:
            problems.append({"check": "currency_totals", "currency": currency, **totals})

    # FR-5.4: every transaction balances by itself.
    for (transaction_id, currency), totals in sorted(transaction_totals.items()):
        if totals["debits"] != totals["credits"]:
            problems.append({
                "check": "transaction_balance",
                "transaction_id": transaction_id,
                "currency": currency,
                **totals,
            })

    # FR-5.2: every wallet's stored balance matches its ledger entries.
    # Wallets with no entries count too, and must have a balance of 0.
    for wallet in wallets:
        if wallet["balance"] != ledger_balance[wallet["id"]]:
            problems.append({
                "check": "wallet_balance",
                "wallet_id": wallet["id"],
                "stored_balance": wallet["balance"],
                "ledger_balance": ledger_balance[wallet["id"]],
            })

    # FR-5.4: no record has been tampered with (ADR-0003).
    if broken_entry is not None:
        problems.append({"check": "hash_chain", "entry_id": broken_entry})
    for name in LEDGER_TRIGGERS:
        if name not in triggers:
            problems.append({"check": "triggers", "trigger": name})

    return {
        "balanced": len(problems) == 0,
        "checked_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "problems": problems,
    }
