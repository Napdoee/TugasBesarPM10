"""FastAPI backend routing tests.

The user interface lives in the separate Node.js frontend; the backend only
serves the JSON API, WebSocket monitoring, and API documentation.
"""

from __future__ import annotations

from tests.helpers import bearer, login_token, ADMIN_USERNAME, ADMIN_PASSWORD


def test_root_api_index(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    data = response.json()
    assert data == {
        "name": "Lab Management API",
        "version": "1.0.0",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/health",
    }


def test_backend_does_not_serve_legacy_html_pages(client):
    for path in ["/ssr", "/csr", "/alat", "/alat/1", "/peminjaman", "/monitoring", "/logs"]:
        response = client.get(path)
        assert response.status_code == 404, f"{path} -> {response.status_code}"


def test_backend_does_not_serve_legacy_static_assets(client):
    for path in ["/static/app.js", "/static/style.css", "/static/missing.css"]:
        assert client.get(path).status_code == 404


def test_openapi_documents_auth_feedback_and_account_routes(client):
    schema = client.get("/openapi.json").json()
    paths = set(schema["paths"])
    for expected in [
        "/api/auth/login",
        "/api/auth/me",
        "/api/alat",
        "/api/alat/{alat_id}",
        "/api/peminjaman",
        "/api/peminjaman/saya",
        "/api/peminjaman/{peminjaman_id}",
        "/api/peminjaman/{peminjaman_id}/status",
        "/api/peminjaman/{peminjaman_id}/evaluate",
        "/api/umpan-balik",
        "/api/umpan-balik/{feedback_id}/status",
        "/api/akun",
        "/api/akun/{akun_id}/password",
        "/api/akun/{akun_id}",
        "/api/logs/summary",
    ]:
        assert expected in paths, expected


def test_api_health_and_docs_are_public_without_token(anon_client):
    assert anon_client.get("/health").status_code == 200
    assert anon_client.get("/docs").status_code == 200
    assert anon_client.get("/openapi.json").status_code == 200
    assert anon_client.get("/").status_code == 200


def test_auth_endpoints_visible_in_openapi(anon_client):
    token = login_token(anon_client, ADMIN_USERNAME, ADMIN_PASSWORD)
    me = anon_client.get("/api/auth/me", headers=bearer(token))
    assert me.status_code == 200
    assert me.json()["role"] == "admin"
