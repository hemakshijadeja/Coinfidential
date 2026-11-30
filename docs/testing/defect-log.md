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
| D-01 | | | | | | | Open |
