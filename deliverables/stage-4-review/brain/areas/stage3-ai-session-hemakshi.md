---
id: stage3-ai-session-hemakshi
title: Stage 3 AI Session - Hemakshi's Use of Claude
type: ai-session
author: Hemakshi
stage: 3
status: active
created: 2026-11-30
source:
  - "Claude Code session in the VS Code extension, Stage 3 (2026-11-30), branch test/stage3-system-tests-and-plan"
  - "docs/testing/test-plan.md, docs/testing/ci-results.md, tests/system/ and .github/workflows/ci.yml"
related_requirements: [TQ-3, TQ-4, TQ-5, TQ-8, FR-1, FR-2, FR-3, FR-4, FR-5]
---

# Stage 3 AI Session - Hemakshi's Use of Claude

## Summary

My Stage 3 tasks were the test plan, the system tests for [[FR-1]] to [[FR-5]] and a coverage report in CI. Claude wrote the test plan, the defect log and CI results templates, 66 system tests in `tests/system/`, and the coverage step. All 246 tests pass, and coverage of `app/` is 96%. But the system tests found no bugs, and I had to fix several small mistakes in Claude's first drafts.

## Key points

**Goal:** use Claude to write a system test for every acceptance criterion of FR-1 to FR-5 without copying the existing tests, and to add coverage to CI.

### What worked

- **Reading first.** Claude read the SRS acceptance criteria, all of `app/` and all the existing tests before writing anything. So the system tests check results only through the API (GET /wallets, GET /transfers, /admin/reconcile) and cover gaps such as 8 identical requests sent over HTTP, crashes at the last write and a reversal racing the receiver's spend.
- **One journey test.** `test_system_journey.py` creates two accounts, transfers, retries with the same key, reverses and reconciles, checking balances after every step.
- **Checking for flaky tests.** The concurrency tests passed in 5 reruns in a row.
- **Probing for bugs.** Claude tried unusual inputs on the API. Nothing crashed, but it found two questionable behaviours: a user can send money to a system wallet, and an admin's reversal key can clash with the sender's keys.
- **Coverage.** `pytest --cov=app` showed 96%. Most missed lines are error paths, and `deps.py` is at 50% because tests always replace `get_store()` ([[TQ-5]]).

### What failed

- **The PDF was hard to read.** The TQ table in `SRS_Stage1_Submission.pdf` came out jumbled as text, so Claude used `docs/SRS.md` and checked that the acceptance criteria matched.
- **Mistakes in first drafts.** Claude wrote one test that copied an existing one, a wrong assertion in a tamper test, a duplicated line, an unused variable and a wrong comment. The tests and `ruff` caught some of them, and Claude caught the others on review. I still had to read every test.
- **Not following the request exactly.** I asked for four test folders, and Claude first added a fifth one (`tests/concurrency/`) before changing it back.
- **Slow tests.** The 300-check [[FR-5]] test took 32 seconds and is still about 20. Claude first said coverage made the suite about 4 times slower, based on one run of 3.5 minutes. A later run with coverage took 63 seconds, against about 52 without it, so that first number was a one-off.
- **No defects found.** The defect log for [[TQ-8]] is still empty, so we have no regression test from a real defect yet.
- **Changes I did not ask for.** Claude added `.coverage` to `.gitignore` without being asked. It was a good change, but I only found out from its report.

## Relevance to Coinfidential

My own takeaways for the rest of Stage 3:

- The team should decide whether sending money to a system wallet, and the shared reversal keys, are bugs. If yes, they go in the defect log with a regression test.
- Move the old flat test files into `tests/unit`, `tests/integration`, `tests/system` and `tests/security`, as the test plan says.
- Check CI run times before deciding the slow FR-5 test needs changing, and don't trust a single timing run.
- Keep asking Claude to list every change it made that I did not ask for.

## Requirements

- [[TQ-3]]: Claude wrote the system tests for FR-1 to FR-5.
- [[TQ-4]]: The system tests include negative and concurrent cases.
- [[TQ-5]]: Every system test uses a fresh database through the `client` fixture.
- [[TQ-8]]: Claude set up the defect log, but no defects were found yet.
- [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: Each has its own system test file.

## Related notes

- [[stage3-review-retrospective]]: The Stage 3 review. This note is the detail behind my section.
- [[stage2-ai-session-claude-usage]]: How we used Claude in Stage 2. Some of the same problems came back.
- [[provider-interface-isolation]]: Why each test gets a fresh file database.
- [[race-conditions-and-optimistic-locking]]: The research behind the FR-3 race tests.

## Open questions

- Should users be allowed to send money to a system wallet?
- Should an admin's reversal keys be kept separately from the sender's keys?
