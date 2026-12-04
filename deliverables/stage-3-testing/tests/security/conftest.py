"""Helpers for the security tests (TQ-4, Security Testing, NFR-5, NFR-8).

Every security test sends a bad request and then calls bank.check(response),
which makes sure that:

- the reply is a 4xx error, never a 500;
- the reply uses our error format and shows no internal details (NFR-8);
- the reply does not echo back what we sent (NFR-8);
- no balance and no ledger entry changed.
"""

from types import SimpleNamespace

import pytest

from app.api.auth import issue_token

START = 10_000  # starting balance of each test wallet, in paise


def auth(token, key=None):
    headers = {"Authorization": f"Bearer {token}"}
    if key is not None:
        headers["Idempotency-Key"] = key
    return headers


def snapshot(store):
    """Every wallet balance plus the number of ledger entries."""
    balances = {wallet["id"]: wallet["balance"] for wallet in store.list_wallets()}
    return balances, len(store.list_entries())


def check_rejected(response, store, before, sent=None):
    assert 400 <= response.status_code < 500, response.text

    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message"}

    text = response.text.lower()
    for word in ["sqlite", "traceback", "select ", "insert ", "exception", "pydantic", "input"]:
        assert word not in text, f"reply shows internal detail: {word!r}"

    if isinstance(sent, str) and sent.strip() != "":
        assert sent.lower() not in text, "reply echoes the user's input"

    assert snapshot(store) == before, "a balance or the ledger changed"


@pytest.fixture
def bank(client, store):
    """Three users, each with one INR wallet, and one transfer from Asha to Ravi."""
    admin = issue_token(store, "admin")

    def open_account(name):
        body = {"name": name, "wallets": [{"currency": "INR", "starting_balance": START}]}
        response = client.post("/accounts", json=body, headers=auth(admin))
        assert response.status_code == 201, response.text
        account = response.json()
        return account["wallets"][0]["wallet_id"], issue_token(store, "user", account["account_id"])

    asha_wallet, asha = open_account("Asha")
    ravi_wallet, ravi = open_account("Ravi")
    mallory_wallet, mallory = open_account("Mallory")  # a stranger to the transfer below

    body = {"from_wallet_id": asha_wallet, "to_wallet_id": ravi_wallet, "amount": 100}
    response = client.post("/transfers", json=body, headers=auth(asha, "setup-1"))
    assert response.status_code == 201, response.text

    before = snapshot(store)
    return SimpleNamespace(
        auth=auth,
        check=lambda response, sent=None: check_rejected(response, store, before, sent),
        admin=admin,
        asha=asha,
        ravi=ravi,
        mallory=mallory,
        asha_wallet=asha_wallet,
        ravi_wallet=ravi_wallet,
        mallory_wallet=mallory_wallet,
        transfer_id=response.json()["transfer_id"],
    )
