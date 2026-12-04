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
related_requirements: [SB-2, TQ-1, TQ-2, TQ-3, TQ-4, TQ-5, TQ-6, TQ-7, TQ-8, SK-5, NFR-1, NFR-5, NFR-7, NFR-8, FR-1, FR-2, FR-3, FR-4, FR-5]
---

# Stage 3 Review and Retrospective

## Summary

This is the Stage 3 review note for [[SB-2]]. Each member adds their own section on what worked, what didn't and what to change. It follows on from [[stage2-review-retrospective]].

Stage 3 was about testing, and every level in the test plan now has tests: 38 unit, 52 integration, 66 system and 156 security tests. With the 180 earlier feature, storage and SRS tests, that makes 492 tests, all passing, with 97% coverage of `app/`. The tests found one real bug, D-01, a way to rewrite ledger entries with `INSERT OR REPLACE`, which Aditya fixed with a regression test ([[TQ-8]]). The new `simulate-transfer` skill and the other four skills all passed their evaluations ([[TQ-7]]).

All four of us had the same problem with Claude: small mistakes in its first drafts, so every test had to be read. Hemakshi and Aditya both noted that the slow FR-5 tests make the suite take minutes. The main things left for Stage 4 are to move the old test files into the test plan's folders, speed up the slow tests, add a test for [[NFR-7]], and decide on the open behaviour questions in the members' notes.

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

### Hardh

**What worked**

- 156 security tests in `tests/security/` cover every item on the SRS security list: bad and expired tokens, other people's wallets, bad amounts, malformed IDs with SQL injection, sending to the same wallet, bad idempotency keys and extra fields ([[TQ-4]], [[NFR-5]]). Each one also checks that no balance changed and that the reply shows no internal details or echoed input ([[NFR-8]]).
- The evaluations for all five skills passed before the submission, and the control runs failed as expected ([[TQ-7]]).
- The SRS traceability matrix now lists the real test files and PR numbers, `docs/testing/ci-results.md` has the final numbers (492 tests, 97% coverage), and the changelog has a v0.3.0 section.

**What didn't work**

- The security tests found no bugs, so D-01 is still the only defect.
- Claude's first versions had small mistakes: helpers planned in `conftest.py`, a 100,000-character test ID that broke the output, a self-skipping test and a file whose line endings it changed by accident.
- The same Claude session ran `brain-refine` and `brain-query` and then checked them, so those results are a spot check.

**What to change**

- Add a test for [[NFR-7]], which has none yet.
- Decide as a team if a transfer should check ownership before rejecting a send to the same wallet, and if idempotency keys should allow control characters.
- Compare the other four skills with and without the skill, as was done for `brain-ingest`. Details are in [[stage3-ai-session-hardh]].

## Relevance to Coinfidential

Stage 4 is the live demonstration, so the test suite and CI need to be in good shape before it.

## Requirements

- [[SB-2]]: This is the Stage 3 review note.
- [[TQ-1]], [[TQ-2]], [[TQ-3]], [[TQ-4]], [[TQ-5]], [[TQ-6]], [[TQ-8]]: The testing work reviewed here.
- [[NFR-1]]: The rollback tests in `tests/integration/`.
- [[NFR-5]], [[NFR-8]]: The security tests in `tests/security/`.
- [[NFR-7]]: Still has no test.
- [[TQ-7]], [[SK-5]]: The `simulate-transfer` skill and its evaluation.
- [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: The features the system tests and the skill cover.

## Related notes

- [[stage2-review-retrospective]]: The Stage 2 review and the plan for Stage 3.
- [[stage3-ai-session-hemakshi]]: Hemakshi's own Stage 3 AI session note.
- [[stage3-ai-session-subhadeep]]: Subhadeep's own Stage 3 AI session note.
- [[stage3-ai-session-aditya]]: Aditya's own Stage 3 AI session note.
- [[stage3-ai-session-hardh]]: Hardh's own Stage 3 AI session note.

## Open questions

- None.
