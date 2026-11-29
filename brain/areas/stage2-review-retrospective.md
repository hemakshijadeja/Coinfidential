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
