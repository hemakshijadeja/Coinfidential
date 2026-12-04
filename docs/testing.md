# Testing

This is our main testing document. It has the testing plan, the test cases, the execution results and the skill evaluation results. The longer details are in these files:

- [testing/test-plan.md](testing/test-plan.md): the full test plan
- [testing/ci-results.md](testing/ci-results.md): every recorded run, with coverage for each module
- [skill-evaluations.md](skill-evaluations.md): every skill evaluation, from Stage 1 to Stage 4
- [defects.md](defects.md): the defect log and its regression tests

## 1. Testing plan

### Test levels

| Level | Folder | What it checks | Requirements | Owner |
| --- | --- | --- | --- | --- |
| Unit | `tests/unit/` | Money maths in integer minor units, ledger balance checks and idempotency fingerprints, tested on the functions directly | TQ-1, TQ-6 | Subhadeep |
| Integration | `tests/integration/` | The ledger rules and SQLite together: rollback when a step fails, WAL mode, the append-only triggers and a fresh database for every test | TQ-2, TQ-5, NFR-1 | Aditya |
| Concurrency | `tests/integration/` | 8 threads at the same moment: no overspending, no lost update, one result per idempotency key, and no false alarms from reconciliation | TQ-4, NFR-2 | Aditya |
| System | `tests/system/` | Every acceptance criterion of FR-1 to FR-5 through the HTTP API, plus one full user journey | TQ-3 | Hemakshi |
| Negative and security | `tests/security/` | Bad tokens, other people's wallets, bad amounts, malformed IDs, SQL injection, self-transfers, bad idempotency keys and extra fields. None may give a 500 or change a balance | TQ-4, Security Testing, NFR-5, NFR-8 | Hardh |
| Feature and storage | `tests/` | The first tests for each feature and the storage layer, written in Stage 2, plus tests for our scripts | FR-1 to FR-5, NFR-3, NFR-4 | Everyone |

Negative tests are not only in `tests/security/`. The system and integration tests also try the wrong thing on purpose, such as reusing a key with a different amount, reversing twice or overspending.

### Isolated test database

Every test gets its own new SQLite file from the `store` fixture in `tests/conftest.py`, and the test client is pointed at it. No test touches the real `coinfidential.db`, and the tests pass in any order (TQ-5, NFR-6). We use a file and not `:memory:`, because an in-memory database ignores WAL mode.

### How to run the tests

```
pytest                                     # everything
pytest tests/system                        # one level
pytest --cov=app --cov-report=term-missing # with coverage, like CI
```

CI (`.github/workflows/ci.yml`) runs on every push and pull request: compile, `ruff check .`, `pytest` with coverage, the secret scan, and the skill and brain validators. A pull request is only merged when CI passes and a teammate has reviewed it.

## 2. Test cases

These are the main test cases, one or two for each requirement. Each one is a real test function. Every row passed in the run in Section 3.

