"""FR-5 route: the admin-only reconciliation check (docs/api.md section 3.4).

It returns 200 even when it finds problems, because the check itself worked.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.auth import require_admin
from app.api.deps import get_store
from app.api.schemas import ReconcileOut
from app.ledger import reconcile as ledger
from app.storage import WalletStore

router = APIRouter()


@router.get("/admin/reconcile", response_model=ReconcileOut)
def reconcile(
    token: Annotated[dict, Depends(require_admin)],
    store: Annotated[WalletStore, Depends(get_store)],
) -> dict:
    return ledger.reconcile(store)
