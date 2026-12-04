# Changelog

All the main changes to Coinfidential are listed here.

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
