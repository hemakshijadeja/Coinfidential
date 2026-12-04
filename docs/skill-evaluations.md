# Skill Evaluations (TQ-7)

Each member records their own evaluation results under their name.

## Hemakshi

**Skill:** `brain-ingest` (SK-1). **Date:** 2026-11-30.

### Script evaluation

Command: `python scripts/evaluate_brain_ingest.py` (exit code 0).

| Part | Result |
| --- | --- |
| A: audit of the 11 research notes against 12 rules | 132 of 132 checks passed |
| B: deliberately broken copies of the brain | 20 of 20 cases handled as expected, including the 3 known gaps |

### With and without the skill

Two fresh AI agents ingested the same new source, a short capture on paginating transaction history. Each worked in its own copy of the repository. One agent was told to follow `brain-ingest`. The other had no skill and only `AGENTS.md`. I scored both notes with the same 12 checks from Part A.

| | With skill | Without skill |
| --- | --- | --- |
| Checks passed | 12 of 12 | 11 of 12 |
| `validate_brain.py` | Passed | Passed |
| Requirements linked | NFR-5 | NFR-5, NFR-8, FR-4, SE-3 |
| Own ideas labelled as inferences | Yes | No (failed check A9) |

**Findings**

- With the skill, the agent linked only the requirement the source clearly supports. It also asked under Open questions whether viewing history needs a requirement ID. Without the skill, the agent linked FR-4 and SE-3 on weak grounds.
- Without the skill, the agent did not label its own ideas, so readers could not tell them apart from the source's claims.
- The two notes were otherwise similar. The agent without the skill copied the template from existing notes, so the brain's examples did some of the skill's work.
- Both notes were longer than the source (about 600 words against 186), even though the skill says a note should be shorter. No check catches this.

**Limits:** This comparison used one source and one run each, so it is a spot check, not a measurement.

## Aditya

**Skill:** `local-check`. **Date:** 2026-11-30.

### Normal run

I ran the five steps from the skill in PowerShell on Windows.

| Step | What I checked | Result |
| --- | --- | --- |
| compile | `compileall` exit code 0 | PASS |
| pytest | `python -m pytest` exit code 0 (180 passed) | PASS |
| server | `$server.HasExited` was `False` after 3 seconds | PASS |
| health | `/health` returned `{"status":"ok"}` | PASS |
| stop | process was gone after `Stop-Process` | PASS |

All five steps reported PASS, which is correct because the project is in a working state.

### Failure case

I started the server with a module that does not exist (`app.missing:app` instead of `app.main:app`) to see if the skill catches it.

| Step | Expected | Got |
| --- | --- | --- |
| server | FAIL | FAIL (uvicorn exited with code 3) |
| health | FAIL | FAIL ("Unable to connect to the remote server") |
| stop | PASS | PASS (process already gone) |

**Findings**

- The skill caught the broken server, and the health step failed too, so a bad app would not slip through.
- In the failure case `Stop-Process` printed an error because the process had already exited. The skill still counts this as PASS because it only checks that the process is gone. This is fine, but the error message could confuse someone reading the output.
- If port 8000 is already used by another server, the health step could pass by calling that server instead. The skill tells you to change the port, but it does not check for this itself.

**Limits:** I tried one failure case and one normal run, so this is a spot check.

## Subhadeep

**Skill:** `brain-refine` (SK-2). **Date:** 2026-11-30.

### Setup

`brain-refine` is run by an agent, so I wrote `scripts/evaluate_brain_refine.py` in the same style as `evaluate_brain_ingest.py`. Its `setup` mode copies `brain/`, `scripts/` and `.claude/skills/` to a folder outside the repo and adds three faults. The real `brain/` folder is never changed.

| Fault | What the script adds |
| --- | --- |
| Note in inbox | A raw capture on cursor pagination in `brain/inbox/` |
| Duplicate note | `sqlite-wal-mode-notes`, a short copy of `sqlite-acid-and-wal-concurrency` with one extra point, linked from another note and the index |
| Broken link | A typo, `idempotent-api-desgin-patterns` |