| ID | Level | Requirement | Test (file :: function) | Expected result | Result |
| --- | --- | --- | --- | --- | --- |
| TC-01 | System | FR-1 | `test_system_fr1_wallets.py::test_new_user_sees_both_wallets_with_the_right_balances` | An account with INR 100000 and empty USD shows two wallets with the right balances | Pass |
| TC-02 | System | FR-1 | `test_system_fr1_wallets.py::test_starting_balance_is_matched_by_the_system_wallet` | The starting balance comes from the INR system wallet, so the ledger balances | Pass |
| TC-03 | System | FR-1 | `test_system_fr1_wallets.py::test_rejected_account_leaves_nothing_behind` | A bad request creates no account, wallet or entry | Pass |
| TC-04 | System | FR-2 | `test_system_fr2_transfers.py::test_transfer_is_visible_to_both_sides` | One transfer, two matching entries, both balances updated | Pass |
| TC-05 | System | FR-2 | `test_system_fr2_transfers.py::test_eight_identical_http_requests_make_one_transfer` | 8 identical requests with one key move the money once | Pass |
| TC-06 | System | FR-2 | `test_system_fr2_transfers.py::test_crash_at_a_late_step_then_retry` | After a crash, the retry completes the transfer exactly once | Pass |
| TC-07 | System | FR-2 | `test_system_fr2_transfers.py::test_over_limit_is_rejected_even_when_funds_allow` | An amount above 10^12 is rejected | Pass |
| TC-08 | System | FR-3 | `test_system_fr3_concurrency.py::test_eight_payments_of_30_from_100_only_three_succeed` | 3 payments succeed, 5 are refused, the balance ends at 10 | Pass |
| TC-09 | System | FR-3 | `test_system_fr3_concurrency.py::test_reversal_racing_with_the_receiver_spending_the_money` | Either the reversal or the spend wins, never both | Pass |
| TC-10 | System | FR-4 | `test_system_fr4_reversals.py::test_both_sides_see_the_reversal_and_the_original` | The reversal moves the money back and the original stays | Pass |
| TC-11 | System | FR-4 | `test_system_fr4_reversals.py::test_second_reversal_is_rejected_even_when_the_receiver_has_money_again` | A transfer can only be reversed once | Pass |
| TC-12 | System | FR-4 | `test_system_fr4_reversals.py::test_changed_time_on_a_funding_record_is_detected` | A changed past record is caught by the hash chain | Pass |
| TC-13 | System | FR-5 | `test_system_fr5_reconciliation.py::test_transfer_missing_its_debit_record_is_reported` | A missing entry is reported | Pass |
| TC-14 | System | FR-5 | `test_system_fr5_reconciliation.py::test_no_false_alarms_in_300_checks_during_http_payments` | 300 checks during payments, no false alarm | Pass |
| TC-15 | System | FR-1 to FR-5 | `test_system_journey.py::test_full_journey` | Create, transfer, retry, reverse and reconcile all work together | Pass |
| TC-16 | Unit | TQ-6, NFR-3 | `test_unit_money.py::test_million_additions_of_one_give_exactly_one_million` | Exactly 1,000,000 | Pass |
| TC-17 | Unit | TQ-6 | `test_unit_money.py::test_check_amount_rejects_floats_and_fractions` | 10.5 and other floats are refused | Pass |
| TC-18 | Unit | TQ-1 | `test_unit_ledger_balance.py::test_one_sided_transfer_is_not_balanced` | A one-sided transfer fails the balance check | Pass |
| TC-19 | Unit | TQ-1 | `test_unit_idempotency.py::test_amount_one_paisa_off_gives_a_different_fingerprint` | Changing the amount by 1 changes the fingerprint | Pass |
| TC-20 | Integration | TQ-2, NFR-1 | `test_integration_rollback.py::test_nfr1_transfer_failure_at_each_step_leaves_no_trace` | A failure at any step leaves the database unchanged | Pass |
| TC-21 | Integration | TQ-2, NFR-1 | `test_integration_rollback.py::test_nfr1_reversal_failure_at_commit_leaves_no_trace` | A failure at COMMIT leaves no partial reversal | Pass |
| TC-22 | Integration | FR-4, NFR-4 | `test_integration_triggers.py::test_fr4_plain_connection_cannot_change_ledger` | UPDATE, DELETE and REPLACE are blocked (regression test for D-01) | Pass |
| TC-23 | Integration | NFR-1 | `test_integration_wal.py::test_wal_mode_is_saved_in_the_database_file` | The database file is in WAL mode | Pass |
| TC-24 | Integration | TQ-5, NFR-6 | `test_integration_fresh_db.py::test_tq5_each_test_starts_with_a_fresh_database` | Every test starts with an empty database | Pass |
| TC-25 | Concurrency | FR-3, NFR-2 | `test_integration_concurrency.py::test_fr3_eight_payments_of_100_from_100_exactly_one_succeeds` | Exactly 1 success and a balance of 0, in all 5 runs | Pass |
| TC-26 | Concurrency | FR-2 | `test_integration_concurrency.py::test_fr2_eight_requests_with_same_key_make_one_transfer` | One transfer for 8 threads with the same key | Pass |
| TC-27 | Security | NFR-5 | `test_security_auth.py::test_tq4_bad_token_is_rejected_everywhere` | Every endpoint returns 401 for a missing or bad token | Pass |
| TC-28 | Security | NFR-5 | `test_security_auth.py::test_tq4_expired_token_is_rejected_everywhere` | Every endpoint returns 401 for an expired token | Pass |
| TC-29 | Security | FR-2.4 | `test_security_auth.py::test_tq4_cannot_send_from_someone_elses_wallet` | Sending from another user's wallet is refused | Pass |
| TC-30 | Security | FR-5 | `test_security_auth.py::test_tq4_user_cannot_use_admin_routes` | A user token gets 403 on reconciliation and account creation | Pass |
| TC-31 | Negative | FR-2.5, Security Testing | `test_security_inputs.py::test_tq4_bad_transfer_amount_is_rejected` | Negative, zero, fractional, text, empty and over-limit amounts give 422 | Pass |
| TC-32 | Negative | Security Testing | `test_security_inputs.py::test_tq4_sql_injection_leaves_tables_in_place` | SQL injection text is rejected and every table is still there | Pass |
| TC-33 | Negative | Security Testing | `test_security_inputs.py::test_tq4_transfer_to_same_wallet_is_rejected` | A transfer to the same wallet is refused | Pass |
| TC-34 | Negative | FR-2.1 | `test_security_inputs.py::test_tq4_missing_idempotency_key_is_rejected` | A transfer without a key is refused | Pass |
| TC-35 | Negative | Security Testing | `test_security_inputs.py::test_tq4_extra_field_in_transfer_is_rejected` | Unknown fields in the body are refused | Pass |
| TC-36 | Security | NFR-8 | `test_security_inputs.py::test_nfr8_error_reply_does_not_echo_input` | Error replies never echo the input or show internals | Pass |

