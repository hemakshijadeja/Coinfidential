# CI Results

We record the CI results for Stages 3 and 4 here. Add a row for each important run, such as a pull request merged into `main` or a run before a stage submission. You can find the run link in the Actions tab on GitHub.

CI runs the tests with coverage for `app/`:

```
pytest --cov=app --cov-report=term-missing
```

| Date | PR / branch | Commit | Tests passed / total | Coverage (app/) | Failed steps | Run link | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-11-30 | `test/stage3-system-tests-and-plan` (local run) | `9117be9` + uncommitted changes | 246 / 246 | 96% | none | local | First run with coverage. Includes the 66 new system tests. |
| 2026-12-04 | `test/stage3-security-and-evaluations` (local run) | `2e8b704` + uncommitted changes | 492 / 492 | 97% | none | local | Final Stage 3 run. Includes the unit, integration and new security tests. Compile, ruff, secret scan and both validators also passed. |
| 2026-12-04 | `chore/stage4-final-review` (local run) | `24a0f3f` + uncommitted changes | 504 / 504 | 97% | none | local | Final Stage 4 run before the submission. Includes the 12 new tests for the token script and the OpenAPI file. Compile, ruff, secret scan and both validators also passed. |

## Coverage per module (2026-11-30, local run)

Run on Windows with Python 3.12.5, pytest 9.1.1 and pytest-cov 7.1.0.

| Module | Statements | Missed | Coverage | Lines not covered |
| --- | --- | --- | --- | --- |
| `app/api/auth.py` | 36 | 0 | 100% | |
| `app/api/deps.py` | 8 | 4 | 50% | 11-15 |
| `app/api/reconcile.py` | 11 | 0 | 100% | |
| `app/api/schemas.py` | 54 | 0 | 100% | |
| `app/api/transfers.py` | 36 | 0 | 100% | |
| `app/api/wallets.py` | 24 | 0 | 100% | |
| `app/errors.py` | 75 | 2 | 97% | 112, 115 |
| `app/ledger/reconcile.py` | 48 | 2 | 96% | 59-60 |
| `app/ledger/reversals.py` | 58 | 1 | 98% | 134 |
| `app/ledger/tamper.py` | 11 | 0 | 100% | |
| `app/ledger/transfers.py` | 46 | 1 | 98% | 81 |
| `app/ledger/wallets.py` | 24 | 1 | 96% | 41 |
| `app/main.py` | 11 | 0 | 100% | |
| `app/storage/__init__.py` | 3 | 0 | 100% | |
| `app/storage/base.py` | 3 | 0 | 100% | |
| `app/storage/sqlite_store.py` | 136 | 12 | 91% | 52, 59-60, 100-101, 106-111, 141 |
| **Total** | **584** | **23** | **96%** | |

The empty `__init__.py` files (0 statements) are left out of the table.

What the missed lines are:

- `deps.py` 11-15: the real `get_store()`. Tests always replace it with a test database (TQ-5), so it never runs in tests.
- `errors.py` 112, 115: the handlers for other HTTP errors and for unexpected errors.
- `reconcile.py` 59-60: an entry that points at a wallet that doesn't exist. The foreign key stops this from happening.
- `reversals.py` 134, `transfers.py` 81, `wallets.py` 41: "does not exist" branches that the API's checks reach first.
- `sqlite_store.py`: error paths in opening the database and in the read snapshot, and a system wallet that is missing.

## Summary for each stage

### Stage 3

Final numbers from the local run on 2026-12-04 (Windows, Python 3.12.5, pytest 9.1.1, pytest-cov 7.1.0).

- **Total tests:** 492.

  | Folder | Tests |
  | --- | --- |
  | `tests/unit/` | 38 |
  | `tests/integration/` | 52 |
  | `tests/system/` | 66 |
  | `tests/security/` | 156 |
  | `tests/` (feature, storage and SRS tests from Stage 2) | 180 |