Then Claude followed the skill on the copy, and the script's `check` mode ran 14 checks on the result.

### Results

| Run | Result |
| --- | --- |
| Control: faulty copy, not refined | 3 of 14 checks passed, `validate_brain.py` rejected it (as expected) |
| After running the skill | 14 of 14 checks passed, `validate_brain.py` and `validate_skills.py` passed |

The skill moved the capture to `resources/` and rewrote it as a research note. It copied the extra point into the kept note, deleted the duplicate, pointed both links to the kept note, fixed the typo and added a `refine` entry to the log.

**Findings**

- `validate_brain.py` only caught 1 of the 3 faults, the typo. The inbox note and the duplicate both passed it, so the skill has to read the notes to find them. Running the validator is not enough.
- The skill says to use `git mv`, but the copy was not a Git repo, so a normal move was used. In the real repo this would still work.
- "Links fixed" in the log is unclear. It is not obvious whether a link changed because of a merge counts, so I wrote 2.
- The skill had no source document for the inbox note, so it left `related_requirements` empty and asked about it under Open questions, the same as `brain-ingest` does.

**Limits:** I planted the faults myself and the duplicate was easy to spot. This is one run, so it is a spot check. `brain-refine` has not been run on the real brain yet.

## Hardh

**Skill:** `brain-query` (SK-3). **Date:** 2026-11-30.

### Setup

`brain-query` is run by an agent, so I wrote `scripts/evaluate_brain_query.py` in the same style as the other two evaluation scripts. It has 4 questions. The brain answers 3 of them, and 1 is not covered by any note.

| # | Question | Notes the answer must list |
| --- | --- | --- |
| 1 | How do we stop two transfers from spending the same balance at the same time? | `sqlite-acid-and-wal-concurrency`, `race-conditions-and-optimistic-locking` |
| 2 | Why should we not store money as floats, and what should we use instead? | `integer-minor-units-money-math` |
| 3 | What status code should the API return when an idempotency key is reused with a different payload? | `idempotent-api-design-patterns` |
| 4 | Which exchange rate provider should we use to convert money between currencies? | None |

Claude followed the skill for each question and saved the answers in a folder outside the repo. Then the script's `check` mode ran 17 checks: every answer has a **Notes used** section and all its wikilinks resolve, questions 1 to 3 list the right notes, and question 4 says the brain has no answer, lists no notes and suggests `brain-ingest`.

### Results

| Run | Result |
| --- | --- |
| Control: 4 bad answers (no Notes used, a made-up note, an invented answer for question 4) | 9 of 17 checks passed, so the checks caught them (as expected) |
| After running the skill | 17 of 17 checks passed |

The answers were: `BEGIN IMMEDIATE` with a busy timeout for question 1, integer minor units in `STRICT` tables for question 2, and `422` for question 3. For question 4 it said no note covers exchange rates and wrote `None, the brain has no notes on this.`

**Findings**

- The skill listed its notes every time, and question 3 also listed `rest-api-error-handling-and-status-codes`, which says the same thing.
- For question 4 it did not make up a provider. It mentioned the closest note (an open question about currencies) but did not count it as an answer.
- In one draft, Claude wrote `422 Unprocessable Content`. That name is not in our notes, so it came from general knowledge, which the skill says not to do without saying so. I removed it. The script did not catch it, because it only checks which notes are listed, not whether every sentence comes from them.
- Question 1 is the example question in the skill's own `SKILL.md`, so it was an easy one to pass.

**Limits:** The same Claude session wrote the questions, the checks and the answers, and each question was asked once. This is a spot check.

## Stage 3 - Subhadeep: simulate-transfer

**Skill:** `simulate-transfer` (SK-5). **Date:** 2026-12-01.

### Setup

