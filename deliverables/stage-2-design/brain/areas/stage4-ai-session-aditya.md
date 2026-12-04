---
id: stage4-ai-session-aditya
title: Stage 4 AI Session - Aditya's Use of Claude
type: ai-session
author: Aditya
stage: 4
status: active
created: 2026-12-04
source:
  - "Claude Code session in the VS Code extension, Stage 4 (2026-12-04), branch chore/stage4-final-review"
  - "docs/walkthrough-fr-3.md, docs/demo-script.md (Parts 4 and 6), docs/SRS.md and app/storage/sqlite_store.py"
related_requirements: [FR-3, SE-3, SE-5, SK-4, TQ-2, TQ-4, SB-2]
---

# Stage 4 AI Session - Aditya's Use of Claude

## Summary

My Stage 4 tasks were the FR-3 walkthrough for the live demo and the live `local-check` run. Claude wrote `docs/walkthrough-fr-3.md`, which follows [[FR-3]] from the brain notes to the ADR, the code, the tests and the traceability row. The chain is complete, but the walkthrough points at exact line numbers, and some of them were already wrong before the demo.

## Key points

**Goal:** a 6-minute walkthrough that shows one requirement traced through the whole project ([[SE-5]]), and a `local-check` run that passes live ([[SK-4]]).

### What worked

- **A full chain for FR-3.** Each step links to the next: the -700 result in [[race-conditions-and-optimistic-locking]], `BEGIN IMMEDIATE` in [[sqlite-acid-and-wal-concurrency]], ADR-0004, `connect()` and `debit()` in `app/storage/sqlite_store.py`, the tests in `tests/test_fr3_concurrency.py`, and the FR-3 row in the SRS.
- **Real numbers.** The walkthrough uses measured results from the brain notes (-700 with no locking, 0 conflicts with `BEGIN IMMEDIATE`, 17 to 24 with optimistic locking), not made-up ones.
- **The code line numbers match.** I checked `connect()` (lines 23 to 31) and the guarded `UPDATE` in `debit()` (lines 161 to 164) against the code.

### What failed

- **Line numbers break easily.** The SRS was edited in Stage 4 after the walkthrough was written, so FR-3 moved down one line. The walkthrough still says 238, 258 and 260, but the lines are now 239, 259 and 261.
- **Two timings disagree.** The demo script says the `local-check` test step takes about 1 minute, but the Stage 4 evaluation measured about 2.5 minutes for 504 tests.
- **The FR-3 test file was never moved.** The walkthrough runs `tests/test_fr3_concurrency.py`, which I said in Stage 3 should move into `tests/integration/` ([[stage3-ai-session-aditya]]). It is still in `tests/`.
- **`local-check` still trusts port 8000.** It can pass the health step by calling another server already on that port, so the presenter has to stop the server from Part 1 first.

## Relevance to Coinfidential

My own takeaways:

- Fix the SRS line numbers in the walkthrough, and check all its numbers again on the final `main`.
- Point at section names or function names instead of line numbers where possible.
- Make `local-check` fail if port 8000 is already in use.

## Requirements

- [[FR-3]]: The requirement the walkthrough follows.
- [[SE-3]], [[SE-5]]: The ADR and the traceability row shown in the walkthrough.
- [[TQ-2]], [[TQ-4]]: The concurrency tests run live in the walkthrough.
- [[SK-4]]: `local-check`, run live in Part 4.
- [[SB-2]]: This note feeds my section of [[stage4-review-retrospective]].

## Related notes

- [[stage4-review-retrospective]]: The Stage 4 review. This note is the detail behind my section.
- [[stage3-ai-session-aditya]]: My Stage 3 note, where the question about moving the FR-3 test file comes from.
- [[race-conditions-and-optimistic-locking]], [[sqlite-acid-and-wal-concurrency]]: The brain notes the walkthrough starts from.

## Open questions

- None.
