"""Checks that docs/openapi.json is up to date with the app (SE-7)."""

import json

from app.main import app
from scripts.export_openapi import OUTPUT


def test_openapi_file_matches_the_app():
    saved = json.loads(OUTPUT.read_text(encoding="utf-8"))
    assert saved == app.openapi(), "docs/openapi.json is out of date. Run: python scripts/export_openapi.py"


def test_openapi_file_lists_every_endpoint():
    saved = json.loads(OUTPUT.read_text(encoding="utf-8"))
    for path in ["/health", "/accounts", "/wallets/{wallet_id}", "/transfers", "/admin/reconcile"]:
        assert path in saved["paths"]
