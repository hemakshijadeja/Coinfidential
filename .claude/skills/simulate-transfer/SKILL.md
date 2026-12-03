---
name: simulate-transfer
description: Runs a complete product workflow and verifies ledger consistency (SK-5). On a fresh temporary database it creates two wallets with test data, transfers money, retries with the same idempotency key, sends 8 simultaneous payments from one wallet, reverses a transfer, runs the reconciliation check and prints PASS or FAIL for each step. Use when asked to simulate transfers, try the whole money flow, or check that the ledger stays consistent. Works on Windows.
---

# Simulate Transfer

This skill runs `scripts/simulate_transfer.py`, which sends real requests to the app and checks the results. It only uses test data in a fresh SQLite file inside a temporary folder, and deletes the folder at the end. It never opens the real `coinfidential.db`.

Why each step matters:

- **Retry** checks that a payment sent twice with the same idempotency key only moves money once, and that reusing a key for a different request is rejected. See [[idempotent-api-design-patterns]].
- **Concurrent** sends 8 payments from one wallet at the same moment, for more money than the wallet holds. Only as many as the balance allows may succeed, and the balance must never go negative. See [[race-conditions-and-optimistic-locking]].
- **Reconcile** runs the FR-5 ledger check at the end, so any money that went missing in the earlier steps shows up here.

## Steps

1. From the repo root, run the script in PowerShell or any other shell:

   ```powershell
   python scripts/simulate_transfer.py
   ```

   Use `python`, not `python3`, on Windows. No server needs to be running, because the script uses FastAPI's `TestClient`.

2. The script runs these steps in order and prints one line for each:

   | Step | What it checks |
   | --- | --- |
   | `setup` | Two accounts are created: Test Asha with 1000 INR and Test Ravi with 0 INR. |
   | `transfer` | Asha sends 300 to Ravi. The balances become 700 and 300. |
   | `retry` | The same request with the same key returns the same transfer and moves no money. The same key with a different amount gets `422 idempotency_key_reused`. |
   | `concurrent` | 8 payments of 150 at once from Asha's 700. Exactly 4 succeed, 4 get `409 insufficient_funds`, and Asha ends at 100. |
   | `reversal` | The first transfer is reversed, so 300 goes back to Asha. A second reversal gets `409 already_reversed`. |
   | `reconcile` | `GET /admin/reconcile` reports `balanced: true`, and Asha and Ravi still hold 1000 in total. |

3. The exit code is 0 if every step passed and 1 if any step failed.

## Report

Show the user the script's output. It looks like this:

```
setup       PASS  Asha 1000, Ravi 0
transfer    PASS  transfer 2: Asha 700, Ravi 300
retry       PASS  same key gave the same transfer, a changed request was rejected
concurrent  PASS  4 of 8 succeeded, 4 refused, Asha 100, Ravi 900
reversal    PASS  reversal 7: Asha 400, Ravi 600
reconcile   PASS  balanced, no problems, total still 1000
```

If a step fails, its line shows the reason. Report it and point to the step. Do not fix code, commit or push. Only report.
