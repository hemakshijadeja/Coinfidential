# Test Plan (Stage 3)

This is our plan for testing Coinfidential in Stage 3. It covers the test levels we use, which TQ requirement each one covers, where the tests live, how CI runs them and who owns each level. The TQ requirements come from section 6.2 of the SRS, and the owners come from section 6.4.2.

## Test levels

| Level | What it checks | Covers | Owner |
| --- | --- | --- | --- |
| Unit | Small pieces on their own: accounting calculations, ledger balance checks, idempotency key hashing and integer minor-unit maths. | TQ-1, TQ-6 | Subhadeep |
| Integration | The API and the SQLite storage layer together: database transactions and rollback when we force a transfer to fail halfway. | TQ-2 | Aditya |
| System | End-to-end tests through the API for each feature, FR-1 to FR-5, checking the acceptance criteria in the SRS. | TQ-3 | Hemakshi |
| Security | Negative tests: missing, invalid or expired tokens, using someone else's wallet, bad amounts (negative, zero, fractional, text, over the limit), malformed IDs, sending to the same wallet, bad idempotency keys and extra fields. Nothing should cause a 500 or change a balance. | TQ-4, Security Testing | Hardh |
| Concurrency | Many requests at the same moment (8 threads): no overspending, no lost updates, one result per idempotency key, and a busy database returns a retry error without changing anything. | TQ-4 | Aditya |

Some requirements apply to every level:

- **TQ-5:** each test gets a fresh SQLite file database from the `store` fixture in `tests/conftest.py`. We use a file instead of `:memory:` because `:memory:` ignores WAL mode.
- **TQ-6:** money is always an integer in minor units. Unit tests check the maths, and security tests check that fractional amounts are rejected.
- **TQ-7:** skill evaluations, such as the simulate-transfer skill, are recorded before each stage submission.
- **TQ-8:** every significant defect goes in [docs/defects.md](../defects.md) with a regression test that would have caught it.

## Folder layout

```
tests/
  conftest.py       shared fixtures (fresh store, test client)
  unit/             Subhadeep
  integration/      Aditya (integration and concurrency tests)
  system/           Hemakshi
  security/         Hardh
```

Right now the tests are flat files grouped by feature (`test_fr1_wallets.py` to `test_fr5_reconciliation.py`, plus `test_storage.py`). During Stage 3 each owner moves the tests for their level into the matching folder. Concurrency tests, such as `test_fr3_concurrency.py`, go in `tests/integration/` because they also need the real database.

Rules for test files:

- Name each file `test_<level>_<topic>.py`, for example `test_system_fr2_transfers.py`. File names must be unique across all folders, because pytest cannot import two test files with the same name.
- Mention the FR or TQ ID in the test name or docstring so it can be traced back to the SRS.
- Shared fixtures go in `tests/conftest.py`. Fixtures for one level go in that folder's own `conftest.py`.

## How CI runs the tests

CI is in `.github/workflows/ci.yml` and runs on every push and pull request. It sets up Python 3.12, installs `requirements.txt` and then runs:

1. `python -m compileall -q app scripts tests`
2. `ruff check .`
3. `pytest`
4. `python scripts/scan_secrets.py`
5. `python scripts/validate_skills.py`
6. `python scripts/validate_brain.py`

`pytest.ini` sets `testpaths = tests`, so `pytest` finds the tests in every subfolder and we don't need to change CI. To run a single level on your machine, use for example `pytest tests/system`.

A pull request can only be merged when CI passes and at least one team member has reviewed it, as AGENTS.md says. We record CI results for Stage 3 in [ci-results.md](ci-results.md).

## Ownership

| Member | Owns |
| --- | --- |
| Hemakshi Jadeja | System tests (`tests/system/`), this test plan, CI results |
| Subhadeep Das | Unit tests (`tests/unit/`), simulate-transfer skill |
| Aditya Bhat | Integration and concurrency tests (`tests/integration/`) |
| Hardh Kava | Security tests (`tests/security/`), skill evaluations |

Whoever finds a defect adds it to the defect log. The owner of the level where the regression test belongs writes that test.
