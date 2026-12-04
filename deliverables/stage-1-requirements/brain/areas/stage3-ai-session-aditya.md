---
id: stage3-ai-session-aditya
title: Stage 3 AI Session - Aditya's Use of Claude
type: ai-session
author: Aditya
stage: 3
status: active
created: 2026-12-04
source:
  - "Claude Code session in the VS Code extension, Stage 3 (2026-12-03 to 2026-12-04), branch test/stage3-integration-and-concurrency"
  - "tests/integration/, app/storage/schema.sql, app/ledger/reconcile.py, docs/testing/defect-log.md and docs/testing/ci-results.md"
related_requirements: [TQ-2, TQ-4, TQ-5, TQ-8, NFR-1, NFR-6, SK-4, FR-2, FR-3, FR-4, FR-5]
---

# Stage 3 AI Session - Aditya's Use of Claude

## Summary

My Stage 3 tasks were the integration and concurrency tests. Claude wrote 52 tests in `tests/integration/` and found one real bug, D-01: the append-only triggers could be bypassed with `INSERT OR REPLACE` on a plain sqlite3 connection. It fixed the bug, added a regression test and logged it. The full suite passes (336 tests), and the `local-check` skill passed all five steps.

## Key points

**Goal:** use Claude to write integration tests for rollback at every step ([[NFR-1]], [[TQ-2]]), WAL mode, the append-only triggers ([[FR-4]]), a fresh database for each test ([[TQ-5]], [[NFR-6]]) and concurrency with real threads ([[FR-2]], [[FR-3]], [[FR-5]], [[TQ-4]]), without repeating existing tests.

### What worked

- **Checking for existing tests first.** Claude listed which crash steps were already tested (for example the transfer at `credit` and `save_idempotency`) and only added the missing ones. The docstring says where the others are.
- **Rollback at every step.** 28 tests crash a transfer, a reversal or a wallet creation at each step, including a failed COMMIT. Each one compares every row of every table before and after, and checks that no transaction is left open.
- **Finding a real bug.** Before writing the trigger tests, Claude tried `INSERT OR REPLACE` on a plain `sqlite3.connect()` with `recursive_triggers` OFF, which is the default. It rewrote ledger entry 1 from 100 to 999. The old tests only used our own `connect()`, which turns the pragma on, so they missed it.
- **A simple fix.** Two `BEFORE INSERT` triggers refuse any insert that clashes with an existing row. They work on any connection. Reconciliation now also reports them if they are dropped. D-01 is in the [[TQ-8]] defect log with its regression test.
- **Proving the tests catch bugs.** Claude ran the trigger tests against the old schema, and they failed. It then broke the code on purpose twice: `BEGIN` instead of `BEGIN IMMEDIATE` (7 of 8 concurrency tests failed) and no read snapshot in reconciliation (the false-alarm test failed). The code was put back afterwards.
- **Not flaky and fast.** The concurrency tests passed 10 runs in a row and take about 4 to 7 seconds. The full suite passed 3 runs in a row.
- **`local-check` ([[SK-4]]).** Compile, pytest, server, health and stop all passed.

### What failed

- **Helpers in `conftest.py`.** Claude first wrote the helpers as functions to import from `conftest.py`, then changed them to fixtures because there are two `conftest.py` files.
- **Small mistakes.** A guessed WAL filename (`test-wal.db`) had to be removed, and `ruff` failed once on two multi-line strings in a list (ISC004).
- **A confusing first check.** Against the old schema, the UPDATE and DELETE cases also failed, but only because reconciliation now expects the two new trigger names. Claude had to look at the error messages to show the REPLACE cases failed for the right reason ("DID NOT RAISE").
- **Some overlap.** Most of the concurrency scenarios already existed as HTTP tests. The new ones call the ledger directly, with one connection per thread, so they are not exact copies, but they test similar things.
- **Slow full suite.** The full suite took 108 to 155 seconds instead of about 65. The new tests only add about 7 seconds. Most of the time goes to the two existing 300-check FR-5 tests.

## Relevance to Coinfidential

My own takeaways:

- Test the database with a plain connection too, not only with our own `connect()`, because other tools will not set our pragmas.
- Break the code on purpose to check that a new test can fail. A passing test alone does not prove much.
- The two 300-check FR-5 tests could use fewer checks to keep CI fast.

## Requirements

- [[NFR-1]], [[TQ-2]]: A forced failure at each step leaves no trace.
- [[NFR-6]], [[TQ-5]]: Each test gets its own fresh file database.
- [[TQ-4]]: Simultaneous payments with real threads.
- [[TQ-8]]: Defect D-01 and its regression test.
- [[SK-4]]: The `local-check` run.
- [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: Idempotency, race safety, append-only triggers and reconciliation during payments.

## Related notes

- [[stage3-review-retrospective]]: The Stage 3 review. This note is the detail behind my section.
- [[stage2-ai-session-aditya]]: My Stage 2 session note.
- [[immutable-audit-trail-and-reversals]]: The research that first found the `REPLACE` gap. D-01 is the case it did not cover.
- [[sqlite-acid-and-wal-concurrency]]: The research behind the WAL and `BEGIN IMMEDIATE` tests.
- [[race-conditions-and-optimistic-locking]]: The research behind the concurrency tests.
- [[provider-interface-isolation]]: Why each test uses a fresh file database.

## Open questions

- Should the old `tests/test_fr3_concurrency.py` move into `tests/integration/`, as the test plan says, now that the folder has its own concurrency tests?