- **Passed / failed / skipped:** 492 / 0 / 0.
- **Coverage of `app/`:** 97% (584 statements, 19 missed).
- **Defects found in this stage:** 1, D-01, fixed with a regression test. See [docs/defects.md](../defects.md).
- **Notes:** Run times with coverage still change a lot between runs: the final full run took about 3 minutes, but an earlier one the same day took 80 seconds. Most of the time is the 300-check FR-5 test and the concurrency tests.

### Coverage changes since 2026-11-30

The table above is from the first run. In the final run:

| Module | 2026-11-30 | 2026-12-04 | Why it changed |
| --- | --- | --- | --- |
| `app/errors.py` | 97% | 100% | The security tests now reach the 404 handler for unknown paths (some malformed IDs give a path that matches no route), and the handler for other HTTP errors (bodies that cannot be read, such as bad UTF-8, a 5000-digit number or JSON nested too deep). |
| `app/ledger/transfers.py` | 98% | 100% | The security tests send money from a wallet that does not exist. |
| `app/ledger/reconcile.py` | 96% | 96% | Lines moved to 61-62 after the D-01 fix. Still the entry that points at a missing wallet. |
| `app/storage/sqlite_store.py` | 91% | 92% | The missing system wallet check is still not covered (line 142). |

`app/api/deps.py` lines 11-15 are still not covered, for the same reason as before (TQ-5).

### Stage 4

Final numbers from the local run on 2026-12-04, branch `chore/stage4-final-review` (Windows, Python 3.12.5, pytest 9.1.1, pytest-cov 7.1.0).

- **Total tests:** 504.

  | Folder | Tests |
  | --- | --- |
  | `tests/unit/` | 38 |
  | `tests/integration/` | 52 |
  | `tests/system/` | 66 |
  | `tests/security/` | 156 |
  | `tests/` (feature, storage, SRS, token script and OpenAPI tests) | 192 |

- **Passed / failed / skipped:** 504 / 0 / 0.
- **New tests:** 12, in `test_issue_token.py` and `test_openapi.py`.
- **Coverage of `app/`:** 97% (587 statements, 19 missed). The 3 new statements are `get_account` in `app/storage/sqlite_store.py`, and the tests cover them. The missed lines are the same as in Stage 3, but in `sqlite_store.py` they moved down by 4 lines (now 60-61, 101-102, 107-112 and 146).
- **New defects found in this stage:** none.
- **Notes:** The full run with coverage took about 2 minutes 15 seconds. The only warning is a `StarletteDeprecationWarning` about `httpx` from FastAPI's test client.

## Aditya - integration and local-check

Local run on 2026-12-04, branch `test/stage3-integration-and-concurrency` at `eb24c1f` plus uncommitted changes. Windows, Python 3.12.5, pytest 9.1.1.

### local-check skill

| Step | Result |
| --- | --- |
| compile (`python -m compileall -q app scripts tests`) | PASS |
| pytest (`python -m pytest`) | PASS (336 passed, 0 failed, 41 s) |
| server (`uvicorn app.main:app --port 8000` starts) | PASS |
| health (`GET /health` returns `status: ok`) | PASS |
| stop (server process is gone) | PASS |

### Integration tests (`tests/integration/`)

52 tests, all passing, in about 7 seconds.

| File | Tests | What it covers |
| --- | --- | --- |
| `test_integration_rollback.py` | 28 | NFR-1: a forced failure at each step of a transfer, a reversal and a wallet creation, including COMMIT, leaves the database unchanged. |
| `test_integration_triggers.py` | 11 | FR-4: UPDATE, DELETE and REPLACE are blocked on a plain sqlite3 connection. Regression test for [D-01](../defects.md). |
| `test_integration_concurrency.py` | 8 | FR-2, FR-3, FR-5: 8 payments of 100 from 100 (5 runs), mixed payments on one wallet, 8 requests with one idempotency key, and 200 reconciliation checks during payments. |
| `test_integration_fresh_db.py` | 3 | TQ-5: each test gets its own fresh file database. |
| `test_integration_wal.py` | 2 | WAL mode is saved in the file, and an open reader does not block a writer. |

The concurrency tests passed 10 runs in a row, and the full suite passed 3 runs in a row.
