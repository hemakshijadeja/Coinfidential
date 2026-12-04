---
id: stage3-ai-session-subhadeep
title: Stage 3 AI Session - Subhadeep's Use of Claude
type: ai-session
author: Subhadeep
stage: 3
status: active
created: 2026-12-01
source:
  - "Claude Code session in the VS Code extension, Stage 3 (2026-12-01), branch feature/sk-5-simulate-transfer"
  - "tests/unit/, .claude/skills/simulate-transfer/SKILL.md, scripts/simulate_transfer.py, scripts/evaluate_simulate_transfer.py and docs/skill-evaluations.md"
related_requirements: [TQ-1, TQ-6, TQ-7, TQ-8, SK-5, FR-2, FR-3, FR-4, FR-5]
---

# Stage 3 AI Session - Subhadeep's Use of Claude

## Summary

My Stage 3 tasks were the unit tests and the `simulate-transfer` skill ([[SK-5]]). Claude wrote 38 unit tests in `tests/unit/`, the skill with its script, and an evaluation script. Everything passes, and the evaluation scored 15 of 15. But the unit tests found no bugs, and the evaluation showed two gaps in the skill.

## Key points

**Goal:** use Claude to write unit tests for money maths, ledger balance and idempotency fingerprints ([[TQ-1]], [[TQ-6]]) without repeating existing tests, then build and evaluate the SK-5 skill ([[TQ-7]]).

### What worked

- **Checking for existing tests first.** Claude found that `request_hash` and `store.credit()` were already tested, so the new tests cover other things: `check_amount` on its own, the `StrictInt` models, `signed_amount`, `add_to_totals` and `reversal_request_hash`.
- **Exact money maths.** Adding 1 a million times gives exactly 1,000,000, and a second test shows 0.1 added a million times as a float does not.
- **Pure unit tests.** The balance tests call the reconcile helpers with plain dicts, so they need no database and run in under a second.
- **Safe skill.** `simulate_transfer.py` uses a fresh SQLite file in a temporary folder and sets `COINFIDENTIAL_DB` to it before importing the app. The evaluation checks that the real `coinfidential.db` is never created or changed and that the temporary folder is deleted.
- **Evaluation with faults.** Like the control run in `evaluate_brain_query.py`, the evaluation breaks one thing at a time: a forgotten idempotency key, a debit with no balance check, a tampered balance and a one-sided ledger entry. Each was caught at the right step.
- **Stable concurrency.** The 8 simultaneous payments gave the same result (4 succeed, 4 refused) in every run.

### What failed

- **The PDF could not be read.** No PDF tool was installed, so Claude used `docs/SRS.md`, which the PDF is generated from.
- **Lint errors.** `ruff` failed twice on Claude's code, once for `Decimal("100")` and once for import order, unused `noqa` comments and `return None`. `ruff --fix` fixed them but left a bare `return` in one function.
- **Guessed output.** The sample output in `SKILL.md` was written before the first run and had the wrong transfer and reversal IDs. Claude fixed it after the run.
- **No defects found.** The unit tests found no bugs, so the [[TQ-8]] defect log is still empty.
- **Gaps in the skill.** With the balance check removed, Asha's wallet went to -200 and the final reconcile step still passed, because the ledger still matched the balances. With idempotency broken, only the retry step failed. So each of these faults is caught by one step only.
- **Script changed for the evaluation.** To break things before a chosen step, Claude split `main()` in `simulate_transfer.py` into `run(hooks=None)`. The output stayed the same, but it is a change I did not first ask for.
- **Line endings.** The new section in `docs/skill-evaluations.md` was written with LF line endings in a CRLF file. Git converts them on commit, so it does no harm.

## Relevance to Coinfidential

My own takeaways:

- Add a check to `simulate-transfer` that no user wallet is negative at the end, so an overdraft is caught even if the concurrent step changes.
- The same Claude session wrote the tests, the skill and the evaluation, so another member should review them, as `AGENTS.md` says.
- Ask Claude to run a command before it writes sample output into a document.

## Requirements

- [[TQ-1]]: Unit tests for ledger balance checks and idempotency fingerprints.
- [[TQ-6]]: Unit tests for integer minor units and rejecting floats and fractions.
- [[TQ-7]]: The evaluation of `simulate-transfer` in `docs/skill-evaluations.md`.
- [[TQ-8]]: No defects found, so no new rows in the defect log.
- [[SK-5]]: The `simulate-transfer` skill.
- [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: The transfer, concurrency, reversal and reconciliation steps of the skill.

## Related notes

- [[stage3-review-retrospective]]: The Stage 3 review. This note is the detail behind my section.
- [[stage2-ai-session-subhadeep]]: My Stage 2 session note.
- [[idempotent-api-design-patterns]]: The research behind the retry step and the fingerprint tests.
- [[race-conditions-and-optimistic-locking]]: The research behind the concurrent step.
- [[integer-minor-units-money-math]]: Why the money tests use integers only.
- [[ledger-reconciliation-algorithms]]: The checks the reconcile step relies on.

## Open questions

- Should the skill also fail if any user wallet is negative at the end?
