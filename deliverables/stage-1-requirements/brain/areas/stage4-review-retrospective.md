---
id: stage4-review-retrospective
title: Stage 4 Review and Retrospective
type: review
author: Hemakshi
stage: 4
status: active
created: 2026-12-04
source:
  - "Git history of this repository, branch chore/stage4-final-review"
  - "Each member's own view of Stage 4 and of the whole project"
related_requirements: [SB-2, SE-5, SE-7, SK-3, SK-4, SK-5, TQ-1, TQ-7, NFR-5, NFR-8, NFR-7, FR-1, FR-2, FR-3, FR-4, FR-5]
---

# Stage 4 Review and Retrospective

## Summary

This is the Stage 4 review note for [[SB-2]], and the final one for the project. Each member adds their own section on what worked, what didn't and what we would change for the whole project. It follows on from [[stage3-review-retrospective]].

Over four stages we built what we planned. Stage 1 gave the SRS, `AGENTS.md`, CI, the brain with its research notes and `brain-ingest`. Stage 2 built [[FR-1]] to [[FR-5]], the ADRs, `brain-refine`, `brain-query` and `local-check`. Stage 3 added tests at every level, `simulate-transfer` and the defect log. Stage 4 added the live demo, the user guide, the OpenAPI file and the v1.0.0 release. The final recorded run had 504 tests passing with 97% coverage of `app/` (508 after the 4 tests for `validate_skills.py` were added), and all five skills passed their evaluations ([[TQ-7]]). The tests found one real defect, D-01, which was fixed with a regression test.

All four of us agree on what worked: deciding from research before coding, the money rules in `AGENTS.md`, and CI with the validators catching mistakes early. We also agree on what didn't: Claude's first drafts needed a full read every time, and items we found were carried from stage to stage and some never closed. These are the [[NFR-7]] test, the with-and-without comparison for four of the skills, and the open behaviour questions in Hemakshi's and Hardh's notes. The demo material also depends on fixed details: line numbers in the FR-3 walkthrough and account IDs in the Bruno collection. The main change for next time is to give every open item an owner and close it in the stage it is found.

## Key points

### Hemakshi

**What worked**

- The rules in `AGENTS.md` (integer money, one transaction per transfer, idempotency keys, balanced entries) held from Stage 1 to the end. Only one real defect, D-01, was found, and it was fixed with a regression test.
- Research notes came before code. The FR-3 locking choice can be traced from a brain note to an ADR, code and tests, which is what the demo walkthrough shows.
- CI and the validators caught small mistakes in Claude's drafts before they reached `main`. The final run had 504 tests passing with 97% coverage.

**What didn't work**

- Claude's first drafts always needed a full read. It saved typing, not review time.
- Questions we found were left open: the two from my Stage 3 note were never decided, and [[NFR-7]] still has no test.
- Only `brain-ingest` was ever compared with and without the skill ([[TQ-7]]).

**What we would change**

- Decide open questions in the stage they are found, and log each one as a defect or a "won't fix".
- Write the test for each NFR when the NFR is written, not at the end.
- Plan the with-and-without comparison for every skill from the start.
- Test the user guide's examples, like `docs/openapi.json` is tested. Details are in [[stage4-ai-session-hemakshi]].

### Aditya

**What worked**

- Choosing `BEGIN IMMEDIATE` from measured results held up. No concurrency test ever let a balance go below zero, and FR-3 can be traced from a brain note to an ADR, code and tests ([[FR-3]], [[SE-5]]).
- Integration tests on a real SQLite file found the only real defect, D-01, which the earlier tests missed.
- `local-check` gave each of us the same quick check before every pull request ([[SK-4]]).

**What didn't work**

- Docs that point at exact line numbers go out of date. The FR-3 walkthrough's SRS line numbers were already off by one before the demo.
- Claude's first drafts had small mistakes in every stage, so every file had to be read.
- Some cleanups stayed open to the end: `tests/test_fr3_concurrency.py` was never moved into `tests/integration/`, and `local-check` can still pass by calling another server on port 8000.
- The full test suite grew to about 2 minutes, mostly because of the slow FR-5 tests.

**What we would change**

- Write the integration tests on a real database file early, not in Stage 3.
- Link to section or function names in docs instead of line numbers.
- Fix small cleanups in the stage they are found. Details are in [[stage4-ai-session-aditya]].

### Subhadeep

**What worked**

- Every skill had an evaluation script with fault runs, so each stage could show the skills still worked. The final run passed for all five ([[TQ-7]]).
- `simulate-transfer` ([[SK-5]]) runs the whole money flow on a temporary database in about 5 seconds, which makes it a safe demo.
- The 38 unit tests check integer money maths, float rejection and ledger balance checks directly on the functions ([[TQ-1]]).

**What didn't work**

- Only `brain-ingest` was compared with and without the skill. The other four only have script checks.
- The brain skills were run and scored by the same Claude session, once each.
- Fixes I planned in one stage, like the final negative balance check in `simulate-transfer`, did not get done in the next.
- Claude's first drafts failed `ruff` or had guessed output more than once, so everything had to be read.

**What we would change**

- Plan the with-and-without comparison for every skill when the skill is built.
- Have someone other than the author score each evaluation.
- Turn every "what to change" item into a GitHub issue with an owner, so it does not get lost between stages. Details are in [[stage4-ai-session-subhadeep]].

### Hardh

**What worked**

- Security was tested from the start of Stage 3: 156 security tests check bad tokens, other people's wallets, bad amounts and injection, and that no balance changes on a rejected request ([[NFR-5]], [[NFR-8]]).
- Tokens are stored only as hashes, and the demo keeps them out of every tracked file.
- The Bruno collection shows every FR request with an assertion, so a failure in the demo is easy to spot.

**What didn't work**

- The security tests found no bugs, so we cannot show they would catch one.
- Questions were left open across stages: wallet ownership before the same-wallet check, printable idempotency keys, and the missing [[NFR-7]] test.
- The Bruno collection only works on an empty database, and CI does not run it.

**What we would change**

- Add a few broken versions of the code on purpose to show the security tests catch them, as we did for the skills.
- Run the demo requests in CI, so the demo is tested like the code.
- Give each open question an owner and a deadline. Details are in [[stage4-ai-session-hardh]].

## Relevance to Coinfidential

This closes the project. The open items above are the known gaps in `docs/SRS.md`.

## Requirements

- [[SB-2]]: This is the Stage 4 review note.
- [[SE-7]]: The user guide and API docs.
- [[SE-5]]: The FR-3 walkthrough from brain note to test.
- [[SK-3]]: `brain-query`, shown in the live demo.
- [[SK-4]]: `local-check`, run live in the demo.
- [[SK-5]]: `simulate-transfer`, run live in the demo.
- [[TQ-1]]: The unit tests.
- [[NFR-5]], [[NFR-8]]: The security tests and the token handling in the demo.
- [[TQ-7]]: The skill evaluations, and the missing comparisons.
- [[NFR-7]]: Still has no test.
- [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]: The features shown in the demo.

## Related notes

- [[stage3-review-retrospective]]: The Stage 3 review and the plan for Stage 4.
- [[stage4-ai-session-hemakshi]]: Hemakshi's own Stage 4 AI session note.
- [[stage4-ai-session-aditya]]: Aditya's own Stage 4 AI session note.
- [[stage4-ai-session-subhadeep]]: Subhadeep's own Stage 4 AI session note.
- [[stage4-ai-session-hardh]]: Hardh's own Stage 4 AI session note.

## Open questions

- None.
