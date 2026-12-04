"""Helpers for the system (end-to-end) tests (TQ-3).

System tests act like a real client: they send HTTP requests and check the
replies. To see a balance they call GET /wallets, to see a transfer they call
GET /transfers, and to see whether the ledger is correct they call
GET /admin/reconcile. They only touch the database directly when a test must
fake something a client cannot do, such as an attacker editing a record.

Tokens come from issue_token(), because the operator hands out tokens and
there is no login endpoint (OD-13).
"""

import threading

import pytest

from app.api.auth import issue_token
from app.api.deps import get_store
from app.main import app
from app.storage import SqliteStore


class Api:
    """A small wrapper around the test client so each test reads like a user story."""

    def __init__(self, client, store):
        self.client = client
        self.store = store
        self.admin = issue_token(store, "admin")

    @staticmethod
    def headers(token, key=None):
        headers = {"Authorization": f"Bearer {token}"}
        if key is not None:
            headers["Idempotency-Key"] = key
        return headers

    def open_account(self, name, wallets):
        """Create an account as the admin. Returns (user token, {currency: wallet id})."""
        response = self.client.post(
            "/accounts", json={"name": name, "wallets": wallets}, headers=self.headers(self.admin)
        )
        assert response.status_code == 201, response.text
        body = response.json()
        token = issue_token(self.store, "user", body["account_id"])
        return token, {wallet["currency"]: wallet["wallet_id"] for wallet in body["wallets"]}

    def balance(self, wallet_id, token=None):
        """Read a balance through GET /wallets, as the admin unless a token is given."""
        response = self.client.get(f"/wallets/{wallet_id}", headers=self.headers(token or self.admin))
        assert response.status_code == 200, response.text
        return response.json()["balance"]

    def send(self, token, key, from_wallet_id, to_wallet_id, amount):
        body = {"from_wallet_id": from_wallet_id, "to_wallet_id": to_wallet_id, "amount": amount}
        return self.client.post("/transfers", json=body, headers=self.headers(token, key))

    def reverse(self, token, key, transfer_id):
        return self.client.post(f"/transfers/{transfer_id}/reversal", headers=self.headers(token, key))

    def transfer(self, transfer_id, token=None):
        return self.client.get(f"/transfers/{transfer_id}", headers=self.headers(token or self.admin))

    def reconcile(self):
        response = self.client.get("/admin/reconcile", headers=self.headers(self.admin))
        assert response.status_code == 200, response.text
        return response.json()

    def system_wallet(self, currency):
        """The system wallet's id. Clients are never told it, so we look it up."""
        return self.store.system_wallet_id(currency)

    @staticmethod
    def all_at_once(calls):
        """Run each call in its own thread, all starting at the same moment. Returns their results in order."""
        start = threading.Barrier(len(calls))
        results = [None] * len(calls)

        def run(number, call):
            start.wait()
            results[number] = call()

        threads = [threading.Thread(target=run, args=(number, call)) for number, call in enumerate(calls)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return results

    @staticmethod
    def assert_clean(response):
        """No internal error and no database detail ever reaches the client (FR-3 criterion 3, NFR-8)."""
        assert response.status_code < 500, response.text
        text = response.text.lower()
        assert "sqlite" not in text
        assert "traceback" not in text
        assert "locked" not in text


@pytest.fixture
def api(client, store):
    return Api(client, store)


@pytest.fixture
def parallel_api(client, store, tmp_path):
    """Like api, but every request opens its own database connection, like a real server.

    The client in tests/conftest.py shares one connection between all requests,
    which is fine one at a time but not when requests really run together (FR-3).
    The database file is the same one the store fixture uses.
    """
    db_path = tmp_path / "test.db"

    def own_store():
        request_store = SqliteStore(db_path)
        try:
            yield request_store
        finally:
            request_store.close()

    # The client fixture clears dependency_overrides when the test ends.
    app.dependency_overrides[get_store] = own_store
    return Api(client, store)

