from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api import reconcile, transfers, wallets
from app.errors import add_error_handlers

# The web UI: plain HTML, CSS and JavaScript that call this same API.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(title="Coinfidential", version="0.1.0")
add_error_handlers(app)
app.include_router(wallets.router)
app.include_router(transfers.router)
app.include_router(reconcile.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def home() -> RedirectResponse:
    return RedirectResponse(url="/ui/")


# Mounted last so it never hides an API route. Mounts are not part of the OpenAPI schema.
app.mount("/ui", StaticFiles(directory=FRONTEND_DIR, html=True), name="ui")