The full list of every test is in the test files. `pytest --collect-only -q` prints all 508.

## 3. Execution results

Final local run on 2026-12-04, Windows, Python 3.12.5, pytest 9.1.1, pytest-cov 7.1.0, on the `chore/stage4-final-review` branch.

| Folder | Tests |
| --- | --- |
| `tests/unit/` | 38 |
| `tests/integration/` | 52 |
| `tests/system/` | 66 |
| `tests/security/` | 156 |
| `tests/` (Stage 2 feature and storage tests, and tests for our scripts) | 196 |
| **Total** | **508** |

- **Passed / failed / skipped:** 508 / 0 / 0, in about 100 seconds.
- **Coverage of `app/`:** 97% (587 statements, 19 missed). The missed lines are listed and explained in [testing/ci-results.md](testing/ci-results.md).
- **Other CI steps:** compile, ruff, the secret scan, `validate_skills.py` and `validate_brain.py` all passed.
- **Defects:** 1 found in Stage 3 (D-01), fixed, with a regression test (TC-22). See [defects.md](defects.md).

How the numbers grew: 180 tests at the end of Stage 2, 492 at the end of Stage 3, and 508 now. The 16 new tests are for `scripts/issue_token.py`, the OpenAPI file and `scripts/validate_skills.py`.

## 4. Skill evaluation results (TQ-7)

We ran an evaluation for every skill before each stage submission. These are the final results from 2026-12-04. Every stage's full results are in [skill-evaluations.md](skill-evaluations.md).

| Skill | Where | How we tested it | Result |
| --- | --- | --- | --- |
| `brain-ingest` (SK-1) | `skills/brain/brain-ingest/` | `python scripts/evaluate_brain_ingest.py` checks every note against 12 rules, plus 20 broken notes that must fail | 132 of 132, and 20 of 20 fault cases |
| `brain-refine` (SK-2) | `skills/brain/brain-refine/` | `scripts/evaluate_brain_refine.py` sets up a messy copy of the brain, the skill cleans it, and `check` scores it | 14 of 14 (the control run without the skill: 3 of 14) |
| `brain-query` (SK-3) | `skills/brain/brain-query/` | `scripts/evaluate_brain_query.py` asks 4 questions, one with no answer in the brain | 17 of 17 (the control run with bad answers: 9 of 17) |
| `local-check` (SK-4) | `skills/local-check/` | Ran the 5 steps on Windows with port 8000 free | 5 of 5 steps PASS |
| `simulate-transfer` (SK-5) | `skills/simulate-transfer/` | `python scripts/evaluate_simulate_transfer.py`: 3 normal runs, and 4 runs with a fault added on purpose | 15 of 15 checks |

### simulate-transfer test results (product skill)

The skill runs `scripts/simulate_transfer.py` on a fresh temporary database. A normal run:

| Step | Result |
| --- | --- |
| setup | PASS: Asha 1000, Ravi 0 |
| transfer | PASS: Asha 700, Ravi 300 |
| retry | PASS: the same key gave the same transfer, and a changed request was rejected |
| concurrent | PASS: 4 of 8 succeeded and 4 were refused, Asha 100, Ravi 900 |
| reversal | PASS: Asha 400, Ravi 600 |
| reconcile | PASS: balanced, no problems, total still 1000 |

Each fault run broke one thing, and the right step failed:

| Fault added | Step that failed |
| --- | --- |
| Idempotency key forgotten | `retry` |
| Debit without a balance check | `concurrent` |
| Balance changed in the database | `reconcile` |
| One-sided ledger entry | `reconcile` |

**Limits:** we picked the faults ourselves, and the brain skills were run and checked by the same Claude session. Only `brain-ingest` has been compared with and without the skill.
