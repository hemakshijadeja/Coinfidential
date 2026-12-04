# Stage 4 live demo script

- **Requirements:** FR-1 to FR-5, SK-5, SB-3, SE-5
- **Total time:** about 25 minutes

This is the running order for our Stage 4 review. The SDLC brief asks us to show the FRs in a client, run the product skill end to end, run `local-check` live, run `brain-query` live, and walk one requirement from brain note to ADR, code and test. Each part below covers one of those.

| # | Part | Presenter | Time |
| --- | --- | --- | --- |
| 1 | Start the server and issue tokens | Hardh | 3 min |
| 2 | FR-1 to FR-5 in Bruno | Hardh | 6 min |
| 3 | `simulate-transfer` end to end | Subhadeep | 3 min |
| 4 | `local-check` live | Aditya | 3 min |
| 5 | `brain-query` live with 2 questions | Hemakshi | 4 min |
| 6 | FR-3 walkthrough | Aditya | 6 min |

All commands run in a PowerShell terminal in VS Code, from the repo root (`d:\SEM 5\Software Engineering\Coinfidential`), with the `.venv` activated.

## Before the demo (do this 15 minutes early)

1. Pull the latest `main` and activate the virtual environment:

   ```
   git checkout main
   git pull
   .venv\Scripts\Activate.ps1
   ```

2. Run `python -m pytest -q` once. All tests should pass (504 at the time of writing).
3. Move the old database out of the way so the demo starts empty. Do not delete one you still need:

   ```
   mkdir old-db -Force
   Move-Item coinfidential.db* old-db\ -ErrorAction SilentlyContinue
   ```

4. Open Bruno, open the `demo/bruno` folder and pick the `local` environment.
5. In VS Code, open the files for part 6 in tabs (see `docs/walkthrough-fr-3.md`).
6. Make the terminal font bigger (`Ctrl+=`) so the back row can read it.
7. Close Slack, WhatsApp and anything else that might pop up on the projector.

## Part 1: Start the server and issue tokens (Hardh, 3 min)

1. In terminal 1, start the server:

   ```
   uvicorn app.main:app
   ```

   **Audience sees:** `Uvicorn running on http://127.0.0.1:8000`.

2. Open terminal 2 (the `+` button in the terminal panel) and make an admin token:

   ```
   python scripts/issue_token.py --role admin
   ```

   **Audience sees:** one long token printed once.

3. In Bruno, click the environment settings, paste the token into `admin_token` and save.

Say: "Only the hash of the token is stored in the database. The token is shown once and is a Bruno secret, so it is never saved in the `.bru` files." (ADR-0005)

## Part 2: FR-1 to FR-5 in Bruno (Hardh, 6 min)

Click each request and press `Ctrl+Enter` to send it. Each request has an assertion, so a green tick shows the status code was what we expected.

1. **`01 Health`**: `200`, `{"status": "ok"}`.
2. **FR-1, `02 Create Asha account`**: `201`. Asha gets an INR wallet with 100000 paise (1000 rupees). Point at `account_id`, which should be **3** (1 and 2 are the system accounts).
3. **FR-1, `03 Create Ravi account`**: `201`, Ravi is account **4** with 0.
4. Back in terminal 2, make the two user tokens and paste them into `asha_token` and `ravi_token` in Bruno:

   ```
   python scripts/issue_token.py --role user --account-id 3
   python scripts/issue_token.py --role user --account-id 4
   ```

5. **FR-2, `04 Transfer 2500 from Asha to Ravi`**: `201`. Point at the `Idempotency-Key` header, `demo-transfer-001`.
6. **FR-2, `05 Same transfer again with the same key`**: `201` with the **same** `transfer_id`. Say: "The retry gives back the first answer, and no money moves a second time."
7. **FR-2, `06 Same key with a different amount`**: `422 idempotency_key_reused`.
8. **`07 Negative amount`**: `422 validation_error`.
9. **FR-1, `08 View Asha wallet`**: `200`, balance **97500**. That is 100000 minus 2500 once, not twice.
10. **FR-4, `09 Reverse the transfer`**: `201`. Say: "We never edit or delete the old record. A reversal is a new transaction that moves the money back."
11. **FR-4, `10 Reverse it again`**: `409 already_reversed`.
12. **FR-5, `11 Reconciliation as admin`**: `200`, `balanced: true`.
13. **FR-5, `12 Reconciliation with a user token`**: `403 forbidden`. Only an admin can run the ledger check.

Say about FR-3: "FR-3 is about payments at the exact same moment, which is hard to show by clicking. Subhadeep shows it next with 8 payments sent at once, and Aditya walks through the code at the end."

After part 2, stop the server in terminal 1 with `Ctrl+C`. Part 4 starts its own server on port 8000, so it must be free.

## Part 3: `simulate-transfer` end to end (Subhadeep, 3 min)

1. Open Claude Code in VS Code and type:

   ```
   /simulate-transfer
   ```

   Backup if Claude Code is slow: run the script directly in the terminal:

   ```
   python scripts/simulate_transfer.py
   ```

