"""The web UI is served by the app and does not change the API."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_redirects_to_the_ui():
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/ui/"


def test_ui_page_and_files_are_served():
    page = client.get("/ui/")
    assert page.status_code == 200
    assert "Coinfidential" in page.text
    assert client.get("/ui/app.js").status_code == 200
    assert client.get("/ui/style.css").status_code == 200


def test_ui_calls_every_feature_endpoint():
    script = client.get("/ui/app.js").text
    for path in ["/accounts", "/wallets/", "/transfers", "/reversal", "/admin/reconcile", "/health"]:
        assert path in script


def test_ui_is_not_in_the_api_schema():
    paths = app.openapi()["paths"]
    assert "/" not in paths
    assert not any(path.startswith("/ui") for path in paths)


def test_ui_never_stores_tokens():
    script = client.get("/ui/app.js").text
    assert "localStorage" not in script
    assert "sessionStorage" not in script
