# Second Brain Log

Append-only record of changes to the brain, oldest first. Do not edit past entries. See [[index]] for the catalog of notes.

## [2026-11-08] init | Second Brain created

- Created the PARA folders, [[index]] and this log.
- Notes added: none.

## [2026-11-08] ingest | Member 1 Stage 1 research and AI session notes

- Source: Financial_Ledger.pdf, SDLC_and_Workflow.pdf, SQLite and Python documentation, Countingup and Formance articles, local experiments, and the Stage 1 Claude Code session
- Notes added: [[double-entry-bookkeeping-principles]], [[integer-minor-units-money-math]], [[stage1-ai-session-setup]]
- Notes updated: [[index]]
- Requirements linked: [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]], [[TQ-1]], [[TQ-4]], [[TQ-6]], [[SB-1]], [[SB-2]], [[SB-3]], [[SB-4]], [[SB-5]], [[SE-3]]

## [2026-11-08] ingest | Member 1 REST research note, Stage 1 review draft and schema migration

- Source: RFC 9110, RFC 9457, IETF Idempotency-Key draft-08, FastAPI documentation, Financial_Ledger.pdf, SDLC_and_Workflow.pdf and local experiments
- Notes added: [[rest-api-error-handling-and-status-codes]], [[stage1-review-retrospective]]
- Notes updated: [[index]], [[double-entry-bookkeeping-principles]], [[integer-minor-units-money-math]], [[stage1-ai-session-setup]]
- Requirements linked: [[FR-2]], [[FR-5]], [[TQ-3]], [[TQ-4]], [[TQ-7]], [[SE-1]], [[SE-3]], [[SE-7]], [[SB-2]], [[SB-6]]


## [2026-11-08] ingest | Member 3 idempotency, audit trail and reconciliation research notes

- Source: Financial_Ledger.pdf, IETF Idempotency-Key draft-08, Stripe API documentation, RFC 8785, Python hashlib documentation, SQLite documentation, Countingup article and local experiments
- Notes added: [[idempotent-api-design-patterns]], [[immutable-audit-trail-and-reversals]], [[ledger-reconciliation-algorithms]]
- Notes updated: [[index]]
- Requirements linked: [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]], [[TQ-1]], [[TQ-2]], [[TQ-3]], [[TQ-4]], [[TQ-6]], [[SE-3]]

## [2026-11-08] ingest | Member 2 concurrency and storage research notes

- Source: Financial_Ledger.pdf, SDLC_and_Workflow.pdf, SQLite documentation, Python sqlite3 documentation, CWE-367, Martin Fowler's pattern catalog, FastAPI and pytest documentation, and local experiments
- Notes added: [[sqlite-acid-and-wal-concurrency]], [[race-conditions-and-optimistic-locking]], [[provider-interface-isolation]]
- Notes updated: [[index]]
- Requirements linked: [[FR-3]], [[FR-5]], [[TQ-1]], [[TQ-2]], [[TQ-3]], [[TQ-4]], [[TQ-5]], [[SE-3]], [[SE-6]], [[FR-2]]

## [2026-11-09] ingest | Member 4 security and skills research notes, and Stage 1 review completed

- Source: Financial_Ledger.pdf, SDLC_and_Workflow.pdf, OWASP Input Validation Cheat Sheet, OWASP API Security Top 10 2023, Pydantic documentation, Python sqlite3 documentation, Agent Skills documentation, skills-ref 0.1.1, Git history, GitHub public API and local experiments
- Notes added: [[financial-api-security-and-validation]], [[agent-skills-and-second-brain-architecture]]
- Notes updated: [[index]], [[stage1-review-retrospective]]
- Requirements linked: [[TQ-1]], [[TQ-4]], [[TQ-6]], [[TQ-7]], [[FR-1]], [[FR-2]], [[FR-5]], [[SK-1]], [[SK-2]], [[SK-3]], [[SK-4]], [[SK-5]], [[SB-1]], [[SB-2]], [[SB-3]], [[SB-4]], [[SB-5]], [[SB-6]], [[SE-1]], [[SE-2]], [[SE-3]], [[SE-4]], [[SE-5]]

## [2026-11-09] srs | Stage 1 SRS and brain-ingest skill evaluation

- Source: Financial_Ledger.pdf, SDLC_and_Workflow.pdf, all research notes, Git history, GitHub public API and `scripts/evaluate_brain_ingest.py`
- Document added: [SRS](../docs/SRS.md), which also defines NFR-1 to NFR-8 and SK-1 to SK-5
- Notes added: none
- Notes updated: [[index]], [[stage1-review-retrospective]], [[agent-skills-and-second-brain-architecture]], [[double-entry-bookkeeping-principles]]
- Evaluation: first run 131/132 assertions, with SE-3 missing from the frontmatter of [[double-entry-bookkeeping-principles]]. Second run 132/132 after the fix. Verdict: partial, because no comparison with and without the skill has been run
- Requirements linked: [[SE-1]], [[SE-4]], [[SE-5]], [[TQ-7]], [[SK-1]]

