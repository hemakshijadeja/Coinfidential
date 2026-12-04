"""SK-5: run a complete product workflow and verify ledger consistency.

Usage (from the repo root, works on Windows):

    python scripts/simulate_transfer.py

It sends real HTTP requests to the app through FastAPI's TestClient, so no
server has to be started. Everything happens in a fresh SQLite file inside a
temporary folder, which is deleted at the end. The real coinfidential.db is
never opened.

Steps:
  1. setup       create two accounts with INR wallets (Asha 1000, Ravi 0)
  2. transfer    Asha sends 300 to Ravi
  3. retry       the same request with the same idempotency key moves no money,
                 and the same key with a different amount is rejected
  4. concurrent  8 payments of 150 from Asha at the same moment: only as many
                 succeed as her balance allows, and it never goes negative
  5. reversal    the first transfer is reversed, and a second reversal is refused
  6. reconcile   GET /admin/reconcile reports a balanced ledger

Prints PASS or FAIL for each step. Exits with 0 if every step passed, otherwise 1.
"""

import os
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PAYMENTS_AT_ONCE = 8
PAYMENT_AMOUNT = 150


class Simulation:
    def __init__(self, db_path):
        # Imported here, after main() has pointed COINFIDENTIAL_DB at the temporary file.
        from fastapi.testclient import TestClient

        from app.api.auth import issue_token
        from app.api.deps import get_store
        from app.main import app
        from app.storage import SqliteStore

        self.db_path = db_path
        self.issue_token = issue_token
        self.SqliteStore = SqliteStore
        self.app = app
        self.get_store = get_store

        # Every request opens its own connection to the temporary database, like a real server.
        def own_store():
            store = SqliteStore(db_path)
            try:
                yield store
            finally:
                store.close()

        app.dependency_overrides[get_store] = own_store
        self.client = TestClient(app, raise_server_exceptions=False)
        self.store = SqliteStore(db_path)
        self.admin = issue_token(self.store, "admin")
        self.data = {}

    def close(self):
        self.app.dependency_overrides.clear()
        self.client.close()
        # SQLite files must be closed before Windows lets us delete the folder.
        self.store.close()

    # Small helpers

    @staticmethod
    def headers(token, key=None):
        headers = {"Authorization": f"Bearer {token}"}
        if key is not None:
            headers["Idempotency-Key"] = key
        return headers

    def open_account(self, name, starting_balance):
        body = {"name": name, "wallets": [{"currency": "INR", "starting_balance": starting_balance}]}
        response = self.client.post("/accounts", json=body, headers=self.headers(self.admin))
        check(response.status_code == 201, f"creating {name} gave {response.status_code}: {response.text}")
        account = response.json()
        token = self.issue_token(self.store, "user", account["account_id"])
        return token, account["wallets"][0]["wallet_id"]

    def balance(self, wallet_id):
        response = self.client.get(f"/wallets/{wallet_id}", headers=self.headers(self.admin))
        check(response.status_code == 200, f"reading wallet {wallet_id} gave {response.status_code}")
        return response.json()["balance"]

    def send(self, key, amount):
        body = {"from_wallet_id": self.data["asha_wallet"], "to_wallet_id": self.data["ravi_wallet"], "amount": amount}
        return self.client.post("/transfers", json=body, headers=self.headers(self.data["asha_token"], key))

    def balances(self):
        return self.balance(self.data["asha_wallet"]), self.balance(self.data["ravi_wallet"])

    # The steps

    def step_setup(self):
        self.data["asha_token"], self.data["asha_wallet"] = self.open_account("Test Asha", 1000)
        self.data["ravi_token"], self.data["ravi_wallet"] = self.open_account("Test Ravi", 0)
        check(self.balances() == (1000, 0), f"balances are {self.balances()}, expected (1000, 0)")
        return "Asha 1000, Ravi 0"

    def step_transfer(self):
        response = self.send("sim-transfer-1", 300)
        check(response.status_code == 201, f"transfer gave {response.status_code}: {response.text}")
        self.data["transfer_id"] = response.json()["transfer_id"]
        check(self.balances() == (700, 300), f"balances are {self.balances()}, expected (700, 300)")
        return f"transfer {self.data['transfer_id']}: Asha 700, Ravi 300"

    def step_retry(self):
        response = self.send("sim-transfer-1", 300)
        check(response.status_code == 201, f"retry gave {response.status_code}: {response.text}")
        check(
            response.json()["transfer_id"] == self.data["transfer_id"],
            "retry returned a different transfer id, so the money moved twice",
        )
        check(self.balances() == (700, 300), f"balances changed to {self.balances()} after the retry")

        reused = self.send("sim-transfer-1", 999)
        check(reused.status_code == 422, f"same key with a new amount gave {reused.status_code}, expected 422")
        check(reused.json()["error"]["code"] == "idempotency_key_reused", f"wrong error: {reused.text}")
        check(self.balances() == (700, 300), f"balances changed to {self.balances()} after the reused key")
        return "same key gave the same transfer, a changed request was rejected"

    def step_concurrent(self):
        start_balance, ravi_before = self.balances()
        start = threading.Barrier(PAYMENTS_AT_ONCE)
        results = [None] * PAYMENTS_AT_ONCE

        def pay(number):
            start.wait()
            results[number] = self.send(f"sim-concurrent-{number}", PAYMENT_AMOUNT)

        threads = [threading.Thread(target=pay, args=(number,)) for number in range(PAYMENTS_AT_ONCE)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        codes = [response.status_code for response in results]
        check(all(code in (201, 409) for code in codes), f"unexpected status codes: {codes}")
        succeeded = codes.count(201)
        expected = start_balance // PAYMENT_AMOUNT
        asha, ravi = self.balances()
        check(succeeded == expected, f"{succeeded} payments succeeded, expected {expected}")
        check(asha >= 0, f"Asha's balance went negative: {asha}")
        check(asha == start_balance - succeeded * PAYMENT_AMOUNT, f"Asha has {asha}, which does not match")
        check(ravi == ravi_before + succeeded * PAYMENT_AMOUNT, f"Ravi has {ravi}, which does not match")
        return f"{succeeded} of {PAYMENTS_AT_ONCE} succeeded, {codes.count(409)} refused, Asha {asha}, Ravi {ravi}"

    def step_reversal(self):
        asha_before, ravi_before = self.balances()
        url = f"/transfers/{self.data['transfer_id']}/reversal"
        token = self.data["asha_token"]

        response = self.client.post(url, headers=self.headers(token, "sim-reversal-1"))
        check(response.status_code == 201, f"reversal gave {response.status_code}: {response.text}")
        check(
            self.balances() == (asha_before + 300, ravi_before - 300),
            f"balances are {self.balances()} after the reversal",
        )

        again = self.client.post(url, headers=self.headers(token, "sim-reversal-2"))
        check(again.status_code == 409, f"second reversal gave {again.status_code}, expected 409")
        check(again.json()["error"]["code"] == "already_reversed", f"wrong error: {again.text}")
        return f"reversal {response.json()['reversal_id']}: Asha {asha_before + 300}, Ravi {ravi_before - 300}"

    def step_reconcile(self):
        response = self.client.get("/admin/reconcile", headers=self.headers(self.admin))
        check(response.status_code == 200, f"reconcile gave {response.status_code}: {response.text}")
        report = response.json()
        check(report["balanced"] is True, f"ledger is not balanced: {report['problems']}")
        check(sum(self.balances()) == 1000, f"Asha and Ravi hold {sum(self.balances())} in total, expected 1000")
        return "balanced, no problems, total still 1000"


class StepFailed(Exception):
    pass


def check(condition, message):
    if not condition:
        raise StepFailed(message)


STEPS = ["setup", "transfer", "retry", "concurrent", "reversal", "reconcile"]


def run(hooks=None):
    """Run every step on a fresh temporary database. Returns (database path, [(step, passed, detail)]).

    hooks is only for scripts/evaluate_simulate_transfer.py: {step name: function(simulation)}.
    The function runs just before that step, so the evaluation can break something on purpose.
    """
    hooks = hooks or {}
    results = []

    # ignore_cleanup_errors: on Windows a WAL file can stay locked for a moment after closing.
    with tempfile.TemporaryDirectory(prefix="coinfidential-sim-", ignore_cleanup_errors=True) as folder:
        db_path = Path(folder) / "simulation.db"
        # Safety net: even if get_store were called without the override, it would use the temp file.
        os.environ["COINFIDENTIAL_DB"] = str(db_path)

        simulation = Simulation(db_path)
        try:
            for name in STEPS:
                try:
                    if name in hooks:
                        hooks[name](simulation)
                    detail = getattr(simulation, f"step_{name}")()
                    results.append((name, True, detail))
                except Exception as error:  # noqa: BLE001 - any error means this step failed
                    results.append((name, False, f"{type(error).__name__}: {error}"))
        finally:
            simulation.close()

    return db_path, results


def main() -> int:
    db_path, results = run()
    print(f"Used a temporary database: {db_path}")
    print()

    for name, passed, detail in results:
        print(f"{name:<11} {'PASS' if passed else 'FAIL'}  {detail}")

    failed = [name for name, passed, _ in results if not passed]
    print()
    print("All steps passed." if not failed else f"Failed steps: {', '.join(failed)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
