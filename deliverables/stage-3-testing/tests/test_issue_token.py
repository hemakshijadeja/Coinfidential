"""Tests for scripts/issue_token.py, the token tool for the live demo."""

import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_store
from app.main import app
from app.storage import SqliteStore
from scripts.issue_token import main

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """Point the script at a fresh database, the same way the server is pointed at one."""
    path = tmp_path / "demo.db"
    monkeypatch.setenv("COINFIDENTIAL_DB", str(path))
    return path


@pytest.fixture
def api(db_path):
    """A test client that reads the same database file as the script."""
    store = SqliteStore(db_path)
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()
    store.close()


def run_script(capsys, *args):
    code = main(list(args))
    out, err = capsys.readouterr()
    return code, out.strip(), err


def create_asha(api, admin_token):
    response = api.post(
        "/accounts",
        json={"name": "Asha", "wallets": [{"currency": "INR", "starting_balance": 100000}]},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 201
    return response.json()


def test_admin_token_can_run_reconciliation(api, capsys):
    code, token, _ = run_script(capsys, "--role", "admin")
    assert code == 0
    assert len(token) > 20

    response = api.get("/admin/reconcile", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["balanced"] is True


def test_user_token_can_see_own_wallet_but_not_reconcile(api, capsys):
    _, admin_token, _ = run_script(capsys, "--role", "admin")
    account = create_asha(api, admin_token)

    code, token, _ = run_script(capsys, "--role", "user", "--account-id", str(account["account_id"]))
    assert code == 0

    headers = {"Authorization": f"Bearer {token}"}
    wallet_id = account["wallets"][0]["wallet_id"]
    assert api.get(f"/wallets/{wallet_id}", headers=headers).status_code == 200
    assert api.get("/admin/reconcile", headers=headers).status_code == 403


def test_every_run_prints_a_new_token(db_path, capsys):
    _, first, _ = run_script(capsys, "--role", "admin")
    _, second, _ = run_script(capsys, "--role", "admin")
    assert first != second


def test_only_the_hash_is_saved(db_path, capsys):
    _, token, _ = run_script(capsys, "--role", "admin")
    store = SqliteStore(db_path)
    try:
        saved = [row["token_hash"] for row in store.conn.execute("SELECT token_hash FROM tokens")]
    finally:
        store.close()
    assert len(saved) == 1
    assert token not in saved


@pytest.mark.parametrize(
    "args, message",
    [
        (["--role", "user"], "needs --account-id"),
        (["--role", "admin", "--account-id", "3"], "leave out --account-id"),
        (["--role", "user", "--account-id", "99"], "does not exist"),
        (["--role", "user", "--account-id", "1"], "system account"),
    ],
)
def test_bad_arguments_print_an_error_and_no_token(db_path, capsys, args, message):
    code, out, err = run_script(capsys, *args)
    assert code == 1
    assert out == ""
    assert message in err


def test_unknown_role_is_rejected(db_path):
    with pytest.raises(SystemExit):
        main(["--role", "owner"])


def test_runs_from_the_command_line(db_path):
    # COINFIDENTIAL_DB is already set by the db_path fixture, and the child process inherits it.
    result = subprocess.run(
        [sys.executable, "scripts/issue_token.py", "--role", "admin"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout.strip() != ""
    assert db_path.exists()