2. **Audience sees** (about 5 seconds to run):

   ```
   setup       PASS  Asha 1000, Ravi 0
   transfer    PASS  transfer 2: Asha 700, Ravi 300
   retry       PASS  same key gave the same transfer, a changed request was rejected
   concurrent  PASS  4 of 8 succeeded, 4 refused, Asha 100, Ravi 900
   reversal    PASS  reversal 7: Asha 400, Ravi 600
   reconcile   PASS  balanced, no problems, total still 1000

   All steps passed.
   ```

3. Explain the `concurrent` line: 8 payments of 150 from 700 at the same moment. Only 4 fit (4 × 150 = 600), so 4 succeed, 4 get `409 insufficient_funds`, and Asha ends at 100, never below zero.
4. Point out that it uses a fresh temporary database and never touches `coinfidential.db`.

## Part 4: `local-check` live (Aditya, 3 min)

1. Make sure the server from part 1 is stopped.
2. In Claude Code type:

   ```
   /local-check
   ```

3. While it runs, explain the five steps: compile, run all tests, start the server with uvicorn, call `GET /health`, stop the server.
4. The test step takes about 1 minute (504 tests). Use that time to say: "This is the check every one of us runs before opening a pull request. CI runs the same tests on GitHub."
5. **Audience sees:**

   ```
   compile  PASS
   pytest   PASS
   server   PASS
   health   PASS
   stop     PASS
   ```

## Part 5: `brain-query` live (Hemakshi, 4 min)

1. Briefly show `brain/index.md` so people see the notes the skill reads from.
2. In Claude Code, ask question 1:

   ```
   /brain-query Why did we choose BEGIN IMMEDIATE instead of optimistic locking for transfers?
   ```

   **Audience sees:** a short answer saying that WAL alone still gave -700, that `BEGIN IMMEDIATE` paid once with 0 conflicts while optimistic locking had 17 to 24 conflicts per trial, and that SQLite only has one writer anyway. It ends with a **Notes used** list with `[[race-conditions-and-optimistic-locking]]` and `[[sqlite-acid-and-wal-concurrency]]`.

3. Ask question 2:

   ```
   /brain-query What should happen when a client retries a transfer with the same idempotency key?
   ```

   **Audience sees:** the same result comes back and no money moves again, a different request with the same key is rejected, and the key check must be inside the same transaction. **Notes used** should include `[[idempotent-api-design-patterns]]`.

4. Say: "It only answers from our notes and always lists which ones it used. If the brain has nothing on a topic, it says so instead of making something up."

The exact wording of the answers changes each time, so do not read them out word for word. Point at the **Notes used** list.

## Part 6: FR-3 walkthrough (Aditya, 6 min)

Follow `docs/walkthrough-fr-3.md` step by step:

1. The problem in `docs/SRS.md` (FR-3.1, FR-3.2).
2. The brain notes: `[[race-conditions-and-optimistic-locking]]` and `[[sqlite-acid-and-wal-concurrency]]`.
3. The decision: `docs/adr/0004-begin-immediate-locking.md`.
4. The code: `connect()`, `write_transaction()` and `debit()` in `app/storage/sqlite_store.py`, and `make_transfer()` in `app/ledger/transfers.py`.
5. The tests, run live: `python -m pytest tests/test_fr3_concurrency.py -v` (8 passed in about 3 to 5 seconds).
6. The FR-3 row of the traceability matrix in `docs/SRS.md`.

## If something goes wrong

| Problem | What to do |
| --- | --- |
| `uvicorn` is not recognised | The venv is not active. Run `.venv\Scripts\Activate.ps1`, or use `python -m uvicorn app.main:app`. |
| Port 8000 is already in use | Something is still running. Find it with `netstat -ano \| findstr :8000` and stop it with `Stop-Process -Id <PID>`. Or run on `--port 8001` and change `base_url` in the Bruno `local` environment. |
| Bruno shows `401 invalid_token` | The token was pasted wrong or has run out (admin tokens last 1 hour). Make a new one with `issue_token.py` and paste it again. |
| Asha or Ravi is not account 3 or 4 | The database was not empty. Use the `account_id` from the `02` and `03` responses in the `--account-id` commands. Next time, move the old database first. |
| `issue_token.py` says the account does not exist | It is using a different database from the server. Run both from the repo root, or set `COINFIDENTIAL_DB` to the same path in both terminals. |
| A Bruno request fails its assertion | Check the requests were run in order. If the state is messed up, stop the server, move `coinfidential.db*` away, and start part 1 again. It takes about 2 minutes. |
| Bruno will not open at all | Use Swagger UI at `http://127.0.0.1:8000/docs`. Click **Authorize**, paste the token, and send the same requests from there. |
| `/local-check` says `server FAIL` or `health FAIL` | The demo server is probably still running on port 8000. Stop it with `Ctrl+C` in terminal 1 and run the skill again. |
| Claude Code is slow or offline | For `simulate-transfer`, run `python scripts/simulate_transfer.py`. For `local-check`, run the commands from `.claude/skills/local-check/SKILL.md` by hand. For `brain-query`, open the two notes and show the answer in them directly. |
| A test fails live | Do not panic. Read out the failing test name and the assert line, then say we will look at it after the review. Run it once more, because a slow laptop can time out. |
| The projector or laptop dies | Another member continues from their own laptop with the same steps. Everyone should have the repo pulled and the venv set up before the review. |

After the demo, the old database is in `old-db\`. Move it back if you need it.
