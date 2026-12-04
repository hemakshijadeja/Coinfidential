# Stage 3: Testing and CI

What Project Submission 3 asked for, and where it is in this folder.

| Requirement | File |
| --- | --- |
| `tests/`: unit, integration, system (FR-1 to FR-5), negative and security tests with an isolated test DB | `tests/unit/`, `tests/integration/`, `tests/system/`, `tests/security/`. The fresh test database for every test is the `store` fixture in `tests/conftest.py`. |
| `docs/testing.md`: testing plan, test cases, execution results and skill evaluation results | `docs/testing.md`. The full plan is in `docs/testing/test-plan.md`, every CI run is in `docs/testing/ci-results.md`, and every skill evaluation is in `docs/skill-evaluations.md`. |
| `skills/simulate-transfer/SKILL.md`, working, with test results | `skills/simulate-transfer/SKILL.md`, run by `scripts/simulate_transfer.py` and evaluated by `scripts/evaluate_simulate_transfer.py`. The results are in `docs/testing.md`, Section 4. |
| `docs/defects.md`: defects and their regression tests | `docs/defects.md` |
| `docs/traceability.md`: updated traceability matrix | `docs/traceability.md` |
| Stage 3 review note in `brain/` | `brain/areas/stage3-review-retrospective.md`, and the Stage 3 ai-session notes in `brain/areas/` |
| CI that runs the tests on every push | `.github/workflows/ci.yml`, `pytest.ini` |
