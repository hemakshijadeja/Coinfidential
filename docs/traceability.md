# Traceability Matrix (SE-5)

This matrix follows each requirement through the chain the course asks for: **requirement → issue → PR → test → skill → brain note**. The requirements are defined in `docs/SRS.md`, and Section 6.4.3 of the SRS has the same matrix in short form.

How to read it:

- **Issue:** each group of requirements has one tracking issue: #7 (FR), #8 (NFR), #9 (SK), #10 (TQ and Security Testing), #11 (SE) and #12 (SB).
- **PR:** Stage 1 PRs are #1 to #6 and Stage 2 PRs are #13 to #41. Stage 3 PRs are #42 (system tests and test plan), #43 (unit tests and `simulate-transfer`) and #44 (integration and concurrency tests). The Stage 3 security tests and skill evaluations were merged as commit `24a0f3f`. "Stage 4 PR" means the final PR from `chore/stage4-final-review`.
- **Tests:** paths are from the repo root. `scripts/` evaluations are used where a skill or the brain is checked instead of the app.
- **Brain note:** the research note in `brain/` that the decision is based on.

## Functional requirements

| Requirement | Issue | PR | Tests | Skill | Brain note |
| --- | --- | --- | --- | --- | --- |
| FR-1 Wallet initialization | #7 | #1 research; #28, #29 built; #42, #44 tests | `tests/test_fr1_wallets.py`, `tests/test_storage.py`, `tests/system/test_system_fr1_wallets.py`, `tests/system/test_system_journey.py`, `tests/integration/test_integration_rollback.py` | SK-5 | [[double-entry-bookkeeping-principles]] |
| FR-2 Idempotent transfers | #7 | #3 research; #30 built; #42, #43, #44 tests | `tests/test_fr2_transfers.py`, `tests/unit/test_unit_idempotency.py`, `tests/system/test_system_fr2_transfers.py`, `tests/integration/test_integration_rollback.py`, `tests/integration/test_integration_concurrency.py` | SK-5 | [[idempotent-api-design-patterns]] |
| FR-3 Concurrency and race prevention | #7 | #2 research; #31 built; #42, #44 tests | `tests/test_fr3_concurrency.py`, `tests/test_storage.py`, `tests/system/test_system_fr3_concurrency.py`, `tests/integration/test_integration_concurrency.py` | SK-5 | [[race-conditions-and-optimistic-locking]] |
| FR-4 Immutable audit trail and reversals | #7 | #3 research; #32 built; #42, #44 tests | `tests/test_fr4_reversals.py`, `tests/test_storage.py`, `tests/system/test_system_fr4_reversals.py`, `tests/integration/test_integration_triggers.py`, `tests/integration/test_integration_rollback.py` | SK-5 | [[immutable-audit-trail-and-reversals]] |
| FR-5 Ledger reconciliation | #7 | #3 research; #33, #34 built; #42, #43, #44 tests | `tests/test_fr5_reconciliation.py`, `tests/unit/test_unit_ledger_balance.py`, `tests/system/test_system_fr5_reconciliation.py`, `tests/integration/test_integration_concurrency.py` | SK-5 | [[ledger-reconciliation-algorithms]] |

## Non-functional requirements

