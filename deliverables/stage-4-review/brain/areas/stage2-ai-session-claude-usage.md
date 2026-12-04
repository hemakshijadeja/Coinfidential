---
id: stage2-ai-session-claude-usage
title: Stage 2 AI Session - How We Used Claude
type: ai-session
author: Hemakshi
stage: 2
status: active
created: 2026-11-30
source:
  - "Claude Code sessions in the VS Code extension, model Claude Opus 5.5, 2026-11-25 to 2026-11-30 (about 20 chats)"
  - "Git history of this repository, PRs #14 to #33"
related_requirements: [SE-2, SE-3, SK-2, SK-3, SK-4, TQ-7, FR-1, FR-2, FR-3, FR-4, FR-5]
---

# Stage 2 AI Session - How We Used Claude

## Summary

In Stage 2 we used Claude Code for almost every deliverable: three skills, six ADRs, the architecture, database and API documents, and the code for [[FR-1]] to [[FR-5]]. It produced work that passed all the `AGENTS.md` checks, but it also made design choices that no document had decided, and the docs fell behind the code.

## Key points

**Goal:** follow the Stage 2 plan from [[stage1-review-retrospective]], with one short prompt per task, and have a human commit, open a PR and get a review for each one.

### What worked

- **One new chat per task.** Each prompt named one file or one requirement and said "don't commit or push". Every diff was small enough to review, and Claude never committed.
- **`brain-query` for ADRs.** The ADRs cite real brain notes, and Claude marked its own ideas, for example "(my suggestion)" for INR and USD in ADR-0001.
- **Tests that fail first.** In [[FR-3]], the busy test returned `500` before the fix and `503` after it. The [[FR-2]] same-key race test was run 10 extra times.
- **Running the skill, not just writing it.** The first `local-check` run printed PASS for pytest when pytest had not run, because it read an old exit code. Running it showed the bug.
- **The skill evaluation** for [[TQ-7]] showed `brain-ingest` stopped weak requirement links that an agent without the skill added.

### What failed

- **Claude made decisions for us.** It chose `409` for insufficient funds, a simpler error format instead of RFC 9457, and two extra [[FR-5]] checks. It flagged these, but we only found them by reading its reports.
- **Docs fell behind the code.** The SRS still lists SK-2 to SK-4 as "Not started" and says the skill comparison has not been done. `docs/api.md` had to be changed after FR-5 was built.
- **It did not always read what we asked.** The FR-5 prompt pointed to `SRS_Stage1_Submission.pdf`, but Claude used `docs/SRS.md` instead.
- **Our checks have gaps.** `validate_brain.py` only checks `brain/`, so links in the ADRs were checked by hand.
- **We did not follow two Stage 1 lessons.** Each feature is one large commit, not several small ones, and the `brain-ingest` evaluation was done at the end of the stage, not when the skill was built.
- **Commit authors were taken in turns.** We rotated four accounts on one laptop, so `git log` shows who committed each change, not always who wrote the prompt or reviewed it.

## Relevance to Coinfidential

My recommendations for Stage 3:

- Ask Claude to list every decision it made that no document covers, and record each one in an ADR or the SRS.
- Update the SRS in the same PR as the code it describes.
- Write the commit and PR author as the person who wrote the prompt and reviewed the output.

## Requirements

- [[SE-2]]: Claude wrote the architecture and database design documents.
- [[SE-3]]: Claude drafted ADR-0001 to ADR-0006 with `brain-query`.
- [[SK-2]], [[SK-3]], [[SK-4]]: Claude wrote `brain-refine`, `brain-query` and `local-check`.
- [[TQ-7]]: Claude ran the `brain-ingest` evaluation.
- [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: Claude implemented these, with tests.

## Related notes

- [[stage1-ai-session-setup]]: The Stage 1 session. The same PATH problem with `pytest` came back in `local-check`.
- [[stage1-review-retrospective]]: The Stage 2 plan this session followed.

## Open questions

- Who updates the SK-2 to SK-4 status and Section 6.3 in the SRS?
- Should the extra decisions (409, the error format, the extra FR-5 checks) get their own ADRs?
