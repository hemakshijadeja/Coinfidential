"""Issue a bearer token for the live demo (ADR-0005, OD-13).

Usage (from the repo root, the same folder you start uvicorn from):

    python scripts/issue_token.py --role admin
    python scripts/issue_token.py --role user --account-id 3

It opens the same database as the server: COINFIDENTIAL_DB, or coinfidential.db
if that is not set. Only the token's hash is saved. The token itself is printed
once, so copy it straight into your Bruno environment and do not commit it.

Admin tokens last 1 hour and user tokens last 24 hours.
"""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.api.auth import issue_token
from app.storage import SqliteStore


def make_token(db_path, role, account_id=None):
    """Check the arguments and return a new token. Raises ValueError if they are wrong."""
    if role == "admin" and account_id is not None:
        raise ValueError("an admin token does not belong to an account, so leave out --account-id")
    if role == "user" and account_id is None:
        raise ValueError("a user token needs --account-id")

    store = SqliteStore(db_path)
    try:
        if role == "user":
            account = store.get_account(account_id)
            if account is None:
                raise ValueError(f"account {account_id} does not exist")
            if account["is_system"]:
                raise ValueError(f"account {account_id} is a system account, pick a customer account")
        return issue_token(store, role, account_id)
    finally:
        store.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Print a new bearer token for the Coinfidential API.")
    parser.add_argument("--role", choices=["admin", "user"], required=True)
    parser.add_argument("--account-id", type=int, help="the account a user token belongs to")
    args = parser.parse_args(argv)

    # Same setting and default as app/api/deps.py, so the server will accept the token.
    db_path = os.environ.get("COINFIDENTIAL_DB", "coinfidential.db")
    try:
        token = make_token(db_path, args.role, args.account_id)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