## [2026-11-09] srs | SRS restructured to IEEE format, authentication and amount limit decided

- Source: The team's IEEE outline, the existing [SRS](../docs/SRS.md) and RFC 6750
- Notes added: none
- Notes updated: [[stage1-review-retrospective]], [[agent-skills-and-second-brain-architecture]], [[financial-api-security-and-validation]], [[ledger-reconciliation-algorithms]], [[immutable-audit-trail-and-reversals]]
- Decisions closed: `Authorization: Bearer <token>` required on all REST endpoints, and an amount limit of 10^12 minor units per transaction
- Requirements linked: [[SE-1]], [[NFR-5]], [[FR-5]]

## [2026-11-09] srs | SRS trimmed to requirements, and team names added

- Source: Team review of the [SRS](../docs/SRS.md) for length and restrictiveness
- Notes added: none
- Notes updated: none
- Changes: moved design detail to the research notes and Stage 2, marked extra reconciliation checks as recommended, added Section 2.6 and the repository link
- Requirements linked: [[SE-1]], [[SE-7]], [[FR-4]], [[FR-5]]

## [2026-11-09] srs | SRS polished for submission, and PR review record corrected

- Source: The [SRS](../docs/SRS.md), and the public GitHub pages for PRs #1 to #5
- Notes added: none
- Notes updated: [[stage1-review-retrospective]]
- Changes: added the repository link to the cover and Section 5.5 Business Rules, standardized terminology, and recorded the formal review in PR #5 and the retrospective comments on PRs #1 to #4
- Requirements linked: [[SE-1]], [[SE-5]], [[SB-5]]

## [2026-11-09] srs | SRS aligned with the course's SRS template

