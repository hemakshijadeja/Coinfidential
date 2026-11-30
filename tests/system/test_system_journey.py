"""One full journey through the API, using every feature in order (FR-1 to FR-5).

Create two accounts, transfer, retry with the same key, reverse, then reconcile.
After every step we check the balances the way a client would see them.
"""


def test_full_journey(api):
    # FR-1: the admin opens two accounts. Asha starts with 1000.00 INR, Ravi with nothing.
    asha_token, asha = api.open_account("Asha", [
        {"currency": "INR", "starting_balance": 100000},
        {"currency": "USD", "starting_balance": 500},
    ])
    ravi_token, ravi = api.open_account("Ravi", [{"currency": "INR", "starting_balance": 0}])
    assert api.balance(asha["INR"], asha_token) == 100000
    assert api.balance(asha["USD"], asha_token) == 500
    assert api.balance(ravi["INR"], ravi_token) == 0
    assert api.reconcile()["balanced"] is True

    # FR-2: Asha sends Ravi 250.00 INR.
    sent = api.send(asha_token, "rent-november", asha["INR"], ravi["INR"], 25000)
    assert sent.status_code == 201
    transfer_id = sent.json()["transfer_id"]
    assert api.balance(asha["INR"], asha_token) == 75000
    assert api.balance(ravi["INR"], ravi_token) == 25000

    # FR-2: the reply was lost, so Asha's app sends the same request again with the same key.
    retry = api.send(asha_token, "rent-november", asha["INR"], ravi["INR"], 25000)
    assert retry.status_code == 201
    assert retry.json() == sent.json()
    assert api.balance(asha["INR"], asha_token) == 75000
    assert api.balance(ravi["INR"], ravi_token) == 25000

    # FR-4: Asha paid by mistake and reverses the transfer.
    reversal = api.reverse(asha_token, "undo-rent-november", transfer_id)
    assert reversal.status_code == 201
    reversal_id = reversal.json()["reversal_id"]
    assert api.balance(asha["INR"], asha_token) == 100000
    assert api.balance(ravi["INR"], ravi_token) == 0
    # The original transfer is still there, and now points at its reversal.
    shown = api.transfer(transfer_id, ravi_token).json()
    assert shown["amount"] == 25000
    assert shown["reversed_by"] == reversal_id
    # Reversing again is refused, and the USD wallet was never touched.
    assert api.reverse(asha_token, "undo-again", transfer_id).status_code == 409
    assert api.balance(asha["USD"], asha_token) == 500

    # FR-5: the admin runs the check. Everything balances.
    result = api.reconcile()
    assert result["balanced"] is True
    assert result["problems"] == []
    # And Ravi is not allowed to run it.
    assert api.client.get("/admin/reconcile", headers=api.headers(ravi_token)).status_code == 403
