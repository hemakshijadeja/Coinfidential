# Coinfidential

A Financial Ledger & Digital Wallet RESTful API built with FastAPI and SQLite, using strict double-entry bookkeeping.

**Status:** Stage 4 (final). All five features are built and tested.

## Features

| Requirement | Feature |
| --- | --- |
| FR-1 | Create an account with one wallet per currency (INR, USD) and a starting balance |
| FR-2 | Send money between wallets, with an `Idempotency-Key` so retries never pay twice |
| FR-3 | Simultaneous payments from one wallet run one at a time, so balances never go negative |
| FR-4 | Reverse a transfer in full, once. The ledger is append-only |
| FR-5 | Admin reconciliation: checks debits equal credits, balances match and the hash chain is intact |

Money is stored as whole numbers in minor units (paise or cents), every money movement runs in one ACID transaction, and SQLite runs in WAL mode.

## Setup

Requires Python 3.12.

```
python -m venv .venv
```

Activate the environment:

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- macOS or Linux: `source .venv/bin/activate`

Install the dependencies:

```
pip install -r requirements.txt
```

## Run the server

```
uvicorn app.main:app --reload
```

- `http://127.0.0.1:8000/` opens the **web UI** (`frontend/`). See [Use the web UI](#use-the-web-ui).
- `http://127.0.0.1:8000/health` returns `{"status": "ok"}`.
- `http://127.0.0.1:8000/docs` lets you try every endpoint in the browser.

The database is `coinfidential.db` in the current folder. Set `COINFIDENTIAL_DB` to use another file.

## Get tokens

Every request needs `Authorization: Bearer <token>`. There is no sign-up, so the operator makes tokens from the repo root:

```
python scripts/issue_token.py --role admin
python scripts/issue_token.py --role user --account-id 3
```

Admin tokens last 1 hour and user tokens last 24 hours. The token is printed once. Never commit it. See [docs/user-guide.md](docs/user-guide.md) for how to use the API.

## Use the web UI

Start the server and open `http://127.0.0.1:8000/`. It is a simple page in plain HTML, CSS and JavaScript (`frontend/`), served by the app at `/ui/`, that calls the same API:

1. Paste an admin token, then create accounts (FR-1).
2. Make a user token for one of the new accounts and paste it.
3. Send money (FR-2, FR-3). **Retry with same key** shows that a retry never moves money twice.
4. View a transfer and reverse it (FR-4).
5. Run reconciliation as admin (FR-5).

Every request and its JSON reply appear in the request log at the bottom. Tokens stay in the page's input boxes only. They are never saved or shown in the log.

## Run the demo

The Bruno collection in `demo/bruno/` goes through the whole flow: create accounts, transfer, retry with the same key, reverse and reconcile. Open the `demo/bruno` folder in Bruno, pick the `local` environment and follow [demo/README.md](demo/README.md).

## Run the checks

CI runs the same checks on every push and pull request:

```
python -m compileall -q app scripts tests
ruff check .
pytest
python scripts/scan_secrets.py
python scripts/validate_skills.py
python scripts/validate_brain.py
```

If you change a route or a schema, run `python scripts/export_openapi.py` to update `docs/openapi.json`. A test fails if you forget.

## Skills

Agent Skills live in `skills/`. Claude Code reads copies of them from `.claude/skills/`, so after you change a skill, run `python scripts/sync_skills.py`.

| Skill | File | What it does |
| --- | --- | --- |
| `brain-ingest` | [skills/brain/brain-ingest/SKILL.md](skills/brain/brain-ingest/SKILL.md) | Files research notes into the PARA brain with requirement links |
| `brain-query` | [skills/brain/brain-query/SKILL.md](skills/brain/brain-query/SKILL.md) | Answers questions and drafts ADRs using only the brain notes |
| `brain-refine` | [skills/brain/brain-refine/SKILL.md](skills/brain/brain-refine/SKILL.md) | Sorts the inbox, merges duplicates and fixes broken links |
| `local-check` | [skills/local-check/SKILL.md](skills/local-check/SKILL.md) | Compiles, runs pytest, starts the server and calls `/health` |
| `simulate-transfer` | [skills/simulate-transfer/SKILL.md](skills/simulate-transfer/SKILL.md) | Runs the whole money flow on a fresh database and checks the ledger stays consistent |

The evaluation results are in [docs/testing.md](docs/testing.md) (summary) and [docs/skill-evaluations.md](docs/skill-evaluations.md) (every stage).

## Docs

| File | Contents |
| --- | --- |
| [docs/SRS.md](docs/SRS.md) | Software Requirements Specification |
| [docs/design.md](docs/design.md) | Design summary, the list of all UML and ER diagrams, and the class diagram |
| [docs/architecture.md](docs/architecture.md) | Layers and component diagram |
| [docs/database-design.md](docs/database-design.md) | Tables, triggers and ER diagram |
| [docs/api.md](docs/api.md) | API design for FR-1 to FR-5 |
| [docs/openapi.json](docs/openapi.json) | OpenAPI schema generated from the app |
| [docs/user-guide.md](docs/user-guide.md) | How to use the API, with examples and common errors |
| [docs/adr/](docs/adr/) | Architecture Decision Records |
| [docs/testing.md](docs/testing.md) | Testing plan, test cases, execution results and skill evaluation results |
| [docs/testing/](docs/testing/) | The full test plan and every CI run |
| [docs/defects.md](docs/defects.md) | Defect log with regression tests |
| [docs/traceability.md](docs/traceability.md) | Traceability matrix: requirement, issue, PR, test, skill, brain note |
| [docs/skill-evaluations.md](docs/skill-evaluations.md) | Skill evaluation results for every stage |
| [CHANGELOG.md](CHANGELOG.md) | Changes in each stage |

## Repository layout

| Path | Contents |
| --- | --- |
| `app/api/` | Routes, token checks and request models |
| `app/ledger/` | Business rules: wallets, transfers, reversals, reconciliation |
| `app/storage/` | `WalletStore` interface, `SqliteStore` and `schema.sql` (the only place with SQL) |
| `tests/` | Unit, integration, system and security tests |
| `scripts/` | Token tool, OpenAPI export, skill scripts and CI checks |
| `frontend/` | Web UI (HTML, CSS, JavaScript) served at `/ui/` |
| `demo/` | Bruno collection for the live demo |
| `docs/` | SRS, design, user guide, ADRs and testing docs |
| `brain/` | Second Brain project notes, organized with PARA |
| `skills/` | Agent Skills (brain skills in `skills/brain/`) |
| `.claude/skills/` | Copies of the skills for Claude Code, made by `scripts/sync_skills.py` |
| `AGENTS.md` | Project rules for contributors and AI agents |
