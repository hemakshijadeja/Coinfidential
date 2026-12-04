---
id: stage3-review-retrospective
title: Stage 3 Review and Retrospective
type: review
author: Hemakshi
stage: 3
status: active
created: 2026-11-30
source:
  - "Git history of this repository, branch test/stage3-system-tests-and-plan"
  - "Each member's own view of Stage 3"
related_requirements: [SB-2, TQ-1, TQ-2, TQ-3, TQ-4, TQ-5, TQ-6, TQ-7, TQ-8, SK-5, NFR-1, FR-1, FR-2, FR-3, FR-4, FR-5]
---

# Stage 3 Review and Retrospective

## Summary

This is the Stage 3 review note for [[SB-2]]. Each member adds their own section on what worked, what didn't and what to change. It follows on from [[stage2-review-retrospective]].

## Key points

### Hemakshi

**What worked**

- The test plan says which level covers which TQ requirement and who owns it, so everyone knows what to write.
- 66 system tests check every acceptance criterion of [[FR-1]] to [[FR-5]] through the API, plus one full journey test ([[TQ-3]]).
- CI now prints coverage for `app/`, which is 96%.

**What didn't work**

- The system tests found no bugs, so the [[TQ-8]] defect log is still empty.
- Claude's first drafts had small mistakes, and it made one change I did not ask for. I had to read every test.
- The 300-check FR-5 test is slow (about 20 seconds), and an early timing that made coverage look 4 times slower turned out to be a one-off.

**What to change**

- Decide as a team if the two questionable behaviours in [[stage3-ai-session-hemakshi]] are bugs.
- Move the old test files into the four test folders from the test plan.
- Keep the slow tests from making CI too slow.

### Subhadeep

**What worked**

- 38 unit tests in `tests/unit/` cover integer money maths, rejecting floats and fractions, ledger balance checks and idempotency fingerprints, without repeating existing tests ([[TQ-1]], [[TQ-6]]).
- The `simulate-transfer` skill ([[SK-5]]) runs the whole money flow on a temporary database and prints PASS or FAIL for each step.
- Its evaluation passed 15 of 15 checks. It caught each of four faults I added on purpose at the right step ([[TQ-7]]).

**What didn't work**

- The unit tests found no bugs, so the defect log is still empty.
- The final reconcile step does not catch an overdraft or a broken idempotency key, because the ledger still matches the balances. Only one earlier step catches each.
- Claude's code failed `ruff` twice, and the sample output in `SKILL.md` was guessed before the first run.

**What to change**

- Add a "no user wallet is negative" check at the end of `simulate-transfer`.
- Have another member review my unit tests, skill and evaluation, because one Claude session wrote all three. Details are in [[stage3-ai-session-subhadeep]].

### Aditya

**What worked**

- 52 integration tests in `tests/integration/` cover rollback at every step of a transfer, a reversal and a wallet creation ([[NFR-1]], [[TQ-2]]), WAL mode, the append-only triggers ([[FR-4]]) and a fresh database for each test ([[TQ-5]]).
- The concurrency tests use real threads with one connection each ([[TQ-4]]). They passed 10 runs in a row in about 4 to 7 seconds.
- I found and fixed a real bug, D-01: `INSERT OR REPLACE` on a plain sqlite3 connection could rewrite a ledger entry. It is the first row in the [[TQ-8]] defect log, with a regression test.

**What didn't work**

- Claude's first versions had small mistakes: helpers imported from `conftest.py`, a guessed WAL filename and a `ruff` error.
- Most of the concurrency scenarios already existed as HTTP tests, so the new ones overlap with them.
- The full suite now takes about 2 minutes on our laptop, mostly because of the two existing 300-check FR-5 tests.

**What to change**

- Move `tests/test_fr3_concurrency.py` into `tests/integration/`, as the test plan says.
- Use fewer checks in the slow FR-5 tests to keep CI fast.
- Update the Stage 3 summary in `docs/testing/ci-results.md`, which still says 246 tests and no defects. Details are in [[stage3-ai-session-aditya]].

## Relevance to Coinfidential

Stage 4 is the live demonstration, so the test suite and CI need to be in good shape before it.

## Requirements

- [[SB-2]]: This is the Stage 3 review note.
- [[TQ-1]], [[TQ-2]], [[TQ-3]], [[TQ-4]], [[TQ-5]], [[TQ-6]], [[TQ-8]]: The testing work reviewed here.
- [[NFR-1]]: The rollback tests in `tests/integration/`.
- [[TQ-7]], [[SK-5]]: The `simulate-transfer` skill and its evaluation.
- [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: The features the system tests and the skill cover.

## Related notes

- [[stage2-review-retrospective]]: The Stage 2 review and the plan for Stage 3.
- [[stage3-ai-session-hemakshi]]: Hemakshi's own Stage 3 AI session note.
- [[stage3-ai-session-subhadeep]]: Subhadeep's own Stage 3 AI session note.
- [[stage3-ai-session-aditya]]: Aditya's own Stage 3 AI session note.

## Open questions

- None.