- Source: `srs_template-ieee.pdf` (Karl E. Wiegers' template) and the [SRS](../docs/SRS.md)
- Notes added: none
- Notes updated: none
- Changes: updated the cover to the template's layout and fields, added Revision History and Appendices A to C, moved the glossary to Appendix A, and retitled Section 1.3
- Requirements linked: [[SE-1]]


## [2026-11-15] srs | SRS simplified after TA feedback

- Source: TA feedback that the [SRS](../docs/SRS.md) was too technical
- Notes added: none
- Notes updated: none
- Changes: rewrote the SRS in plain language, removed the API definitions and design detail, and shortened it to fit 15 pages, keeping every requirement ID, the brief's exact wording and the research links
- Requirements linked: [[SE-1]], [[SE-5]]

## [2026-11-15] srs | Use case and sequence diagrams added to the SRS

- Source: The [SRS](../docs/SRS.md)
- Notes added: none
- Notes updated: none
- Changes: added a use case diagram (Section 2.2) and a transfer sequence diagram (Section 4.2.2) in place of tables that repeated the same information, and tightened spacing to stay within 15 pages
- Requirements linked: [[SE-1]], [[SE-2]], [[FR-2]]

## [2026-11-15] srs | GitHub issues linked in the traceability matrix

- Source: GitHub issues #7 to #12 and PR #6
- Notes added: none
- Notes updated: [[stage1-review-retrospective]]
- Changes: every row of the SRS traceability matrix now names its tracking issue, PR #6 is listed for the SRS rows, and the "no issues" gap was replaced by the remaining issue gaps
- Requirements linked: [[SE-5]], [[SB-1]]

## [2026-11-15] srs | Review fixes to the SRS PDF

- Source: A review of the [SRS](../docs/SRS.md) PDF
- Notes added: none
- Notes updated: none
- Changes: SB-5 now lists PRs #1 to #6, and table columns are sized for code text so names such as `simulate-transfer` no longer break mid-word
- Requirements linked: [[SB-5]]

## [2026-11-30] ingest | Stage 2 AI session note

- Source: Stage 2 Claude Code sessions (2026-11-25 to 2026-11-30) and PRs #14 to #33
- Notes added: [[stage2-ai-session-claude-usage]]
- Notes updated: none
- Requirements linked: [[SE-2]], [[SE-3]], [[SK-2]], [[SK-3]], [[SK-4]], [[TQ-7]], [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]

## [2026-11-30] review | Stage 2 review note

- Source: PRs #14 to #33 and Hemakshi's view of Stage 2
- Notes added: [[stage2-review-retrospective]]
- Notes updated: none
- Requirements linked: [[SB-2]], [[SE-2]], [[SE-3]], [[SK-2]], [[SK-3]], [[SK-4]], [[TQ-7]], [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]

## [2026-11-30] ingest | Aditya's Stage 2 AI session note

- Source: Aditya's Stage 2 Claude Code sessions, commits 795ad8d to 051c5ef and `docs/skill-evaluations.md`
- Notes added: [[stage2-ai-session-aditya]]
- Notes updated: none
- Requirements linked: [[SE-2]], [[SE-3]], [[SE-6]], [[SK-4]], [[TQ-7]], [[FR-3]]

## [2026-11-30] review | Aditya's section in the Stage 2 review

- Source: Aditya's view of Stage 2 and [[stage2-ai-session-aditya]]
- Notes added: none
- Notes updated: [[stage2-review-retrospective]]
- Requirements linked: [[FR-3]], [[TQ-7]]

## [2026-11-30] ingest | Subhadeep's Stage 2 AI session note

- Source: Subhadeep's Stage 2 Claude Code sessions, commits 905586f to c4370af and `docs/skill-evaluations.md`
- Notes added: [[stage2-ai-session-subhadeep]]
- Notes updated: none
- Requirements linked: [[SK-2]], [[SE-3]], [[FR-2]], [[FR-4]], [[TQ-7]]

## [2026-11-30] review | Subhadeep's section in the Stage 2 review

- Source: Subhadeep's view of Stage 2 and [[stage2-ai-session-subhadeep]]
- Notes added: none
- Notes updated: [[stage2-review-retrospective]]
- Requirements linked: [[FR-2]], [[FR-4]]

## [2026-11-30] ingest | Hardh's Stage 2 AI session note

- Source: Hardh's Stage 2 Claude Code sessions, commits a4338ff to 2a40504 and `docs/skill-evaluations.md`
- Notes added: [[stage2-ai-session-hardh]]
- Notes updated: none
- Requirements linked: [[SK-3]], [[SE-3]], [[FR-5]], [[TQ-7]]

## [2026-11-30] review | Hardh's section in the Stage 2 review

- Source: Hardh's view of Stage 2 and [[stage2-ai-session-hardh]]
- Notes added: none
- Notes updated: [[stage2-review-retrospective]]
- Requirements linked: [[FR-5]]

## [2026-11-30] ingest | Hemakshi's Stage 3 AI session note

- Source: Hemakshi's Stage 3 Claude Code session, `docs/testing/`, `tests/system/` and `.github/workflows/ci.yml`
- Notes added: [[stage3-ai-session-hemakshi]]
- Notes updated: none
- Requirements linked: [[TQ-3]], [[TQ-4]], [[TQ-5]], [[TQ-8]], [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]

## [2026-11-30] review | Stage 3 review note with Hemakshi's section

- Source: Hemakshi's view of Stage 3 and [[stage3-ai-session-hemakshi]]
- Notes added: [[stage3-review-retrospective]]
- Notes updated: none
- Requirements linked: [[SB-2]], [[TQ-3]], [[TQ-4]], [[TQ-5]], [[TQ-8]], [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]

## [2026-12-01] ingest | Subhadeep's Stage 3 AI session note

- Source: Subhadeep's Stage 3 Claude Code session, `tests/unit/`, `.claude/skills/simulate-transfer/`, `scripts/simulate_transfer.py`, `scripts/evaluate_simulate_transfer.py` and `docs/skill-evaluations.md`
- Notes added: [[stage3-ai-session-subhadeep]]
- Notes updated: none
- Requirements linked: [[TQ-1]], [[TQ-6]], [[TQ-7]], [[TQ-8]], [[SK-5]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]

## [2026-12-01] review | Subhadeep's section in the Stage 3 review

- Source: Subhadeep's view of Stage 3 and [[stage3-ai-session-subhadeep]]
- Notes added: none
- Notes updated: [[stage3-review-retrospective]]
- Requirements linked: [[TQ-1]], [[TQ-6]], [[TQ-7]], [[SK-5]]

## [2026-12-04] ingest | Aditya's Stage 3 AI session note

- Source: Aditya's Stage 3 Claude Code session, `tests/integration/`, `app/storage/schema.sql`, `docs/testing/defect-log.md` and `docs/testing/ci-results.md`
- Notes added: [[stage3-ai-session-aditya]]
- Notes updated: none
- Requirements linked: [[TQ-2]], [[TQ-4]], [[TQ-5]], [[TQ-8]], [[NFR-1]], [[NFR-6]], [[SK-4]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]

## [2026-12-04] review | Aditya's section in the Stage 3 review

- Source: Aditya's view of Stage 3 and [[stage3-ai-session-aditya]]
- Notes added: none
- Notes updated: [[stage3-review-retrospective]]
- Requirements linked: [[NFR-1]], [[TQ-2]], [[TQ-4]], [[TQ-5]], [[TQ-8]], [[FR-4]]

## [2026-12-04] ingest | Hardh's Stage 3 AI session note

- Source: Hardh's Stage 3 Claude Code session, `tests/security/`, `docs/skill-evaluations.md`, `docs/SRS.md`, `CHANGELOG.md` and `docs/testing/ci-results.md`
- Notes added: [[stage3-ai-session-hardh]]
- Notes updated: none
- Requirements linked: [[TQ-4]], [[TQ-6]], [[TQ-7]], [[NFR-5]], [[NFR-7]], [[NFR-8]], [[SK-1]], [[SK-2]], [[SK-3]], [[SK-4]], [[SK-5]], [[SE-5]]

## [2026-12-04] review | Hardh's section and the summary in the Stage 3 review

- Source: Hardh's view of Stage 3, [[stage3-ai-session-hardh]] and the sections of all four members
- Notes added: none
- Notes updated: [[stage3-review-retrospective]]
- Requirements linked: [[TQ-4]], [[TQ-7]], [[TQ-8]], [[NFR-5]], [[NFR-7]], [[NFR-8]], [[SB-2]]

## [2026-12-04] ingest | Hemakshi's Stage 4 AI session note

- Source: Hemakshi's Stage 4 Claude Code session, `docs/user-guide.md` and Part 5 of `docs/demo-script.md`
- Notes added: [[stage4-ai-session-hemakshi]]
- Notes updated: none
- Requirements linked: [[SE-7]], [[SK-3]], [[SB-2]], [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]

## [2026-12-04] review | Stage 4 review note and Hemakshi's section

- Source: Hemakshi's view of Stage 4 and the whole project, and [[stage4-ai-session-hemakshi]]
- Notes added: [[stage4-review-retrospective]]
- Notes updated: none
- Requirements linked: [[SB-2]], [[SE-7]], [[SK-3]], [[TQ-7]], [[NFR-7]], [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]

## [2026-12-04] ingest | Aditya's Stage 4 AI session note

- Source: Aditya's Stage 4 Claude Code session, `docs/walkthrough-fr-3.md`, Parts 4 and 6 of `docs/demo-script.md`, `docs/SRS.md` and `app/storage/sqlite_store.py`
- Notes added: [[stage4-ai-session-aditya]]
- Notes updated: none
- Requirements linked: [[FR-3]], [[SE-3]], [[SE-5]], [[SK-4]], [[TQ-2]], [[TQ-4]], [[SB-2]]

## [2026-12-04] review | Aditya's section in the Stage 4 review

- Source: Aditya's view of Stage 4 and the whole project, and [[stage4-ai-session-aditya]]
- Notes added: none
- Notes updated: [[stage4-review-retrospective]]
- Requirements linked: [[FR-3]], [[SE-5]], [[SK-4]]

## [2026-12-04] ingest | Subhadeep's Stage 4 AI session note

- Source: Subhadeep's Stage 4 Claude Code session, the Stage 4 section of `docs/skill-evaluations.md`, `docs/SRS.md`, Part 3 of `docs/demo-script.md` and `scripts/simulate_transfer.py`
- Notes added: [[stage4-ai-session-subhadeep]]
- Notes updated: none
- Requirements linked: [[TQ-7]], [[SK-1]], [[SK-2]], [[SK-3]], [[SK-4]], [[SK-5]], [[SE-7]], [[SB-2]]

## [2026-12-04] review | Subhadeep's section in the Stage 4 review

- Source: Subhadeep's view of Stage 4 and the whole project, and [[stage4-ai-session-subhadeep]]
- Notes added: none
- Notes updated: [[stage4-review-retrospective]]
- Requirements linked: [[TQ-1]], [[TQ-7]], [[SK-5]]

## [2026-12-04] ingest | Hardh's Stage 4 AI session note

- Source: Hardh's Stage 4 Claude Code session, `demo/bruno/`, `demo/README.md`, `scripts/issue_token.py`, `tests/test_issue_token.py` and Parts 1 and 2 of `docs/demo-script.md`
- Notes added: [[stage4-ai-session-hardh]]
- Notes updated: none
- Requirements linked: [[FR-1]], [[FR-2]], [[FR-4]], [[FR-5]], [[NFR-5]], [[NFR-7]], [[SE-7]], [[SB-2]]

## [2026-12-04] review | Hardh's section and the whole-project summary in the Stage 4 review

- Source: Hardh's view of Stage 4 and the whole project, [[stage4-ai-session-hardh]] and the sections of all four members
- Notes added: none
- Notes updated: [[stage4-review-retrospective]]
- Requirements linked: [[NFR-5]], [[NFR-7]], [[NFR-8]], [[TQ-7]], [[FR-1]], [[FR-2]], [[FR-3]], [[FR-4]], [[FR-5]]
