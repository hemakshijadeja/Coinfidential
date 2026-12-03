"""Evaluate the simulate-transfer skill (SK-5) for TQ-7.

Usage:

    python scripts/evaluate_simulate_transfer.py

The skill runs scripts/simulate_transfer.py, so this script calls the same
run() function in two ways:

1. Normal runs: the system is correct, so every step must PASS. It runs 3
   times, because the concurrent step uses threads and could be flaky.
2. Fault runs: we break one thing on purpose and the right step must FAIL.
   This shows the skill can tell a working system from a broken one, like the
   control run in evaluate_brain_query.py.

It also checks that the skill never touches the real coinfidential.db and that
it deletes its temporary folder.

Exits with status 0 if every check holds, or 1 if not.
"""

import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from simulate_transfer import STEPS, run

from app.storage import SqliteStore

REAL_DB = ROOT / "coinfidential.db"
NORMAL_RUNS = 3


# The faults. Each one breaks a single rule the skill is supposed to check.

def unguarded_debit(self, wallet_id, amount):
    """A debit with no balance check, so two payments can spend the same money (FR-3)."""
    self.conn.execute("UPDATE wallets SET balance = balance - ? WHERE id = ?", (amount, wallet_id))
    return True


def forgotten_key(self, *args):
    """An idempotency store that never finds or saves a key (FR-2.3)."""
    return


def tamper_balance(simulation):
    """Someone edits Ravi's balance directly in the database, with no ledger entry."""
    simulation.store.conn.execute(
        "UPDATE wallets SET balance = balance + 500 WHERE id = ?", (simulation.data["ravi_wallet"],)
    )


def one_sided_entry(simulation):
    """A transaction with a credit and no matching debit. Ravi's balance is raised to match, so only
    the double-entry rule is broken."""
    store = simulation.store
    with store.write_transaction():
        transaction_id = store.add_transaction("funding")
        store.credit(simulation.data["ravi_wallet"], 50)
        store.add_entry(transaction_id, simulation.data["ravi_wallet"], "credit", 50)


def run_unguarded_debit():
    with patch.object(SqliteStore, "debit", unguarded_debit):
        return run()


def run_forgotten_key():
    with patch.object(SqliteStore, "get_idempotency", forgotten_key), \
         patch.object(SqliteStore, "save_idempotency", forgotten_key):
        return run()


def run_tampered_balance():
    return run(hooks={"reconcile": tamper_balance})


def run_one_sided_entry():
    return run(hooks={"reconcile": one_sided_entry})


# (name, function that runs the skill with the fault, step that must FAIL)
FAULTS = [
    ("idempotency key forgotten", run_forgotten_key, "retry"),
    ("debit without balance check", run_unguarded_debit, "concurrent"),
    ("balance tampered before the check", run_tampered_balance, "reconcile"),
    ("one-sided ledger entry", run_one_sided_entry, "reconcile"),
]


def real_db_state():
    """None if the real database does not exist, otherwise its size and modified time."""
    if not REAL_DB.exists():
        return None
    info = REAL_DB.stat()
    return info.st_size, info.st_mtime_ns


def print_results(results):
    for name, passed, detail in results:
        print(f"    {name:<11} {'PASS' if passed else 'FAIL'}  {detail}")


def main() -> int:
    checks = {}
    real_db_before = real_db_state()

    for number in range(1, NORMAL_RUNS + 1):
        print(f"NORMAL RUN {number}: correct system (every step should PASS)")
        db_path, results = run()
        print_results(results)
        checks[f"normal run {number}: all {len(STEPS)} steps PASS"] = (
            len(results) == len(STEPS) and all(passed for _, passed, _ in results)
        )
        checks[f"normal run {number}: temporary folder deleted"] = not db_path.parent.exists()

    for name, run_with_fault, failing_step in FAULTS:
        print(f"FAULT: {name} (step '{failing_step}' should FAIL)")
        _, results = run_with_fault()
        print_results(results)
        passed_by_step = {step: passed for step, passed, _ in results}
        earlier_steps = STEPS[:STEPS.index(failing_step)]
        checks[f"{name}: '{failing_step}' reports FAIL"] = passed_by_step.get(failing_step) is False
        checks[f"{name}: steps before '{failing_step}' still PASS"] = all(
            passed_by_step.get(step) for step in earlier_steps
        )

    checks["real coinfidential.db was not created or changed"] = real_db_state() == real_db_before

    print()
    print("CHECKS")
    for name, passed in checks.items():
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    passed = sum(checks.values())
    print(f"  Checks passed: {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
