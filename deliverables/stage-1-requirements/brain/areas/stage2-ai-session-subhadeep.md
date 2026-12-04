---
id: stage2-ai-session-subhadeep
title: Stage 2 AI Session - Subhadeep's Use of Claude
type: ai-session
author: Subhadeep
stage: 2
status: active
created: 2026-11-30
source:
  - "Claude Code sessions in the VS Code extension, Stage 2 (2026-11-25 to 2026-11-30)"
  - "Commits 905586f, b44be2e, 54718b8, 665c696 and c4370af, and docs/skill-evaluations.md"
related_requirements: [SK-2, SE-3, FR-2, FR-4, TQ-7]
---

# Stage 2 AI Session - Subhadeep's Use of Claude

## Summary

My Stage 2 tasks were the `brain-refine` skill, the ADR template and ADR-0002, [[FR-2]] idempotent transfers and [[FR-4]] reversals. Claude wrote first drafts of all of them. The code and tests worked, but I left the skill untested until the last day.

## Key points

**Goal:** use Claude for one task per chat, check each result myself, and commit it by hand.

### What worked

- **ADR before code.** Claude drafted ADR-0002 (no partial reversals) from [[immutable-audit-trail-and-reversals]], so the [[FR-4]] code followed a decision already written down. Claude marked its own idea as "(my suggestion)".
- **Tests for retries and races.** The [[FR-2]] tests check that a retry with the same key gives the same result, and that 8 threads sending the same key move the money only once.
- **Testing the skill on a copy.** For [[TQ-7]] I put an inbox note, a duplicate note and a broken link into a copy of the brain. Claude followed `brain-refine` and fixed all three (14 of 14 checks).

### What failed

- **Big commits.** FR-2 was one commit of about 635 lines and FR-4 one of about 700. That is hard to review, and it repeats the Stage 1 problem.
- **Late evaluation.** I wrote `brain-refine` on the first day of the stage but only tested it on the last day. It has still never been run on the real brain.
- **Gaps I found but did not fix.** `validate_brain.py` only caught the broken link, not the inbox note or the duplicate. The "Links fixed" count in the log entry is also unclear.
- **Docs fell behind.** ADR-0002 still says "Proposed" even though FR-4 is built on it, and the SRS still lists [[SK-2]] as "Not started".

## Relevance to Coinfidential

My own takeaways for Stage 3:

- Split each feature into smaller commits, such as tests first and then the code.
- Test a skill in the same PR that adds it.
- Mark an ADR as "Accepted" when the code that uses it is merged.

## Requirements

- [[SK-2]]: Claude wrote the `brain-refine` skill.
- [[SE-3]]: Claude drafted the ADR template and ADR-0002.
- [[FR-2]]: Claude wrote idempotent transfers and `tests/test_fr2_transfers.py`.
- [[FR-4]]: Claude wrote reversals and `tests/test_fr4_reversals.py`.
- [[TQ-7]]: I ran the `brain-refine` evaluation in `docs/skill-evaluations.md`.

## Related notes

- [[stage2-ai-session-claude-usage]]: The team's Stage 2 AI session note. This note is my part of it.
- [[stage2-review-retrospective]]: The Stage 2 review.
- [[idempotent-api-design-patterns]]: The research behind FR-2.

## Open questions

- Should `validate_brain.py` warn about notes left in `brain/inbox/`?