| Requirement | Issue | PR | Tests | Skill | Brain note |
| --- | --- | --- | --- | --- | --- |
| NFR-1 ACID atomicity | #8 | #2 research; #28 built; #44 tests | `tests/test_storage.py`, `tests/integration/test_integration_rollback.py`, `tests/integration/test_integration_wal.py` | SK-4 | [[sqlite-acid-and-wal-concurrency]] |
| NFR-2 Concurrency and locking | #8 | #2 research; #31 built; #42, #44 tests | `tests/test_fr3_concurrency.py`, `tests/system/test_system_fr3_concurrency.py`, `tests/integration/test_integration_concurrency.py` | SK-5 | [[race-conditions-and-optimistic-locking]] |
| NFR-3 Minor-unit precision | #8 | #1 research; #28 built; #43 tests; `24a0f3f` | `tests/unit/test_unit_money.py`, `tests/test_storage.py`, `tests/security/test_security_inputs.py` | SK-4 | [[integer-minor-units-money-math]] |
| NFR-4 Audit immutability | #8 | #3 research; #28, #32 built; #42, #44 tests | `tests/test_storage.py`, `tests/test_fr4_reversals.py`, `tests/system/test_system_fr4_reversals.py`, `tests/integration/test_integration_triggers.py` | SK-4 | [[immutable-audit-trail-and-reversals]] |
| NFR-5 Input security and authentication | #8 | #4 research; #23, #29 built; `24a0f3f` | `tests/security/test_security_auth.py`, `tests/security/test_security_inputs.py`, `tests/test_issue_token.py` | SK-4 | [[financial-api-security-and-validation]] |
| NFR-6 CI test database isolation | #8 | #2 research; #28 built; #42, #44 tests | `tests/conftest.py`, `tests/integration/test_integration_fresh_db.py` | SK-4 | [[provider-interface-isolation]] |
| NFR-7 Provider interface decoupling | #8 | #2 research; #24, #28 built | No automated test yet (see the SRS Known Gaps) | SK-4 | [[provider-interface-isolation]] |
| NFR-8 Structured error handling | #8 | #1 research; #29 built; #42 tests; `24a0f3f` | `tests/system/test_system_fr2_transfers.py`, `tests/system/test_system_fr3_concurrency.py`, `tests/security/test_security_auth.py`, `tests/security/test_security_inputs.py` | SK-4 | [[rest-api-error-handling-and-status-codes]] |

## Skill requirements

| Requirement | Issue | PR | Tests | Skill file | Brain note |
| --- | --- | --- | --- | --- | --- |
| SK-1 brain-ingest | #9 | #1 built; #35 to #37 evaluated; `24a0f3f`; Stage 4 PR | `scripts/evaluate_brain_ingest.py` | `skills/brain/brain-ingest/SKILL.md` | [[agent-skills-and-second-brain-architecture]] |
| SK-2 brain-refine | #9 | #15 built; #39 evaluated; `24a0f3f`; Stage 4 PR | `scripts/evaluate_brain_refine.py` | `skills/brain/brain-refine/SKILL.md` | [[agent-skills-and-second-brain-architecture]] |
| SK-3 brain-query | #9 | #16 built; #40 evaluated; `24a0f3f`; Stage 4 PR | `scripts/evaluate_brain_query.py` | `skills/brain/brain-query/SKILL.md` | [[agent-skills-and-second-brain-architecture]] |
| SK-4 local-check | #9 | #17 built; #38 evaluated; `24a0f3f`; Stage 4 PR | Manual run, recorded in `docs/skill-evaluations.md` | `skills/local-check/SKILL.md` | [[provider-interface-isolation]] |
| SK-5 simulate-transfer | #9 | #43 built and evaluated; `24a0f3f`; Stage 4 PR | `scripts/evaluate_simulate_transfer.py` | `skills/simulate-transfer/SKILL.md` | [[race-conditions-and-optimistic-locking]], [[idempotent-api-design-patterns]] |

All five skills are checked by `scripts/validate_skills.py` and `tests/test_validate_skills.py`, which also check that the copies in `.claude/skills/` match `skills/`.

## Testing and quality requirements