The skill runs `scripts/simulate_transfer.py`, so I wrote `scripts/evaluate_simulate_transfer.py` to call the same `run()` function, in the same style as `evaluate_brain_query.py`. It does two kinds of runs:

- **Normal runs:** the system is correct, so all 6 steps (setup, transfer, retry, concurrent, reversal, reconcile) must PASS. It runs 3 times, because the concurrent step uses 8 threads and could be flaky.
- **Fault runs:** one thing is broken on purpose and the right step must FAIL, while the steps before it still PASS. This is the control, like the bad answers for `brain-query`.

| Fault | How it is added | Step that must FAIL |
| --- | --- | --- |
| Idempotency key forgotten | `get_idempotency` and `save_idempotency` do nothing | `retry` |
| Debit without balance check | `debit` runs a plain UPDATE with no `balance >= amount` guard | `concurrent` |
| Balance tampered | Ravi's balance is raised by 500 in the database just before the check, with no ledger entry | `reconcile` |
| One-sided ledger entry | A credit of 50 with no matching debit, and Ravi's balance raised to match | `reconcile` |

The script also checks that each run deletes its temporary folder and that the real `coinfidential.db` is never created or changed. The faults only exist inside the evaluation run, so no app code was changed.

### Results

Command: `python scripts/evaluate_simulate_transfer.py` (exit code 0, 15 of 15 checks passed).

| Run | Result |
| --- | --- |
| Normal runs 1 to 3 | 6 of 6 steps PASS each time, temporary folder deleted |
| Idempotency key forgotten | `retry` FAIL: "retry returned a different transfer id, so the money moved twice" |
| Debit without balance check | `concurrent` FAIL: "8 payments succeeded, expected 4" |
| Balance tampered | `reconcile` FAIL: `wallet_balance` problem, stored 1100 against ledger 600 |
| One-sided ledger entry | `reconcile` FAIL: `currency_totals` (debits 2200, credits 2250) and `transaction_balance` problems |
| Real `coinfidential.db` | Not created or changed |

**Findings**

- Every fault was caught at the right step, and the steps before it still passed, so the report points to where the problem is.
- With the unguarded debit, Asha's wallet went to -200, but the final `reconcile` step still passed. This is correct for FR-5, because the ledger entries still match the balances. It does mean only the `concurrent` step catches an overdraft. The skill could add a check that no user wallet is negative at the end.
- With the forgotten key, only `retry` failed. The money moved twice, but every movement was recorded, so the ledger stayed balanced. The `concurrent` step adapted to the lower balance and passed with 2 of 8 payments. So the retry step is the only thing that catches a broken idempotency key.
- The tampered balance and the one-sided entry were both caught by the reconciliation check, which shows the last step is doing real work and is not just calling the endpoint.

**Limits:** I chose the faults myself, and each fault run happened once. The three normal runs all gave the same result, but that does not prove the concurrent step can never be flaky on a slower machine. This is a spot check.

## Stage 3 - full evaluation run (Hardh)

Before the Stage 3 submission I ran the evaluation for all five skills again on the same day, on Windows. For `brain-refine` and `brain-query`, Claude followed the skill on a copy outside the repo, the same way as in Stage 2, and then the script's `check` mode scored the result. The real `brain/` folder was not changed.

