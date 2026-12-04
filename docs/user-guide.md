# Coinfidential User Guide

- **Author:** Hemakshi
- **Stage:** 4
- **Requirements:** FR-1, FR-2, FR-3, FR-4, FR-5, SE-7

This guide shows how to use the Coinfidential API. The full list of fields is in [api.md](api.md) and the machine-readable schema is [openapi.json](openapi.json). While the server is running you can also open `http://127.0.0.1:8000/docs` to try the endpoints in the browser.

The examples use `curl` with the server at `http://127.0.0.1:8000`. In Windows PowerShell type `curl.exe` instead of `curl`.

## 1. Things to know first

- **Money is a whole number in minor units.** `2500` means ₹25.00 or $25.00. Amounts go from 1 to 10^12. `10.5`, `"100"`, `true` and negative numbers are rejected.
- **Only `INR` and `USD`** are supported. You can only send money between wallets with the same currency.
- **Every request needs a token:** `Authorization: Bearer <token>`.
- **Money-moving requests need an `Idempotency-Key` header.** This is any unique string you choose, such as a UUID. See section 5.

## 2. Getting a token

There is no sign-up. The operator (whoever runs the server) makes tokens with `scripts/issue_token.py`, run from the repo root:

```
python scripts/issue_token.py --role admin
python scripts/issue_token.py --role user --account-id 3
```

The script prints the token once. Only its hash is saved, so if you lose it, ask for a new one.

| Role | Lasts | Can do |
| --- | --- | --- |
| `admin` | 1 hour | Create accounts, view any wallet or transfer, reverse any transfer, run reconciliation |
| `user` | 24 hours | View their own wallets, send money from them, reverse transfers they sent |

The script and the server must use the same database. Both use `COINFIDENTIAL_DB` if it is set, otherwise `coinfidential.db` in the current folder. Never commit or share a token.

## 3. Create an account (admin)

```
curl -X POST http://127.0.0.1:8000/accounts \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Asha", "wallets": [{"currency": "INR", "starting_balance": 100000}]}'
```

Response `201`:

```json
{ "account_id": 3, "wallets": [{ "wallet_id": 3, "currency": "INR", "balance": 100000 }] }
```

An account can have one wallet per currency. Give the `account_id` to the operator to get a user token for it. To check a balance later:

```
curl http://127.0.0.1:8000/wallets/3 -H "Authorization: Bearer $ASHA_TOKEN"
```

## 4. Send money

```
curl -X POST http://127.0.0.1:8000/transfers \
  -H "Authorization: Bearer $ASHA_TOKEN" \
  -H "Idempotency-Key: asha-payment-001" \
  -H "Content-Type: application/json" \
  -d '{"from_wallet_id": 3, "to_wallet_id": 4, "amount": 2500}'
```

Response `201`:

```json
{ "transfer_id": 2, "from_wallet_id": 3, "to_wallet_id": 4, "amount": 2500, "currency": "INR", "created_at": "2026-12-04T10:15:00Z" }
```

You can only send from your own wallet. If many payments leave the same wallet at once, they run one at a time, so the balance never goes below zero.

## 5. Retrying safely

If your connection drops and you don't know whether a transfer went through, **send the exact same request again with the same `Idempotency-Key`**.

- Same key, same body: you get the first response back and no money moves a second time.
- Same key, different body: `422 idempotency_key_reused`. Nothing happens.
- A request that failed (for example `409 insufficient_funds`) is also saved under its key. Retrying it gives the same error, so use a **new** key once you have fixed the problem.

Rule of thumb: one key per payment you mean to make.

## 6. Reverse a transfer

The sender or an admin can reverse a transfer. It always moves back the full amount, and only once.

```
curl -X POST http://127.0.0.1:8000/transfers/2/reversal \
  -H "Authorization: Bearer $ASHA_TOKEN" \
  -H "Idempotency-Key: asha-reversal-001"
```

Response `201`:

```json
{ "reversal_id": 3, "reverses": 2, "amount": 2500, "currency": "INR", "created_at": "2026-12-04T11:00:00Z" }
```

The original transfer is never edited. `GET /transfers/2` shows `"reversed_by": 3`.

## 7. Reconcile the ledger (admin)

```
curl http://127.0.0.1:8000/admin/reconcile -H "Authorization: Bearer $ADMIN_TOKEN"
```

```json
{ "balanced": true, "checked_at": "2026-12-04T12:00:00Z", "problems": [] }
```

This only reads data. It checks that debits equal credits, that wallet balances match the ledger and that nobody has tampered with the ledger. It returns `200` even when it finds problems, and lists them in `problems`. See [api.md](api.md) section 3.4 for the kinds of problems.

## 8. Common errors

Every error has the same shape:

```json
{ "error": { "code": "insufficient_funds", "message": "The wallet does not have enough money for this transfer." } }
```

| Status | `code` | What to do |
| --- | --- | --- |
| `400` | `missing_idempotency_key` | Add an `Idempotency-Key` header. |
| `401` | `invalid_token` | Check the `Bearer` header, or ask the operator for a new token if it expired. |
| `403` | `forbidden` | You used someone else's wallet or transfer, or a user token for an admin action. |
| `404` | `not_found` | Check the wallet or transfer ID. |
| `405` | `method_not_allowed` | Ledger records can't be edited or deleted. Reverse the transfer instead. |
| `409` | `insufficient_funds` | Not enough money. Retry with a new key after adding funds. |
| `409` | `already_reversed` | The transfer was already reversed. |
| `409` | `reversal_not_possible` | The receiver has already spent the money. |
| `422` | `validation_error` | Bad amount, currency, ID or extra field, different currencies, or sending to the same wallet. |
| `422` | `idempotency_key_reused` | You used a key for a different request. Use a new key. |
| `503` | `busy` | The database is busy. Retry the same request with the same key. |
| `500` | `internal_error` | Something unexpected. Nothing was changed. |
