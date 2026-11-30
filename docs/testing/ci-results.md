# CI Results

We record the CI results for Stage 3 here. Add a row for each important run, such as a pull request merged into `main` or a run before a stage submission. You can find the run link in the Actions tab on GitHub.

CI runs the tests with coverage for `app/`:

```
pytest --cov=app --cov-report=term-missing
```

| Date | PR / branch | Commit | Tests passed / total | Coverage (app/) | Failed steps | Run link | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-11-30 | `test/stage3-system-tests-and-plan` (local run) | `9117be9` + uncommitted changes | 246 / 246 | 96% | none | local | First run with coverage. Includes the 66 new system tests. |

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

- **Total tests:** 246, of which 66 are system tests in `tests/system/`.
- **Passed / failed / skipped:** 246 / 0 / 0.
- **Coverage of `app/`:** 96% (584 statements, 23 missed).
- **Defects found in this stage:** none so far. See [defect-log.md](defect-log.md).
- **Notes:** Run times with coverage changed a lot between runs: one took about 3.5 minutes, but a later one took 63 seconds, compared with about 52 seconds without coverage. Most of the time is the 300-check FR-5 test (about 20 seconds).
