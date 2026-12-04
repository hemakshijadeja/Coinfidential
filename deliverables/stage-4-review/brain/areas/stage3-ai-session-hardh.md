---
id: stage3-ai-session-hardh
title: Stage 3 AI Session - Hardh's Use of Claude
type: ai-session
author: Hardh
stage: 3
status: active
created: 2026-12-04
source:
  - "Claude Code session in the VS Code extension, Stage 3 (2026-12-04), branch test/stage3-security-and-evaluations"
  - "tests/security/, docs/skill-evaluations.md, docs/SRS.md, CHANGELOG.md and docs/testing/ci-results.md"
related_requirements: [TQ-4, TQ-6, TQ-7, NFR-5, NFR-7, NFR-8, SK-1, SK-2, SK-3, SK-4, SK-5, SE-5]
---

# Stage 3 AI Session - Hardh's Use of Claude

## Summary

My Stage 3 tasks were the security tests and the skill evaluations. Claude wrote 156 security tests in `tests/security/`, ran the evaluations for all five skills, and updated the SRS matrix, the changelog and the CI results. The security tests found no real bug, so nothing was added to the defect log. The final suite is 492 tests, all passing, with 97% coverage of `app/`.

## Key points

**Goal:** use Claude to write the security tests from the SRS list ([[TQ-4]], [[NFR-5]], [[NFR-8]]), run every skill evaluation before the submission ([[TQ-7]]), and bring the SRS traceability matrix ([[SE-5]]), the changelog and the CI results up to date.

### What worked

- **One check for every rejection.** A `bank.check()` helper checks each reply: a 4xx status, our error format, no internal words such as `sqlite` or `traceback`, no echo of what was sent, and no change to any balance or ledger entry.
- **Short tests.** `pytest.mark.parametrize` covers bad tokens on every route, 20 bad amounts, malformed IDs with SQL injection text in the body and the path, bad idempotency keys and extra fields, all in two test files.
- **Looking past the list.** Claude also sent requests the SRS does not list: a 5000-digit number, JSON nested 100,000 levels deep, bad UTF-8 and a non-JSON content type. All were rejected without a 500, so they became tests too.
- **Brain skills run the honest way.** For `brain-refine` ([[SK-2]]) and `brain-query` ([[SK-3]]), Claude followed each skill on a copy outside the repo and then ran the script's `check` mode: 14 of 14 and 17 of 17. The control runs failed as expected. The other three passed too ([[SK-1]], [[SK-4]], [[SK-5]]).
- **Real PR numbers.** The GitHub CLI was not installed, so Claude took the Stage 2 PRs from the merge commits and matched the Stage 3 PRs (#42 to #44) to GitHub's PR refs by commit.
- **Not inventing tests.** No test checks [[NFR-7]], so Claude wrote "None yet" in the matrix and added it as a known gap instead of listing a test that does not exist.

### What failed

- **No bug found.** Every case was rejected cleanly, so the security tests add coverage but no defect.
- **Helpers in `conftest.py` again.** Claude first planned to import helpers from `conftest.py`, the same mistake as in [[stage3-ai-session-aditya]], and changed to a fixture.
- **A broken first run.** The deep-nesting body became a test ID of 100,000 characters and broke the pytest output. Short IDs fixed it.
- **A clumsy test and a skip.** One ownership test came out muddled and had to be rewritten, and one test skipped itself for a starting balance of 0. The skip was changed to a filter, so the final run has no skips.
- **Line endings.** A `sed` edit turned the SRS from CRLF into LF. Claude noticed and changed it back. Later, a script that fixed the line endings of this note emptied it, because it opened the file for writing before reading it. `validate_brain.py` caught it and the note was written again.
- **Self-check limits.** The same session ran `brain-refine` and `brain-query` and then checked them, once each.

## Relevance to Coinfidential

My own takeaways:

- Check what is sent back, not only the status code. NFR-8 is about the reply body, so every security test checks it.
- Two behaviours are not bugs by our docs, but the team should decide on them: sending from someone else's wallet to that same wallet gets 422 instead of 403, and idempotency keys may hold control characters.
- An [[NFR-7]] test would be short: fail if any file in `app/` outside the storage layer imports `sqlite3`.
- Run the validators after every change, even to notes. They caught the emptied note straight away.

## Requirements

- [[TQ-4]], [[NFR-5]]: The security tests in `tests/security/`.
- [[NFR-8]]: Every rejection is checked for internal details and echoed input.
- [[TQ-6]]: Fractional amounts, including `1.0`, are rejected.
- [[TQ-7]], [[SK-1]], [[SK-2]], [[SK-3]], [[SK-4]], [[SK-5]]: The evaluation run for all five skills.
- [[SE-5]]: The updated traceability matrix.
- [[NFR-7]]: Still has no test, recorded as a known gap.

## Related notes

- [[stage3-review-retrospective]]: The Stage 3 review. This note is the detail behind my section.
- [[stage2-ai-session-hardh]]: My Stage 2 session note.
- [[financial-api-security-and-validation]]: The research behind the security test list.
- [[rest-api-error-handling-and-status-codes]]: Why errors must not echo the input.
- [[agent-skills-and-second-brain-architecture]]: How the skills are evaluated.

## Open questions

- Should a transfer check who owns the wallet before checking that it is not sending to itself?
- Should idempotency keys be limited to printable characters?
- [[NFR-7]] is still untested. Who adds the test?