| Requirement | Issue | PR | Tests | Skill | Brain note |
| --- | --- | --- | --- | --- | --- |
| TQ-1 Unit tests | #10 | #43 | `tests/unit/test_unit_idempotency.py`, `tests/unit/test_unit_ledger_balance.py`, `tests/unit/test_unit_money.py` | SK-4 | [[idempotent-api-design-patterns]] |
| TQ-2 Integration and rollback tests | #10 | #44 | `tests/integration/test_integration_rollback.py`, `tests/integration/test_integration_triggers.py`, `tests/integration/test_integration_wal.py` | SK-4 | [[sqlite-acid-and-wal-concurrency]] |
| TQ-3 System tests for FR-1 to FR-5 | #10 | #42 | `tests/system/test_system_fr1_wallets.py` to `tests/system/test_system_fr5_reconciliation.py`, `tests/system/test_system_journey.py` | SK-4, SK-5 | [[rest-api-error-handling-and-status-codes]] |
| TQ-4 Negative and concurrency tests | #10 | #42, #44; `24a0f3f` | `tests/security/test_security_auth.py`, `tests/security/test_security_inputs.py`, `tests/system/test_system_fr3_concurrency.py`, `tests/integration/test_integration_concurrency.py` | SK-4, SK-5 | [[financial-api-security-and-validation]] |
| TQ-5 Isolated test database | #10 | #1 checks; #28, #42, #44 | `tests/conftest.py`, `tests/integration/test_integration_fresh_db.py` | SK-4 | [[provider-interface-isolation]] |
| TQ-6 No floating-point errors | #10 | #28, #43; `24a0f3f` | `tests/unit/test_unit_money.py`, `tests/test_storage.py`, `tests/security/test_security_inputs.py` | SK-4 | [[integer-minor-units-money-math]] |
| TQ-7 Skill evaluations | #10 | #5, #6; #35 to #40; #43; `24a0f3f`; Stage 4 PR | All `scripts/evaluate_*.py`, results in `docs/testing.md` and `docs/skill-evaluations.md` | SK-1 to SK-5 | [[agent-skills-and-second-brain-architecture]] |
| TQ-8 Regression tests for defects | #10 | #42, #44 | `tests/integration/test_integration_triggers.py::test_fr4_plain_connection_cannot_change_ledger` (D-01, see `docs/defects.md`) | SK-4 | [[immutable-audit-trail-and-reversals]] |
| Security Testing | #10 | #4 research; `24a0f3f` | `tests/security/test_security_auth.py`, `tests/security/test_security_inputs.py` | SK-4 | [[financial-api-security-and-validation]] |

## Software engineering requirements

| Requirement | Issue | PR | Evidence | Skill | Brain note |
| --- | --- | --- | --- | --- | --- |
| SE-1 SRS | #11 | #5, #6, #13 | `docs/SRS.md`, `tests/test_srs.py` | SK-3 | [[stage1-review-retrospective]] |
| SE-2 Architecture and design docs | #11 | #25, #26; Stage 4 PR | `docs/design.md`, `docs/architecture.md`, `docs/database-design.md` | SK-3 | [[provider-interface-isolation]] |
| SE-3 ADRs | #11 | #18 to #24 | `docs/adr/0001` to `docs/adr/0006`, each citing brain notes | SK-3 | [[sqlite-acid-and-wal-concurrency]] |
| SE-4 Development plan | #11 | #4, #5, #6; `24a0f3f` | SRS Sections 6.4.1 and 6.4.2 | None | [[stage1-review-retrospective]] |
| SE-5 Traceability matrix | #11 | #5, #6; `24a0f3f`; Stage 4 PR | This file and SRS Section 6.4.3 | None | [[stage3-review-retrospective]] |
| SE-6 Provider interface | #11 | #2 research; #24, #28 built | `app/storage/base.py`, `tests/test_storage.py`, `tests/integration/test_integration_fresh_db.py` | SK-4 | [[provider-interface-isolation]] |
| SE-7 User and API docs | #11 | #27, #34; Stage 4 PR | `docs/user-guide.md`, `docs/api.md`, `docs/openapi.json`, `tests/test_openapi.py` | None | [[rest-api-error-handling-and-status-codes]] |

## Second Brain requirements

| Requirement | Issue | PR | Evidence | Skill | Brain note |
| --- | --- | --- | --- | --- | --- |
| SB-1 Wikilinks | #12 | #1; #39 | `scripts/validate_brain.py` | SK-1, SK-2 | [[agent-skills-and-second-brain-architecture]] |
| SB-2 Review note each stage | #12 | #1, #4; #35 to #40; #42 to #44; Stage 4 PR | `brain/areas/stage1-review-retrospective.md` to `stage4-review-retrospective.md` | None | [[stage2-review-retrospective]], [[stage3-review-retrospective]] |
| SB-3 ADRs and skills cite notes | #12 | #1; #15, #16, #17; #43 | `scripts/validate_skills.py`, the ADRs in `docs/adr/` | SK-1 | [[agent-skills-and-second-brain-architecture]] |
| SB-4 AGENTS.md | #12 | #1; Stage 4 PR | `AGENTS.md` | None | [[stage1-ai-session-setup]] |
| SB-5 Brain changes through PRs | #12 | #1 to #6; #13 to #44 | Git history | None | [[stage1-review-retrospective]] |
| SB-6 Every member writes notes | #12 | #1 to #4; #35 to #40; #42 to #44 | `brain/areas/stage2-ai-session-*.md`, `brain/areas/stage3-ai-session-*.md` | None | [[stage3-review-retrospective]] |
