"""Security tests for tokens and ownership (TQ-4, Security Testing, NFR-5, NFR-8).

Bad tokens must get 401, and acting on someone else's wallet must get 403 or
404. Nothing may give a 500 or change a balance.
"""

import pytest

from app.api.auth import issue_token

BAD_AUTH_HEADERS = [
    None,  # no header at all
    "",
    "Bearer",
    "Bearer ",
    "Bearer not-a-real-token",
    "Basic dXNlcjpwYXNz",
    "bearer lowercase-scheme",
    "Token abc",
    "Bearer ' OR '1'='1",
    "Bearer " + "x" * 5000,
]


def every_request(bank):
    """One request of each kind, as (method, path, json body)."""
    transfer = {"from_wallet_id": bank.asha_wallet, "to_wallet_id": bank.ravi_wallet, "amount": 50}
    return [
        ("GET", f"/wallets/{bank.asha_wallet}", None),
        ("POST", "/transfers", transfer),
        ("GET", f"/transfers/{bank.transfer_id}", None),
        ("POST", f"/transfers/{bank.transfer_id}/reversal", None),
        ("GET", "/admin/reconcile", None),
        ("POST", "/accounts", {"name": "Mallory", "wallets": [{"currency": "INR", "starting_balance": 5}]}),
    ]


@pytest.mark.parametrize("header", BAD_AUTH_HEADERS, ids=lambda header: repr(header)[:30])
def test_tq4_bad_token_is_rejected_everywhere(client, bank, header):
    for method, path, body in every_request(bank):
        headers = {"Idempotency-Key": "auth-test"}
        if header is not None:
            headers["Authorization"] = header
        response = client.request(method, path, json=body, headers=headers)
        assert response.status_code == 401, (method, path, response.text)
        assert response.json()["error"]["code"] == "invalid_token"
        bank.check(response, sent=header.removeprefix("Bearer ") if header else None)


def test_tq4_expired_token_is_rejected_everywhere(client, store, bank):
    asha_account = store.get_wallet(bank.asha_wallet)["account_id"]
    expired_tokens = [
        issue_token(store, "user", asha_account, hours=-1),
        issue_token(store, "admin", hours=-1),
    ]
    for token in expired_tokens:
        for method, path, body in every_request(bank):
            response = client.request(method, path, json=body, headers=bank.auth(token, "expired-test"))
            assert response.status_code == 401, (method, path, response.text)
            bank.check(response, sent=token)


def test_tq4_cannot_view_someone_elses_wallet(client, bank):
    response = client.get(f"/wallets/{bank.asha_wallet}", headers=bank.auth(bank.ravi))
    assert response.status_code == 403
    bank.check(response)


def test_tq4_cannot_send_from_someone_elses_wallet(client, bank):
    """Ravi tries to move money out of Asha's wallet into his own (FR-2.4, BR-4)."""
    body = {"from_wallet_id": bank.asha_wallet, "to_wallet_id": bank.ravi_wallet, "amount": 500}
    response = client.post("/transfers", json=body, headers=bank.auth(bank.ravi, "steal-1"))
    assert response.status_code == 403
    bank.check(response)


def test_tq4_admin_cannot_send_money(client, bank):
    """Admin tokens have no account, so they own no wallet to send from (BR-4)."""
    body = {"from_wallet_id": bank.asha_wallet, "to_wallet_id": bank.ravi_wallet, "amount": 500}
    response = client.post("/transfers", json=body, headers=bank.auth(bank.admin, "admin-send"))
    assert response.status_code == 403
    bank.check(response)


def test_tq4_receiver_cannot_reverse_a_transfer(client, bank):
    """Ravi received the transfer, so he must not be able to undo it and take Asha's money back out."""
    response = client.post(f"/transfers/{bank.transfer_id}/reversal", headers=bank.auth(bank.ravi, "rev-1"))
    assert response.status_code == 403
    bank.check(response)


@pytest.mark.parametrize("method, path", [("GET", "/transfers/{id}"), ("POST", "/transfers/{id}/reversal")])
def test_tq4_stranger_cannot_touch_a_transfer(client, bank, method, path):
    """Mallory is neither the sender nor the receiver of Asha's transfer."""
    path = path.format(id=bank.transfer_id)
    response = client.request(method, path, headers=bank.auth(bank.mallory, "stranger-1"))
    assert response.status_code in (403, 404)
    bank.check(response)


@pytest.mark.parametrize("path", ["/admin/reconcile", "/accounts"])
def test_tq4_user_cannot_use_admin_routes(client, bank, path):
    if path == "/accounts":
        body = {"name": "Mallory", "wallets": [{"currency": "INR", "starting_balance": 10**12}]}
        response = client.post(path, json=body, headers=bank.auth(bank.asha))
    else:
        response = client.get(path, headers=bank.auth(bank.asha))
    assert response.status_code == 403
    bank.check(response)
