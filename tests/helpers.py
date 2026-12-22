"""Test data helpers."""

from __future__ import annotations

from datetime import date, timedelta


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
