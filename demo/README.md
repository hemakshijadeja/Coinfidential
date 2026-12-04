# Live demo

The Bruno collection in `bruno/` walks through the API for the live demo. Open the `bruno` folder in Bruno and pick the `local` environment.

## Steps

1. Start from an empty database, so the requests get the IDs and results they expect. Stop the server and move or rename `coinfidential.db` (and its `-wal` and `-shm` files) if it exists. Do not delete a database you still need.
2. Start the server from the repo root:

   ```
   uvicorn app.main:app
   ```

3. Make an admin token and paste it into `admin_token` in the `local` environment:

   ```
   python scripts/issue_token.py --role admin
   ```

4. Run `01 Health`, `02 Create Asha account` and `03 Create Ravi account`. Note the `account_id` in each response. On an empty database Asha is account 3 and Ravi is account 4, because accounts 1 and 2 are the system accounts.
5. Make the user tokens and paste them into `asha_token` and `ravi_token`:

   ```
   python scripts/issue_token.py --role user --account-id 3
   python scripts/issue_token.py --role user --account-id 4
   ```

6. Run the requests from `04` to `12` in order. Each one has an assertion with the status code we expect.

| Request | Expected |
| --- | --- |
| 04 Transfer 2500 from Asha to Ravi | `201` |
| 05 Same transfer again with the same key | `201`, same `transfer_id`, no money moves |
| 06 Same key with a different amount | `422` `idempotency_key_reused` |
| 07 Negative amount | `422` `validation_error` |
| 08 View Asha wallet | `200`, balance `97500` |
| 09 Reverse the transfer | `201` |
| 10 Reverse it again | `409` `already_reversed` |
| 11 Reconciliation as admin | `200`, `balanced: true` |
| 12 Reconciliation with a user token | `403` `forbidden` |

## Tokens

The token variables are Bruno secrets, so Bruno keeps their values on your own machine and never writes them into the `.bru` files. Never commit a real token. Admin tokens last 1 hour, so make a new one just before the demo.

The server and `issue_token.py` both use `COINFIDENTIAL_DB` if it is set, or `coinfidential.db` in the folder you run them from. Run both from the repo root, or set `COINFIDENTIAL_DB` to the same path for both.
