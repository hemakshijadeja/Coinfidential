# Walkthrough: FR-3 from brain note to test

- **Presenter:** Aditya
- **Requirements:** FR-3, SE-3, SE-5, TQ-2, TQ-4
- **Time:** about 6 minutes

This is the requirement walkthrough for the Stage 4 review. It follows FR-3 (concurrent balance mutability and race prevention) through the whole project: research in the brain, the decision in an ADR, the code, the tests, and the traceability row in the SRS.

**VS Code shortcuts used below:**

- `Ctrl+P`, then type a file name to open it.
- `Ctrl+G`, then type a line number to jump to it.
- `` Ctrl+` `` opens the terminal.

Open every file before the demo starts so the tabs are ready. Line numbers are from the `chore/stage4-final-review` branch. If someone changes these files before the demo, check the numbers again.

## Step 0: The problem (30 s)

Open `docs/SRS.md` and go to line **238** (section 4.3).

Say: "FR-3 comes from the brief: many payments on the same wallet at the same moment must not corrupt the balance. The danger is a check-then-spend race. Two requests both read a balance of 100, both pass the 'enough money' check, and both spend it."

Point at the two rules:

- Line **258**, FR-3.1: check the balance and pay as one step that nothing can interrupt.
- Line **260**, FR-3.2: a balance never goes below zero and no payment is lost.

And the three acceptance criteria just below (8 payments of 100 from 100, 8 payments of 10 from 100, no internal errors).

## Step 1: The brain notes (1 min)

### 1a. `brain/resources/race-conditions-and-optimistic-locking.md`

1. Open it with `Ctrl+P`.
2. Go to line **32**, "Measured results".
3. Point at line **38**: with no locking, 8 threads spent the same 100 and the balance ended at **-700**.
4. Point at the `BEGIN IMMEDIATE` row: 1 paid, 7 cleanly rejected.
5. Scroll to line **47**, "Comparison under valid load": `BEGIN IMMEDIATE` had 0 conflicts, optimistic locking had 17 to 24 per trial.

Say: "WAL was on for every row, even the -700 one. So WAL by itself does not stop the race."

### 1b. `brain/resources/sqlite-acid-and-wal-concurrency.md`

1. Go to line **47**, "Transaction types": a plain `BEGIN` is deferred and only starts a read, while `BEGIN IMMEDIATE` takes the single write slot straight away.
2. Go to line **53**, "Busy timeouts": a busy timeout cannot rescue a stale read (`SQLITE_BUSY_SNAPSHOT`), but `BEGIN IMMEDIATE` avoids that case.
3. Go to line **72**, "Relevance to Coinfidential": one connection per request, `isolation_level=None`, and set `busy_timeout`, `foreign_keys=ON` and `synchronous=FULL` on every connection.

Say: "These two notes are where the idea came from. Both are linked to `[[FR-3]]` in their frontmatter."

## Step 2: The ADR (45 s)

Open `docs/adr/0004-begin-immediate-locking.md`.

1. Line **11**, Context: the same -700 result, cited from `[[race-conditions-and-optimistic-locking]]`.
2. Line **21**, Decision: every transfer runs in one `BEGIN IMMEDIATE` transaction that covers the idempotency check, the balance check, the ledger entries and the balance updates. Plus a guarded `UPDATE ... WHERE balance >= amount` as a second safety net.
3. Line **27**, Consequences: writers wait for each other, and a busy timeout gives `SQLITE_BUSY`.
4. Line **41**, "Brain notes cited": this is how the ADR meets SB-3.

Note: the ADR still says the busy error might be `503`, "not decided yet". In the code we went with `503` (step 3d). If anyone asks, say that is what we built and tested.

## Step 3: The code (2 min)

### 3a. Every connection is set up the same way

`app/storage/sqlite_store.py`, lines **17-32**, function `connect()`:

- Line **23**: `isolation_level=None`, so Python never starts a transaction on its own. We say `BEGIN` ourselves.
- Line **25**: `PRAGMA journal_mode=WAL`.
- Line **30**: `PRAGMA synchronous=FULL`.
- Line **31**: `PRAGMA busy_timeout=5000` (`BUSY_TIMEOUT_MS` on line **12**), so a waiting writer queues for up to 5 seconds instead of failing at once.

### 3b. The lock: `BEGIN IMMEDIATE`

Same file, lines **74-89**, `write_transaction()`:

- Line **78**: `BEGIN IMMEDIATE` takes the write lock before any check runs.
- Line **83**: `COMMIT` if everything worked.
- Lines **84-89**: `ROLLBACK` on any error, so nothing is half-written.

### 3c. The transfer uses that lock

`app/ledger/transfers.py`:

- Line **45**: `with store.write_transaction():` The idempotency lookup (line **46**), all the checks, the debit, the credit, both ledger entries and the saved key (line **65**) are inside this one block.
- Lines **91-93**: the guarded debit. If it returns `False`, we raise `InsufficientFunds`, which the client sees as `409 insufficient_funds`.

Back in `app/storage/sqlite_store.py`, lines **153-167**, `debit()`:

- Lines **161-164**: `UPDATE wallets SET balance = balance - :amount WHERE id = :wallet_id AND (balance >= :amount OR <system wallet>)`.
- Line **167**: it returns `True` only if exactly one row changed. So even if the lock were somehow missing, the balance still cannot go below zero.

Say: "So there are two layers. The lock makes payments go one at a time. The guarded UPDATE makes the balance rule part of the write itself."

### 3d. When the database is too busy

- `app/storage/sqlite_store.py`, lines **47-53**, `to_store_error()`: a "locked" or "busy" error from SQLite becomes our own `StoreBusyError`.
- `app/errors.py`, lines **17-18**: the `StoreBusyError` class.
- `app/errors.py`, lines **118-119**: it is turned into `503 busy`, "The database is busy. Please try again." The user never sees a raw SQLite error (acceptance criterion 3).

## Step 4: The tests (1.5 min)

### 4a. Show the tests

Open `tests/test_fr3_concurrency.py`.

- Lines **112-129**, `send_at_once()`: each payment gets its own thread, and a `threading.Barrier` (line **114**) releases them all at the same moment, as the brain note asked for.
- Line **133**, `test_eight_payments_of_100_from_100_only_one_succeeds`: acceptance criterion 1. It runs 5 times (`run` 1 to 5). It expects exactly one `201` and seven `409`, Asha at 0 and Ravi at 100.
- Line **153**, `test_eight_payments_of_10_from_100_all_succeed`: acceptance criterion 2. All 8 succeed and Asha ends at 20.
- Line **171**, `test_incoming_and_outgoing_payments_at_once`: both wallets send and receive at the same time, and no update is lost.
- Line **192**, `test_busy_database_asks_client_to_retry_and_changes_nothing`: another connection holds the lock, the request gets `503 busy`, nothing changes, and a retry with the same key then works.

Other FR-3 tests (mention them, no need to open):

| File | Tests |
| --- | --- |
| `tests/integration/test_integration_concurrency.py` | `test_fr3_eight_payments_of_100_from_100_exactly_one_succeeds` (5 runs), `test_fr3_mixed_incoming_and_outgoing_on_one_wallet` |
| `tests/system/test_system_fr3_concurrency.py` | `test_eight_payments_of_30_from_100_only_three_succeed` (5 runs), `test_retries_racing_with_their_own_first_try`, `test_payments_in_a_circle_at_the_same_moment`, `test_reversal_racing_with_the_receiver_spending_the_money`, `test_many_accounts_opened_at_the_same_moment` |
| `tests/test_storage.py` | `test_second_writer_gets_busy_error` |

### 4b. Run them live

Open the terminal and run:

```
python -m pytest tests/test_fr3_concurrency.py -v
```

The audience should see 8 tests marked `PASSED` (5 runs of the first test plus the other 3) in about 5 seconds.

If there is time, run all FR-3 tests (26 tests, about 15 seconds):

```
python -m pytest tests/test_fr3_concurrency.py tests/system/test_system_fr3_concurrency.py tests/integration/test_integration_concurrency.py -v
```

## Step 5: The traceability row (30 s)

Open `docs/SRS.md` and go to line **483**, the FR-3 row of the traceability matrix:

| Requirement | Issue | PR | Tests | Skill | Brain note |
| --- | --- | --- | --- | --- | --- |
| FR-3 | #7 | #2 research; #31 built; #42, #44 tests | `test_fr3_concurrency.py`, `test_storage.py`, `test_system_fr3_concurrency.py`, `test_integration_concurrency.py` | SK-5 | `[[race-conditions-and-optimistic-locking]]` |

Say: "One row ties it all together: issue #7, research in PR #2, the code in PR #31, the tests in PRs #42 and #44, and the brain note we started from. SK-5 is the `simulate-transfer` skill. Its `concurrent` step sends 8 payments at once, which Subhadeep showed earlier."

## The chain in one line

`[[race-conditions-and-optimistic-locking]]` + `[[sqlite-acid-and-wal-concurrency]]` → ADR-0004 → `connect()`, `write_transaction()` and `debit()` in `sqlite_store.py`, plus `make_transfer()` in `transfers.py` → `test_fr3_concurrency.py` and 3 more test files → FR-3 row in `docs/SRS.md`.
