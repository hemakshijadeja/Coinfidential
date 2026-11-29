"""FR-2 and FR-4 routes: send money, reverse a transfer, view a transfer (docs/api.md sections 3.2 and 3.3).

There are no PUT, PATCH or DELETE routes for transfers, so FastAPI answers those with 405.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Path
from fastapi.responses import JSONResponse

from app.api.auth import current_token
from app.api.deps import get_store
from app.api.schemas import (
    MAX_ID,
    NewTransfer,
    ReversalOut,
    TransferDetails,
    TransferOut,
)
from app.errors import Forbidden, MissingIdempotencyKey, ValidationFailed
from app.ledger import reversals
from app.ledger import transfers as ledger
from app.storage import WalletStore

router = APIRouter()

MAX_KEY_LENGTH = 255


def clean_idempotency_key(idempotency_key: str | None) -> str:
    """Every money-moving request needs a key (FR-2.1)."""
    if idempotency_key is None or idempotency_key.strip() == "":
        raise MissingIdempotencyKey()
    key = idempotency_key.strip()
    if len(key) > MAX_KEY_LENGTH:
        raise ValidationFailed("The idempotency key is too long.")
    return key


@router.post("/transfers", status_code=201, response_model=TransferOut)
def create_transfer(
    body: NewTransfer,
    token: Annotated[dict, Depends(current_token)],
    store: Annotated[WalletStore, Depends(get_store)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> JSONResponse:
    key = clean_idempotency_key(idempotency_key)

    # Admin tokens have no account, so they own no wallet to send from (BR-4).
    if token["account_id"] is None:
        raise Forbidden("You can only send money from your own wallet.")

    status_code, result = ledger.make_transfer(
        store, token["account_id"], key, body.from_wallet_id, body.to_wallet_id, body.amount
    )
    # The result may be a saved error from an earlier try, so we set the status ourselves.
    return JSONResponse(status_code=status_code, content=result)


@router.post("/transfers/{transfer_id}/reversal", status_code=201, response_model=ReversalOut)
def reverse_transfer(
    transfer_id: Annotated[int, Path(ge=1, le=MAX_ID)],
    token: Annotated[dict, Depends(current_token)],
    store: Annotated[WalletStore, Depends(get_store)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> JSONResponse:
    key = clean_idempotency_key(idempotency_key)
    is_admin = token["role"] == "admin"

    status_code, result = reversals.make_reversal(store, token["account_id"], is_admin, key, transfer_id)
    return JSONResponse(status_code=status_code, content=result)


@router.get("/transfers/{transfer_id}", response_model=TransferDetails)
def get_transfer(
    transfer_id: Annotated[int, Path(ge=1, le=MAX_ID)],
    token: Annotated[dict, Depends(current_token)],
    store: Annotated[WalletStore, Depends(get_store)],
) -> dict:
    is_admin = token["role"] == "admin"
    return reversals.get_transfer(store, token["account_id"], is_admin, transfer_id)
