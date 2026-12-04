---
id: stage2-ai-session-aditya
title: Stage 2 AI Session - Aditya's Use of Claude
type: ai-session
author: Aditya
stage: 2
status: active
created: 2026-11-30
source:
  - "Claude Code sessions in the VS Code extension, Stage 2 (2026-11-25 to 2026-11-30)"
  - "Commits 795ad8d, b819bcb, 4cbc520, 63761d6, 0a8ac87 and 051c5ef, and docs/skill-evaluations.md"
related_requirements: [SE-2, SE-3, SE-6, SK-4, TQ-7, FR-3]
---

# Stage 2 AI Session - Aditya's Use of Claude

## Summary

My Stage 2 tasks were the database design, the SQLite storage layer, [[FR-3]] concurrency safety and the `local-check` skill. Claude wrote first drafts of all of them. The code and tests worked, but the problems only showed up when I ran things, not when I read the output.

## Key points

**Goal:** use Claude for one task per chat, read and run every result, and commit it myself.

### What worked

- **ADR before code.** Claude drafted ADR-0004 (`BEGIN IMMEDIATE` locking) from [[sqlite-acid-and-wal-concurrency]] and [[race-conditions-and-optimistic-locking]], so the [[FR-3]] code followed a decision that was already written down.
- **A failing test first.** The FR-3 busy test returned `500` before the fix and `503` after it. It found a real gap: opening the store runs the schema script, which needs the write lock and could time out with a raw `sqlite3` error.
- **Running the skill.** The first `local-check` run printed PASS for pytest when pytest had not run, because it read an old exit code. I only saw this by running it.
- **Testing a failure case.** In the [[TQ-7]] evaluation I started the server with a wrong module name, and the skill correctly reported FAIL for the server and health steps.

### What failed

- **Big commits.** The storage layer was one commit of about 500 lines, and FR-3 was one commit of about 230. That is hard to review, and it goes against the Stage 1 lesson of making small commits.
- **Gaps I found but did not fix.** If port 8000 is already used, the health step can pass by calling a different server. In the failure case, `Stop-Process` prints a confusing error even though the step passes. Both are only written down in the evaluation.
- **Late evaluation.** I wrote the `local-check` evaluation on the last night of the stage, not when I built the skill.
- **The SRS fell behind.** It still lists [[SK-4]] as "Not started".

## Relevance to Coinfidential

My own takeaways for Stage 3:

- Ask Claude for a test that fails first, then the fix, as separate commits.
- Evaluate a skill in the same PR that adds it.
- Fix the port check in `local-check`, or say clearly in the skill that it does not check this.

## Requirements

- [[SE-2]]: Claude drafted `docs/database-design.md`.
- [[SE-3]]: Claude drafted ADR-0004 on locking.
- [[SE-6]]: Claude wrote the storage layer behind `app/storage/base.py`, so tests use a fresh database.
- [[FR-3]]: Claude wrote the concurrency fix and `tests/test_fr3_concurrency.py`.
- [[SK-4]]: Claude wrote the `local-check` skill.
- [[TQ-7]]: I ran the `local-check` evaluation in `docs/skill-evaluations.md`.

## Related notes

- [[stage2-ai-session-claude-usage]]: The team's Stage 2 AI session note. This note is my part of it.
- [[stage2-review-retrospective]]: The Stage 2 review.
- [[sqlite-acid-and-wal-concurrency]]: The research behind ADR-0004.

## Open questions

- Who updates [[SK-4]] in the SRS from "Not started"?
