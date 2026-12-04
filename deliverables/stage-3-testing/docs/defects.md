# Defect Log

We record every significant defect here (TQ-8). Each fixed defect needs a regression test that fails without the fix and passes with it.

How to add a defect:

- **ID:** the next number, written as `D-01`, `D-02` and so on.
- **Date:** when the defect was found, as `YYYY-MM-DD`.
- **FR:** the feature it affects, such as `FR-2`. Write `-` if it affects no feature.
- **Regression test:** the test file and test name, for example `tests/system/test_system_fr2_transfers.py::test_retry_with_same_key_returns_same_result`.
- **Status:** `Open`, `Fixed` or `Won't fix`.

| ID | Date | Found by | FR | Description | Fix | Regression test | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D-01 | 2026-12-03 | Aditya | FR-4 | The append-only triggers did not stop `INSERT OR REPLACE` / `REPLACE` on a connection with `recursive_triggers` OFF, which is the default for the sqlite3 CLI, DB browsers and scripts. The REPLACE deleted the old ledger entry or transaction without firing the no-delete trigger and wrote a new one, so past records could be rewritten. Our own `connect()` turns the pragma on, so the earlier tests missed it. | Added `ledger_no_replace` and `transactions_no_replace` BEFORE INSERT triggers in `app/storage/schema.sql` that refuse an insert clashing with an existing row (id, hash or reverses). Reconciliation now also reports them if they are dropped. | `tests/integration/test_integration_triggers.py::test_fr4_plain_connection_cannot_change_ledger` | Fixed |
