---
id: stage2-review-retrospective
title: Stage 2 Review and Retrospective
type: review
author: Hemakshi
stage: 2
status: active
created: 2026-11-30
source:
  - "Git history of this repository, PRs #14 to #33"
  - "Each member's own view of Stage 2"
related_requirements: [SB-2, SE-2, SE-3, SK-2, SK-3, SK-4, TQ-7, FR-1, FR-2, FR-3, FR-4, FR-5]
---

# Stage 2 Review and Retrospective

## Summary

This is the Stage 2 review note for [[SB-2]]. Each member adds their own section on what worked, what didn't and what to change. It follows on from [[stage1-review-retrospective]].

## Key points

### Hemakshi

**What worked**

- Every change went through its own branch and PR (#14 to #33), so each diff was small and easy to review.
- We built the three skills ([[SK-2]], [[SK-3]], [[SK-4]]), six ADRs ([[SE-3]]) and [[FR-1]] to [[FR-5]] with tests.
- Running `local-check` for real found a bug that just reading the skill would have missed.

**What didn't work**

- Claude made some design choices on its own, such as `409` for insufficient funds, and we only noticed them in its reports.
- The docs fell behind the code. The SRS still shows the skills as "Not started".
- Each feature landed as one big commit, and the [[TQ-7]] evaluation was done at the end, not as each skill was built. Both repeat Stage 1 problems.

**What to change in Stage 3**

- Update the SRS and docs in the same PR as the code.
- Record any decision Claude makes in an ADR before merging.
- Make smaller commits, and test each skill as soon as it is built.

### Aditya

**What worked**

- Writing ADR-0004 before the [[FR-3]] code meant the locking fix followed a decision already on paper.
- A failing test first: the FR-3 busy test returned `500` before the fix and `503` after it.
- Running `local-check` for real showed it printed PASS for pytest when pytest had not run.

**What didn't work**

- The storage layer and FR-3 each landed as one large commit, which was hard to review.
- I found two `local-check` gaps (a busy port 8000, a confusing `Stop-Process` error) but only wrote them down.
- The [[TQ-7]] evaluation was done on the last night, not when the skill was built.

**What to change in Stage 3**

- Commit the failing test and the fix separately.
- Evaluate a skill in the same PR that adds it.
- Fix the port check in `local-check`, or state the limit in the skill.

### Subhadeep

**What worked**

- Writing ADR-0002 before the [[FR-4]] code meant reversals followed a decision already on paper.
- The [[FR-2]] tests cover retries and 8 threads sending the same key at once.
- Testing `brain-refine` on a copy of the brain showed it fixes an inbox note, a duplicate and a broken link.

**What didn't work**

- FR-2 and FR-4 each landed as one large commit, which was hard to review.
- `brain-refine` was written on the first day but only tested on the last, and never run on the real brain.
- ADR-0002 still says "Proposed", and `validate_brain.py` misses inbox notes and duplicates.

**What to change in Stage 3**

- Commit tests and code separately.
- Test a skill in the same PR that adds it.
- Mark ADRs as "Accepted" when the code using them is merged.

### Hardh

**What worked**

- Writing ADR-0003 first meant the [[FR-5]] check reused the existing hash-chain check instead of adding its own.
- The FR-5 tests cover each kind of problem the reconciliation check reports.
- The `brain-query` evaluation had a control run: bad answers failed 8 of 17 checks, so the checks can catch mistakes.

**What didn't work**

- Claude added two FR-5 checks that neither the SRS nor an ADR asked for, and I only noticed them in its report.
- `docs/api.md` fell behind FR-5 and had to be fixed afterwards.
- FR-5 landed as one large commit, and I tested `brain-query` four days after writing it.

**What to change in Stage 3**

- Ask Claude to list anything not in the SRS or an ADR before it writes code.
- Update `docs/api.md` in the same PR as the code.
- Have a different member write the evaluation questions than the one who runs the skill.

## Relevance to Coinfidential

Stage 3 covers testing and CI, so these changes should be in place before that work starts.

## Requirements

- [[SB-2]]: This is the Stage 2 review note.
- [[SE-2]], [[SE-3]]: The design documents and ADRs reviewed here.
- [[SK-2]], [[SK-3]], [[SK-4]], [[TQ-7]]: The skills and their evaluation.
- [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: The features built in Stage 2.

## Related notes

- [[stage1-review-retrospective]]: The Stage 1 review and the plan for Stage 2.
- [[stage2-ai-session-claude-usage]]: More detail on how we used Claude in Stage 2.
- [[stage2-ai-session-aditya]]: Aditya's own Stage 2 AI session note.
- [[stage2-ai-session-subhadeep]]: Subhadeep's own Stage 2 AI session note.
- [[stage2-ai-session-hardh]]: Hardh's own Stage 2 AI session note.
