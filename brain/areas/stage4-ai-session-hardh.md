---
id: stage4-ai-session-hardh
title: Stage 4 AI Session - Hardh's Use of Claude
type: ai-session
author: Hardh
stage: 4
status: active
created: 2026-12-04
source:
  - "Claude Code session in the VS Code extension, Stage 4 (2026-12-04), branch chore/stage4-final-review"
  - "demo/bruno/, demo/README.md, scripts/issue_token.py, tests/test_issue_token.py and docs/demo-script.md (Parts 1 and 2)"
related_requirements: [FR-1, FR-2, FR-4, FR-5, NFR-5, NFR-7, SE-7, SB-2]
---

# Stage 4 AI Session - Hardh's Use of Claude

## Summary

My Stage 4 tasks were the first two parts of the live demo: starting the server, making tokens with `scripts/issue_token.py`, and showing [[FR-1]] to [[FR-5]] in a Bruno collection of 12 requests. Each request has an assertion on the status code, so the audience sees a green tick for each one. But the collection only works on an empty database, and nothing runs it automatically.

## Key points

**Goal:** a demo of every FR that is safe to run in front of an audience, and a way to get tokens without writing them into any tracked file ([[NFR-5]]).

### What worked

- **Tokens stay out of the repo.** `issue_token.py` saves only the token's hash and prints the token once. The Bruno token variables are secrets, so they are never written into the `.bru` files. `tests/test_issue_token.py` has 7 tests for the script.
- **The demo shows the hard cases.** Besides the normal transfer, it shows a retry with the same key, a reused key with a different amount, a negative amount, a second reversal and a user calling the admin-only reconciliation.
- **A backup plan.** The demo script says to use Swagger UI at `/docs` if Bruno will not open.

### What failed

- **The collection depends on the database state.** It expects Asha and Ravi to be accounts 3 and 4 and uses a fixed key, `demo-transfer-001`, so it only works on an empty database. The demo has to move the old `coinfidential.db` out of the way first.
- **Nothing runs the Bruno collection.** CI does not run it, so it could break without anyone noticing before the demo.
- **Three tokens are pasted by hand.** The presenter copies one admin and two user tokens into Bruno during the demo, and the admin token expires after 1 hour.
- **My Stage 3 questions are still open.** We never decided on checking wallet ownership before the same-wallet check, or on limiting idempotency keys to printable characters, and [[NFR-7]] still has no test ([[stage3-ai-session-hardh]]).

## Relevance to Coinfidential

My own takeaways:

- Run the Bruno collection in CI with the Bruno CLI, on a fresh database.
- Let the collection read the account IDs from the responses instead of expecting 3 and 4.

## Requirements

- [[FR-1]], [[FR-2]], [[FR-4]], [[FR-5]]: Each has requests in the Bruno collection. FR-3 is shown by `simulate-transfer` instead.
- [[NFR-5]]: Tokens are stored only as hashes and kept out of tracked files.
- [[SE-7]]: The collection and `demo/README.md` show how to call the API.
- [[NFR-7]]: Still has no test.
- [[SB-2]]: This note feeds my section of [[stage4-review-retrospective]].

## Related notes

- [[stage4-review-retrospective]]: The Stage 4 review. This note is the detail behind my section.
- [[stage3-ai-session-hardh]]: My Stage 3 note, where the open questions come from.
- [[financial-api-security-and-validation]]: The research behind the rejected requests in the demo.

## Open questions

- Should a transfer check who owns the wallet before checking that it is not sending to itself?
- Should idempotency keys be limited to printable characters?
