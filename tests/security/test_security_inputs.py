"""Security tests for bad input (TQ-4, TQ-6, Security Testing, NFR-5, NFR-8).

Every bad value must be rejected with a 4xx error. Nothing may give a 500,
change a balance, or echo the bad value back in the reply.
"""

import pytest

SQL_INJECTION = [
    "1 OR 1=1",
    "1; DROP TABLE wallets; --",
    "' OR '1'='1",
    "1 UNION SELECT token_hash FROM tokens",
]

BAD_AMOUNTS = [
    -1,
    -500,
    -(10**12),
    0,
    10.5,
    0.01,
    1.0,  # a float, even a whole one, is not allowed (TQ-6)
    1e3,
    "100",
    "abc",
    "",
    None,
    True,
    [100],
    {"value": 100},
    10**12 + 1,
    10**30,
    *SQL_INJECTION,
]

BAD_BODY_WALLET_IDS = [0, -1, 1.5, "1", "", None, True, 2**63, 10**30, [1], {"id": 1}, *SQL_INJECTION]

BAD_PATH_IDS = ["abc", "0", "-1", "1.5", "99999999999999999999999", "%00", "null", *SQL_INJECTION]


def send(client, bank, body, key="key-1", token=None):
    return client.post("/transfers", json=body, headers=bank.auth(token or bank.asha, key))


def transfer_body(bank, **changes):
    body = {"from_wallet_id": bank.asha_wallet, "to_wallet_id": bank.ravi_wallet, "amount": 50}
    body.update(changes)
    return body


# ---------- amounts ----------


@pytest.mark.parametrize("amount", BAD_AMOUNTS)
def test_tq4_bad_transfer_amount_is_rejected(client, bank, amount):
    response = send(client, bank, transfer_body(bank, amount=amount))
    assert response.status_code == 422
    bank.check(response, sent=amount)


def test_tq4_missing_amount_is_rejected(client, bank):
    body = transfer_body(bank)
    del body["amount"]
    response = send(client, bank, body)
    assert response.status_code == 422
    bank.check(response)


# A new wallet may start with 0, so 0 is left out here.
@pytest.mark.parametrize("amount", [amount for amount in BAD_AMOUNTS if amount != 0])
def test_tq4_bad_starting_balance_is_rejected(client, bank, amount):
    body = {"name": "Neha", "wallets": [{"currency": "INR", "starting_balance": amount}]}
    response = client.post("/accounts", json=body, headers=bank.auth(bank.admin))
    assert response.status_code == 422
    bank.check(response, sent=amount)


def test_tq4_amount_above_balance_is_rejected(client, bank):
    """Not a bad value, but Asha does not have this much (FR-3)."""
    response = send(client, bank, transfer_body(bank, amount=10**12))
    assert response.status_code == 409
    bank.check(response)


# ---------- wallet and transfer IDs ----------


@pytest.mark.parametrize("field", ["from_wallet_id", "to_wallet_id"])
@pytest.mark.parametrize("wallet_id", BAD_BODY_WALLET_IDS)
def test_tq4_malformed_wallet_id_in_transfer_is_rejected(client, bank, field, wallet_id):
    response = send(client, bank, transfer_body(bank, **{field: wallet_id}))
    assert response.status_code == 422
    bank.check(response, sent=wallet_id)


@pytest.mark.parametrize("field", ["from_wallet_id", "to_wallet_id"])
def test_tq4_wallet_that_does_not_exist_is_rejected(client, bank, field):
    response = send(client, bank, transfer_body(bank, **{field: 999_999}))
    assert response.status_code in (403, 404)
    bank.check(response)


@pytest.mark.parametrize("bad_id", BAD_PATH_IDS)
@pytest.mark.parametrize("method, path", [
    ("GET", "/wallets/{id}"),
    ("GET", "/transfers/{id}"),
    ("POST", "/transfers/{id}/reversal"),
])
def test_tq4_malformed_id_in_path_is_rejected(client, bank, bad_id, method, path):
    response = client.request(method, path.format(id=bad_id), headers=bank.auth(bank.admin, "path-1"))
    assert response.status_code in (404, 422)
    bank.check(response, sent=bad_id)


def test_tq4_sql_injection_leaves_tables_in_place(client, store, bank):
    """After all the injection attempts the database still works normally."""
    for text in SQL_INJECTION:
        client.get(f"/wallets/{text}", headers=bank.auth(bank.admin))
        send(client, bank, transfer_body(bank, from_wallet_id=text), key=text)
    assert len(store.list_wallets()) >= 4
    response = client.get("/admin/reconcile", headers=bank.auth(bank.admin))
    assert response.status_code == 200
    assert response.json()["balanced"] is True


