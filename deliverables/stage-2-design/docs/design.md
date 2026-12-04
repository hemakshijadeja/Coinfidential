# Coinfidential Design Document

This is the starting point for our design (SE-2). It gives a short summary of the design and lists every UML and ER diagram we have, with a link to where it is. The details are in two documents:

- [architecture.md](architecture.md): the four layers, the component diagram, the folder layout and how errors are returned
- [database-design.md](database-design.md): the ER diagram, the tables, the system accounts, the append-only triggers, and sequence diagrams for reversal and reconciliation

The decisions behind the design are in the ADRs in [adr/](adr/), and each one cites at least one note from `brain/`.

## 1. Design summary

Coinfidential is one FastAPI service with one SQLite file in WAL mode. The code has four layers, and each layer only calls the one below it:

1. **API** (`app/api/`): routes, token checks, input checks and JSON errors
2. **Ledger rules** (`app/ledger/`): wallets, transfers, idempotency, reversals and reconciliation
3. **Storage layer** (`app/storage/`): the `WalletStore` interface and `SqliteStore`, which holds all the SQL
4. **SQLite**: the database file, with triggers that stop anyone changing or deleting ledger records

The key design decisions:

| Decision | Why | ADR |
| --- | --- | --- |
| Money is an integer in minor units, with one currency per wallet | Floats cannot add money exactly | [ADR-0001](adr/0001-supported-currencies.md) |
| A transfer can only be fully reversed, once | Keeps the audit trail simple | [ADR-0002](adr/0002-no-partial-reversals.md) |
| Ledger entries form a hash chain, and triggers block UPDATE, DELETE and REPLACE | Past records cannot change without being caught | [ADR-0003](adr/0003-tamper-detection.md) |
| Every write starts with `BEGIN IMMEDIATE` | Two payments can never spend the same money | [ADR-0004](adr/0004-begin-immediate-locking.md) |
| Random bearer tokens, stored only as SHA-256 hashes, that expire | A leaked database does not leak tokens | [ADR-0005](adr/0005-token-format-and-lifetime.md) |
| The ledger rules only talk to a `WalletStore` interface | Tests can use a fresh database every time | [ADR-0006](adr/0006-storage-provider-interface.md) |

## 2. Diagrams

| Diagram | Type | What it shows | Where |
| --- | --- | --- | --- |
| Use case diagram | UML | What wallet holders and administrators can do, and which FR each use case is | [diagrams/use-case.svg](diagrams/use-case.svg) |
| Component diagram | UML | The four layers and how a request flows through them | [architecture.md, Section 2](architecture.md#2-component-diagram) |
| Class diagram | UML | The storage interface, its SQLite class, the ledger modules, the API routers and the errors | Section 3 below |
| ER diagram | ER | Accounts, wallets, transactions, ledger entries, idempotency keys and tokens (the tokens table was added to the diagram in Stage 4) | [database-design.md, Section 1](database-design.md#1-er-diagram) |
| Transfer sequence diagram | UML | A transfer, a lost reply and the client's retry with the same idempotency key | [diagrams/transfer-sequence.svg](diagrams/transfer-sequence.svg) |
| Reversal sequence diagram | UML | How a reversal checks the transfer and writes the opposite entries | [database-design.md, Section 5](database-design.md#5-reversal) |
| Reconciliation sequence diagram | UML | How the admin check reads one snapshot and reports problems | [database-design.md, Section 6](database-design.md#6-reconciliation) |

## 3. Class diagram

The ledger modules are plain Python modules, not classes, so they are drawn as classes with the `module` label. Only the main functions are shown.

```mermaid
classDiagram
    direction TB

    class WalletStore {
        <<interface>>
        +write_transaction()
        +read_snapshot()
        +create_account(name) int
        +create_wallet(account_id, currency) int
        +get_wallet(wallet_id) dict
        +credit(wallet_id, amount)
        +debit(wallet_id, amount) bool
        +add_transaction(kind, reverses) int
        +add_entry(transaction_id, wallet_id, direction, amount) int
        +list_entries() list
        +get_idempotency(account_id, key) dict
        +save_idempotency(...)
        +save_token(token_hash, account_id, role, expires_at)
        +get_token(token_hash) dict
    }

    class SqliteStore {
        -connection
        +SqliteStore(path)
        +close()
    }

    class wallets {
        <<module>>
        +create_account(store, name, wallets) dict
        +fund_wallet(store, wallet_id, currency, amount)
    }

    class transfers {
        <<module>>
        +request_hash(from_id, to_id, amount) str
        +transfer(store, account_id, from_id, to_id, amount) dict
    }

    class reversals {
        <<module>>
        +reverse(store, original) dict
        +get_transfer(store, account_id, is_admin, transfer_id) dict
    }

    class reconcile {
        <<module>>
        +reconcile(store) dict
    }

    class tamper {
        <<module>>
        +find_tampered_entry(store) int
    }

    class API {
        <<FastAPI routers>>
        POST /accounts
        GET /wallets/id
        POST /transfers
        GET /transfers/id
        POST /transfers/id/reversal
        GET /admin/reconcile
    }

    class auth {
        <<module>>
        +issue_token(store, role, account_id) str
        +current_token(authorization) dict
        +require_admin(token) dict
    }

    class AppError {
        +status_code
        +code
        +message
    }
    class InsufficientFunds
    class IdempotencyKeyReused
    class AlreadyReversed
    class InvalidToken
    class Forbidden

    WalletStore <|.. SqliteStore : implements
    API ..> auth : checks token
    API ..> wallets
    API ..> transfers
    API ..> reversals
    API ..> reconcile
    reconcile ..> tamper
    wallets ..> WalletStore
    transfers ..> WalletStore
    reversals ..> WalletStore
    reconcile ..> WalletStore
    auth ..> WalletStore
    AppError <|-- InsufficientFunds
    AppError <|-- IdempotencyKeyReused
    AppError <|-- AlreadyReversed
    AppError <|-- InvalidToken
    AppError <|-- Forbidden
```

The important line is `WalletStore <|.. SqliteStore`: the ledger modules only depend on the interface, never on SQLite directly (SE-6, NFR-7).
