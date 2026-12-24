"""Test data helpers."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"
TEST_SECRET = "test-secret-token"


def next_weekday(target_weekday: int) -> str:
    """Return the next date (today included) matching weekday (Mon=0)."""
    today = date.today()
    delta = (target_weekday - today.weekday()) % 7
    return (today + timedelta(days=delta)).isoformat()


def sample_loan(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "nim": "2410000001",
        "nama": "Budi Santoso",
        "ruang_lab": "LAB_A",
        "tanggal": date.today().isoformat(),
        "jam_ke": 2,
        "alat_id": 1,
        "jumlah": 1,
        "keperluan": "Praktikum pemrograman lanjut",
    }
    payload.update(overrides)
    return payload


def login_token(client: Any, username: str, password: str) -> str:
    """Sign in through the public API and return the bearer token."""
    response = client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["token_type"] == "bearer"
    return data["token"]


def bearer(token: str) -> dict[str, str]:
    """Build an Authorization header dictionary."""
    return {"Authorization": f"Bearer {token}"}