| Skill | Date | Checks passed | Notes |
| --- | --- | --- | --- |
| `brain-ingest` (SK-1) | 2026-12-04 | 132 of 132, plus 20 of 20 fault cases | `python scripts/evaluate_brain_ingest.py`, exit code 0. Same totals as Stage 2, including the 3 known gaps, which are still not caught. |
| `brain-refine` (SK-2) | 2026-12-04 | 14 of 14 | `setup`, then the skill, then `check`, exit code 0. The control run (no refine) passed 3 of 14, as expected. The skill moved the inbox note to `resources/`, merged the duplicate WAL note and fixed the typo link. `validate_brain.py` and `validate_skills.py` passed on the copy. |
| `brain-query` (SK-3) | 2026-12-04 | 17 of 17 | `questions`, then the skill, then `check`, exit code 0. The control run (bad answers) passed 9 of 17, as expected. Question 4 (exchange rates) again said the brain has no notes and suggested `brain-ingest`. |
| `local-check` (SK-4) | 2026-12-04 | 5 of 5 steps PASS | Ran the five steps from `SKILL.md` in PowerShell: compile, pytest (492 passed, 1 skipped), server, `/health` returned `ok`, stop. I checked that port 8000 was free first, because of the gap Aditya found. The pytest count includes my new `tests/security/` tests, which were not committed yet. No failure case was run this time. |
| `simulate-transfer` (SK-5) | 2026-12-04 | 15 of 15 | `python scripts/evaluate_simulate_transfer.py`, exit code 0. All 3 normal runs passed every step, and all 4 faults failed at the right step. The real `coinfidential.db` was not created or changed. |

**Limits:** The same Claude session ran the `brain-refine` and `brain-query` skills and then checked them, and each was run once. These numbers show the skills still work at the end of Stage 3. They are not a new comparison with and without the skills.

## Stage 4 - final evaluation run (Subhadeep)

Before the final submission I ran the evaluation for all five skills again on Windows, on the `chore/stage4-final-review` branch with the Stage 4 changes not committed yet. For `brain-refine` and `brain-query`, Claude followed the skill on a copy outside the repo, the same way as in Stages 2 and 3, and then the script's `check` mode scored the result. I checked with `git status` that the real `brain/` folder was not changed.

| Skill | Date | Checks passed | Notes |
| --- | --- | --- | --- |
| `brain-ingest` (SK-1) | 2026-12-04 | 132 of 132, plus 20 of 20 fault cases | `python scripts/evaluate_brain_ingest.py`, exit code 0. Same totals as Stage 3. The 3 known gaps are still not caught. |
| `brain-refine` (SK-2) | 2026-12-04 | 14 of 14 | `setup`, then the skill, then `check`, exit code 0. The control run passed 3 of 14, as expected. The skill moved the inbox note to `resources/`, merged the duplicate WAL note into `sqlite-acid-and-wal-concurrency` and fixed the typo link. `validate_brain.py` and `validate_skills.py` passed on the copy. |
| `brain-query` (SK-3) | 2026-12-04 | 17 of 17 | `questions`, then the skill, then `check`, exit code 0. The control run passed 9 of 17, as expected. The answers were `BEGIN IMMEDIATE` with a busy timeout, integer minor units, and `422`. Question 4 (exchange rates) said the brain has no notes and suggested `brain-ingest`. |
| `local-check` (SK-4) | 2026-12-04 | 5 of 5 steps PASS | Ran the five steps from `SKILL.md` in PowerShell: compile, pytest (504 passed in about 2.5 minutes), server, `/health` returned `ok`, stop. I checked that port 8000 was free first. No failure case was run. |
| `simulate-transfer` (SK-5) | 2026-12-04 | 15 of 15, and 6 of 6 steps PASS | `python scripts/evaluate_simulate_transfer.py`, exit code 0: all 3 normal runs passed and all 4 faults failed at the right step. I also ran the skill itself (`python scripts/simulate_transfer.py`) and every step passed, ending with `balanced, no problems, total still 1000`. The real `coinfidential.db` was not created or changed. |

**Findings**

- The results are the same as in Stage 3, so the Stage 4 changes (the token script, the OpenAPI export and `get_account` in the storage layer) did not break any skill.
- The pytest count went from 492 to 504 because of the 12 new tests in `test_issue_token.py` and `test_openapi.py`.
- `simulate-transfer` and the tests print a `StarletteDeprecationWarning` about `httpx`. It does not change any result, but it shows up in the output during the demo.

**Limits:** The same Claude session ran the `brain-refine` and `brain-query` skills and then checked them, and each was run once. This shows the skills still work at the end of the project. It is not a new comparison with and without the skills.