# ---------- sending to yourself ----------


def test_tq4_transfer_to_same_wallet_is_rejected(client, bank):
    body = transfer_body(bank, to_wallet_id=bank.asha_wallet)
    response = send(client, bank, body)
    assert response.status_code == 422
    bank.check(response)

    # Retrying with the same key gives the same rejection and still moves nothing.
    response = send(client, bank, body)
    assert response.status_code == 422
    bank.check(response)


# ---------- idempotency keys ----------


@pytest.mark.parametrize("key", [None, "", "   "])
def test_tq4_missing_idempotency_key_is_rejected(client, bank, key):
    headers = {"Authorization": f"Bearer {bank.asha}"}
    if key is not None:
        headers["Idempotency-Key"] = key
    for path, body in [("/transfers", transfer_body(bank)), (f"/transfers/{bank.transfer_id}/reversal", None)]:
        response = client.post(path, json=body, headers=headers)
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "missing_idempotency_key"
        bank.check(response)


@pytest.mark.parametrize("key", ["k" * 256, "k" * 10_000], ids=["256-chars", "10000-chars"])
def test_tq4_too_long_idempotency_key_is_rejected(client, bank, key):
    for path, body in [("/transfers", transfer_body(bank)), (f"/transfers/{bank.transfer_id}/reversal", None)]:
        response = client.post(path, json=body, headers=bank.auth(bank.asha, key))
        assert response.status_code == 422
        bank.check(response, sent=key)


def test_tq4_idempotency_key_reused_for_different_body_is_rejected(client, bank):
    """The setup transfer used "setup-1" for 100 paise. Reusing it for another amount must not move money."""
    response = send(client, bank, transfer_body(bank, amount=999), key="setup-1")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "idempotency_key_reused"
    bank.check(response)


# ---------- extra fields and broken bodies ----------


@pytest.mark.parametrize("extra", [
    {"balance": 10**12},
    {"currency": "USD"},
    {"account_id": 1},
    {"is_admin": True},
    {"amount_paise": 50},
    {"__proto__": {"admin": True}},
])
def test_tq4_extra_field_in_transfer_is_rejected(client, bank, extra):
    response = send(client, bank, transfer_body(bank, **extra))
    assert response.status_code == 422
    bank.check(response)


@pytest.mark.parametrize("body", [
    {"name": "Neha", "wallets": [{"currency": "INR", "starting_balance": 1}], "is_system": 1},
    {"name": "Neha", "wallets": [{"currency": "INR", "starting_balance": 1, "balance": 10**12}]},
])
def test_tq4_extra_field_in_new_account_is_rejected(client, bank, body):
    response = client.post("/accounts", json=body, headers=bank.auth(bank.admin))
    assert response.status_code == 422
    bank.check(response)


BROKEN_BODIES = [
    b"",
    b"not json",
    b"{",
    b"[]",
    b"null",
    b'"text"',
    b"123",
    b'{"amount": NaN}',
    pytest.param(b'{"amount": "\xff"}', id="bad-utf8"),
    pytest.param(b'{"amount": 1' + b"0" * 5000 + b"}", id="5000-digit-number"),
    pytest.param(b"[" * 100_000 + b"]" * 100_000, id="nested-too-deep"),
]


@pytest.mark.parametrize("raw", BROKEN_BODIES)
def test_tq4_broken_json_body_is_rejected(client, bank, raw):
    headers = bank.auth(bank.asha, "raw-1") | {"Content-Type": "application/json"}
    response = client.post("/transfers", content=raw, headers=headers)
    assert response.status_code in (400, 422)
    bank.check(response)


def test_tq4_body_that_is_not_json_is_rejected(client, bank):
    headers = bank.auth(bank.asha, "raw-2") | {"Content-Type": "text/plain"}
    response = client.post("/transfers", content=b'{"amount": 50}', headers=headers)
    assert response.status_code == 422
    bank.check(response)


# ---------- NFR-8: replies never echo input ----------


def test_nfr8_error_reply_does_not_echo_input(client, bank):
    marker = "ECHO-ME-<script>alert(1)</script>"
    tries = [
        client.get(f"/wallets/{marker}", headers=bank.auth(bank.admin)),
        send(client, bank, transfer_body(bank, amount=marker)),
        send(client, bank, transfer_body(bank, to_wallet_id=marker)),
        send(client, bank, transfer_body(bank, **{marker: 1})),
        client.get(f"/wallets/{bank.asha_wallet}", headers={"Authorization": f"Bearer {marker}"}),
        client.post("/accounts", json={"name": marker, "wallets": []}, headers=bank.auth(bank.admin)),
    ]
    for response in tries:
        bank.check(response, sent=marker)
        assert "echo-me" not in response.text.lower()
