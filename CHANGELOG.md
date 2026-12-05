# Changelog

All the main changes to Coinfidential are listed here.

## Unreleased

### Added

- A simple web UI in `frontend/` (plain HTML, CSS and JavaScript, no build step), served by the app at `/ui/`. `/` redirects to it. It covers creating accounts, viewing wallets, sending money with an idempotency key (including a "retry with same key" button), viewing and reversing transfers, and reconciliation, with a log of every request and reply. Tokens are never saved.
- `tests/test_frontend.py`: the page is served, `/` redirects to it, and it does not appear in the API schema.

## v1.0.0 - Stage 4

Stage 4 was the final review. We got the project ready for the live demo and the final submission.

### Added

- Added `scripts/issue_token.py`, which makes admin and user tokens for the demo. Only the token's hash is saved, and the token is printed once.
- Added `scripts/export_openapi.py`, which writes the API schema to `docs/openapi.json`.
- Added tests for the token script (`tests/test_issue_token.py`) and a test that fails if `docs/openapi.json` is out of date (`tests/test_openapi.py`).
- Added a Bruno collection for the live demo (`demo/bruno/`), with 12 requests that go through FR-1 to FR-5, and steps for running it (`demo/README.md`).
- Wrote the user guide (`docs/user-guide.md`), with examples and common errors.
- Wrote the live demo script (`docs/demo-script.md`), with the running order and who presents each part.
- Wrote the FR-3 walkthrough from brain note to ADR, code and test (`docs/walkthrough-fr-3.md`).
- Ran the evaluations for all five skills again, and ran `local-check` and `simulate-transfer`, before the final submission (`docs/skill-evaluations.md`).
- Recorded the final test results: 504 tests passed with 97% coverage (`docs/testing/ci-results.md`).
- Added the files in the paths the course submissions ask for:
  - `skills/`: all five skills, with the brain skills in `skills/brain/`. `scripts/sync_skills.py` copies them to `.claude/skills/` for Claude Code.
  - `docs/testing.md`: one testing document with the plan, 36 main test cases, the execution results (508 tests passed, 97% coverage) and the skill evaluation results.
  - `docs/traceability.md`: the full traceability matrix, from requirement to issue, PR, test, skill and brain note.
  - `docs/design.md`: the design summary, a list of every UML and ER diagram, and a new class diagram.
- Added `tests/test_validate_skills.py`.

### Changed

- Added `get_account` to the `WalletStore` interface and to `SqliteStore`, so the token script can check that an account exists.
- Rewrote the README with the features, how to get tokens, how to run the demo, the skills and a list of the docs.
- Updated `AGENTS.md` to say the project is at Stage 4, and to explain the `skills/` layout and the sync script.
- Moved the defect log from `docs/testing/defect-log.md` to `docs/defects.md`.
- `validate_skills.py` now checks the skills in `skills/` and fails if `.claude/skills/` is out of sync.
- Added the `tokens` table to the ER diagram, and updated the start of `docs/architecture.md` now that the code is built.
- Updated the SRS: SE-7 and SB-2 now point to the Stage 4 docs, Stage 4 is marked done in the roadmap, and the known gaps are up to date.

## v0.3.0 - Stage 3

Stage 3 was about testing. We wrote tests at every level and evaluated all five skills.

### Added

- Wrote the test plan (`docs/testing/test-plan.md`), with an owner for each test level.
- Added unit tests for the money maths, ledger balance checks and idempotency hashing (`tests/unit/`).
- Added integration tests for rollback, the append-only triggers, WAL mode, fresh test databases and concurrent payments (`tests/integration/`).
- Added system tests for FR-1 to FR-5 and a full user journey through the API (`tests/system/`).
- Added security tests for bad tokens, other people's wallets, bad amounts, malformed IDs (including SQL injection), sending to the same wallet, bad idempotency keys and extra fields. They also check that errors never echo the input (`tests/security/`).
- Added the `simulate-transfer` skill and its evaluation script.
- Added test coverage to CI, and recorded the results in `docs/testing/ci-results.md`.
- Started the defect log (`docs/testing/defect-log.md`).
- Ran the evaluations for all five skills again before the submission (`docs/skill-evaluations.md`).
- Added Stage 3 ai-session notes and the Stage 3 review note to the brain.

### Fixed

- D-01: `INSERT OR REPLACE` could rewrite ledger entries on a database connection with `recursive_triggers` turned off. New triggers block it, and reconciliation reports it if those triggers are missing.

### Changed

- Updated the SRS: the traceability matrix now lists the real test files and pull requests, and the skill and test statuses are up to date.

## v0.2.0 - Stage 2

Stage 2 was about design, the brain skills and building the first version of the features.

### Added

- Wrote the architecture document with a component diagram.
- Wrote the database design with an ER diagram and sequence diagrams for reversal and reconciliation.
- Wrote the API spec for FR-1 to FR-5.
- Added 6 ADRs in `docs/adr/`: supported currencies, no partial reversals, tamper detection, `BEGIN IMMEDIATE` locking, token format and lifetime, and the storage provider interface.
- Added the `brain-refine`, `brain-query` and `local-check` skills.
- Added the SQLite storage layer (WAL mode, integer money, append-only triggers).
- Built wallet creation (FR-1), idempotent transfers (FR-2), concurrency safety (FR-3), reversals with tamper detection (FR-4) and ledger reconciliation (FR-5), with tests.
- Ran skill evaluations for all four skills (`docs/skill-evaluations.md`).
- Each of us wrote an ai-session note, and we wrote the Stage 2 review note together.

### Changed

- Added a table of reconciliation check values to the API spec.

## v0.1.0 - Stage 1

Stage 1 was about requirements and setting up the project.

### Added

- Set up the repo with `.gitignore` and a README.
- Added a basic FastAPI app with a `/health` endpoint.
- Added the CI pipeline (compile check, ruff, pytest, secret scan, skill and brain validation).
- Added `AGENTS.md` with our rules for Git, the Second Brain and Agent Skills.
- Added the `brain-ingest` skill.
- Added research notes to the Second Brain (`brain/`) on:
  - SQLite WAL mode, concurrency and race safety
  - Idempotency, immutable audit trail and reconciliation
  - Security validation and the agent skills setup
- Wrote the Stage 1 review note.
- Wrote the SRS in IEEE format, with diagrams and links to our GitHub issues.

### Changed

- Did a formal GitHub review of the Stage 1 work and fixed the gaps it found.
- Simplified the SRS to make it easier to read.
