---
id: stage4-ai-session-hemakshi
title: Stage 4 AI Session - Hemakshi's Use of Claude
type: ai-session
author: Hemakshi
stage: 4
status: active
created: 2026-12-04
source:
  - "Claude Code session in the VS Code extension, Stage 4 (2026-12-04), branch chore/stage4-final-review"
  - "docs/user-guide.md, docs/demo-script.md (Part 5) and brain/"
related_requirements: [SE-7, SK-3, SB-2, FR-1, FR-2, FR-3, FR-4, FR-5]
---

# Stage 4 AI Session - Hemakshi's Use of Claude

## Summary

My Stage 4 tasks were the user guide, the `brain-query` part of the live demo, and the Stage 4 notes in the brain. Claude wrote the first draft of `docs/user-guide.md` from the API code and `docs/api.md`, and I checked it. The guide is done, but nothing tests that its examples still work.

## Key points

**Goal:** a short user guide that covers [[FR-1]] to [[FR-5]] with real requests and common errors ([[SE-7]]), and a reliable 4-minute `brain-query` demo ([[SK-3]]).

### What worked

- **Reading the code first.** Claude based the guide on the real routes, status codes and limits, so the rules it states (integer minor units, 1 to 10^12, only INR and USD, `curl.exe` on PowerShell) match the API.
- **One place for tokens.** The guide explains `scripts/issue_token.py`, so a new user does not need to read the code to get a token.
- **Demo questions the brain can answer.** The two `brain-query` questions in Part 5 of the demo script are ones the brain has notes on ([[race-conditions-and-optimistic-locking]], [[idempotent-api-design-patterns]]), and the evaluation passed 17 of 17 checks.

### What failed

- **Untested examples.** The `curl` examples in the guide are not run by any test. `test_openapi.py` keeps `docs/openapi.json` up to date, but the guide can still drift from the API.
- **The demo answer changes every run.** `brain-query` never gives the same wording twice, so the script can only say what the audience should see and tells the presenter to point at the **Notes used** list.
- **My Stage 3 questions are still open.** We never decided if users may send money to a system wallet, or if an admin's reversal keys should be kept apart from the sender's keys ([[stage3-ai-session-hemakshi]]).
- **Still reading everything.** As in Stage 3, I had to read the whole Claude draft before I could trust it.

## Relevance to Coinfidential

My own takeaways:

- A small test that runs the guide's examples against a test client would stop the guide drifting.
- Open behaviour questions should be decided in the same stage they are found, or they stay open until the end.

## Requirements

- [[SE-7]]: The user guide documents the API for users.
- [[SK-3]]: `brain-query` is shown live in Part 5 of the demo.
- [[SB-2]]: This note feeds my section of [[stage4-review-retrospective]].
- [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: Each has a section in the user guide.

## Related notes

- [[stage4-review-retrospective]]: The Stage 4 review. This note is the detail behind my section.
- [[stage3-ai-session-hemakshi]]: My Stage 3 note, where the two open questions come from.

## Open questions

- Should users be allowed to send money to a system wallet?
- Should an admin's reversal keys be kept separately from the sender's keys?
