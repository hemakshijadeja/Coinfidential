---
id: stage2-ai-session-hardh
title: Stage 2 AI Session - Hardh's Use of Claude
type: ai-session
author: Hardh
stage: 2
status: active
created: 2026-11-30
source:
  - "Claude Code sessions in the VS Code extension, Stage 2 (2026-11-26 to 2026-11-30)"
  - "Commits a4338ff, 634d9c7, 7a1f3e9, 549a2be, e7dfa4d, 5417410 and 2a40504, and docs/skill-evaluations.md"
related_requirements: [SK-3, SE-3, FR-5, TQ-7]
---

# Stage 2 AI Session - Hardh's Use of Claude

## Summary

My Stage 2 tasks were the `brain-query` skill, ADR-0003 (tamper detection), ADR-0005 (access tokens), the API spec draft, [[FR-5]] reconciliation and the `brain-query` evaluation. Claude wrote first drafts of all of them. The code and evaluation passed, but Claude added checks nobody asked for and I tested the skill four days after writing it.

## Key points

**Goal:** use Claude to draft each deliverable from the brain notes and the SRS, then check it and commit it myself.

### What worked

- **Code follows the ADR.** ADR-0003 set the hash chain first, so the FR-5 check just calls the existing `find_tampered_entry()` instead of inventing its own tamper check.
- **Reconciliation tests.** `tests/test_fr5_reconciliation.py` has 16 tests covering each kind of problem the check reports.
- **A control run for the evaluation.** For [[TQ-7]], 4 deliberately bad answers passed only 9 of 17 checks, so the checks can catch failures. After following the skill, Claude passed 17 of 17, and it did not invent an answer for the question the brain does not cover.

### What failed

- **Extra checks no document decided.** Claude added the `triggers` and `unknown_wallet` checks to FR-5. They are useful, but neither the SRS nor an ADR asked for them, and I only noticed them by reading its report.
- **The API doc fell behind.** My `docs/api.md` draft was written before FR-5 and had to be fixed afterwards with a table of `check` values.
- **Prompt not followed.** The FR-5 prompt pointed to `SRS_Stage1_Submission.pdf`, but Claude used `docs/SRS.md` instead.
- **General knowledge in a brain answer.** In one evaluation draft Claude wrote `422 Unprocessable Content`, a name not in our notes. I removed it, but the script cannot catch this, because it only checks which notes are listed.
- **Weak evaluation.** The same session wrote the questions, the checks and the answers, and question 1 is the example in `SKILL.md`. It is a spot check, not proof.
- **Big commit and stale docs.** FR-5 was one commit of about 470 lines. ADR-0003 and ADR-0005 still say "Proposed", and the SRS still lists [[SK-3]] as "Not started".

## Relevance to Coinfidential

My own takeaways for Stage 3:

- Ask Claude to list any behavior not in the SRS or an ADR before writing code, and write an ADR for anything we keep.
- Update `docs/api.md` in the same PR as the code it describes.
- Have a different member write the evaluation questions than the one who runs the skill.
- Mark ADRs "Accepted" once the code that uses them is merged.

## Requirements

- [[SK-3]]: Claude wrote the `brain-query` skill.
- [[SE-3]]: Claude drafted ADR-0003 and ADR-0005.
- [[FR-5]]: Claude wrote the reconciliation check, its endpoint and tests.
- [[TQ-7]]: I ran the `brain-query` evaluation with `scripts/evaluate_brain_query.py`.

## Related notes

- [[stage2-ai-session-claude-usage]]: The team's Stage 2 AI session note. This note is my part of it.
- [[stage2-review-retrospective]]: The Stage 2 review.
- [[ledger-reconciliation-algorithms]]: The research behind FR-5.
- [[immutable-audit-trail-and-reversals]]: The research behind the hash chain in ADR-0003.

## Open questions

- Should the `triggers` and `unknown_wallet` checks get an ADR, or be added to FR-5 in the SRS?
