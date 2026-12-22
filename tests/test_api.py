"""REST API tests covering success paths, validation, and error mapping."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from tests.helpers import next_weekday, sample_loan


def create_tool(client, **overrides):
    payload = {
        "nama": "Kamera Uji",
        "kategori": "Kamera",
        "stok_total": 5,
        "deskripsi": "Kamera untuk praktikum.",
    }
    payload.update(overrides)
    response = client.post("/api/alat", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_health_ok_contract(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "dependencies": {"db": "ok"}}


def test_health_returns_503_when_database_fails(client, monkeypatch, tmp_path):
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path))
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "error", "dependencies": {"db": "error"}}


def test_docs_and_openapi_available(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_list_alat_returns_seed(client):
    response = client.get("/api/alat")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 6
    assert data[0]["nama"] == "Laptop ASUS VivoBook 14"
    assert data[0]["stok_tersedia"] == 10
    assert set(data[0]) == {
        "id",
        "nama",
        "kategori",
        "stok_total",
        "stok_tersedia",
        "deskripsi",
    }


def test_create_alat_and_default_deskripsi(client):
    response = client.post(
        "/api/alat",
        json={"nama": "Kamera A", "kategori": "Kamera", "stok_total": 4},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["id"] > 0
    assert data["stok_tersedia"] == 4
    assert data["deskripsi"] == ""
    assert client.get(f"/api/alat/{data['id']}").status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {"nama": "ab", "kategori": "X", "stok_total": 1},
        {"nama": "Valid", "kategori": "", "stok_total": 1},
        {"nama": "Valid", "kategori": "X", "stok_total": -1},
        {"nama": "Valid", "kategori": "X"},
        {"kategori": "X", "stok_total": 1},
    ],
)
def test_create_alat_pydantic_validation_422(client, payload):
    response = client.post("/api/alat", json=payload)
    assert response.status_code == 422


def test_invalid_tool_name_domain_error_422(client):
    response = client.post(
        "/api/alat", json={"nama": "  a", "kategori": "X", "stok_total": 1}
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "Nama alat minimal 3 karakter."}


def test_update_alat_shifts_available_stock_and_rejects_negative(client):
    alat = create_tool(client, stok_total=5)
    loan = client.post(
        "/api/peminjaman", json=sample_loan(alat_id=alat["id"], jumlah=2)
    )
    assert loan.status_code == 201
    assert client.get(f"/api/alat/{alat['id']}").json()["stok_tersedia"] == 3

    updated = client.put(
        f"/api/alat/{alat['id']}",
        json={
            "nama": "Kamera Diubah",
            "kategori": "Optik",
            "stok_total": 4,
            "deskripsi": "Baru",
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["nama"] == "Kamera Diubah"
    assert body["stok_total"] == 4
    assert body["stok_tersedia"] == 2

    invalid = client.put(
        f"/api/alat/{alat['id']}",
        json={"nama": "Kamera Diubah", "kategori": "Optik", "stok_total": 1},
    )
    assert invalid.status_code == 422
    assert invalid.json() == {
        "detail": "Stok tidak boleh kurang dari 0 atau melebihi stok total."
    }
    assert client.get(f"/api/alat/{alat['id']}").json()["stok_total"] == 4


def test_get_and_update_unknown_alat_404(client):
    get_response = client.get("/api/alat/9999")
    assert get_response.status_code == 404
    assert get_response.json() == {"detail": "Alat tidak ditemukan."}
    put_response = client.put(
        "/api/alat/9999",
        json={"nama": "Valid", "kategori": "X", "stok_total": 1},
    )
    assert put_response.status_code == 404
    assert put_response.json() == {"detail": "Alat tidak ditemukan."}


def test_delete_alat_204_404_409(client):
    alat = create_tool(client)
    loan = client.post("/api/peminjaman", json=sample_loan(alat_id=alat["id"]))
    assert loan.status_code == 201

    in_use = client.delete(f"/api/alat/{alat['id']}")
    assert in_use.status_code == 409
    assert in_use.json() == {
        "detail": "Alat tidak dapat dihapus karena masih digunakan dalam peminjaman."
    }

    unused = create_tool(client, nama="Alat Bebas")
    deleted = client.delete(f"/api/alat/{unused['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/api/alat/{unused['id']}").status_code == 404
    assert client.delete(f"/api/alat/{unused['id']}").status_code == 404


def test_create_loan_success_and_stock_reduction(client):
    before = client.get("/api/alat/1").json()["stok_tersedia"]
    response = client.post("/api/peminjaman", json=sample_loan(jumlah=2))
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "menunggu"
    assert len(data["token"]) == 32
    assert all(ch in "0123456789abcdef" for ch in data["token"])
    created = datetime.fromisoformat(data["created_at"])
    assert created.tzinfo is not None
    assert created.utcoffset() is not None
    assert created.utcoffset().total_seconds() == 0
    assert data["tanggal"] == date.today().isoformat()
    assert client.get("/api/alat/1").json()["stok_tersedia"] == before - 2


def test_loan_unknown_tool_404_and_too_many_409(client):
    unknown = client.post("/api/peminjaman", json=sample_loan(alat_id=999))
    assert unknown.status_code == 404
    assert unknown.json() == {"detail": "Alat tidak ditemukan."}

    too_many = client.post("/api/peminjaman", json=sample_loan(alat_id=1, jumlah=11))
    assert too_many.status_code == 409
    assert too_many.json() == {"detail": "Stok alat tidak mencukupi."}
    assert client.get("/api/alat/1").json()["stok_tersedia"] == 10
    assert client.get("/api/peminjaman").json() == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"nim": "123"},
        {"nim": "12345678901"},
        {"nim": "123456789a"},
        {"nama": "ab"},
        {"ruang_lab": "LAB_D"},
        {"tanggal": "2000-01-01"},
        {"tanggal": "2026-13-40"},
        {"tanggal": "23-12-2026"},
        {"jam_ke": 0},
        {"jam_ke": 9},
        {"alat_id": 0},
        {"jumlah": 0},
        {"keperluan": "ab"},
    ],
)
def test_create_loan_validation_422(client, overrides):
    response = client.post("/api/peminjaman", json=sample_loan(**overrides))
    assert response.status_code == 422
    assert client.get("/api/peminjaman").json() == []


def test_loan_list_newest_first_and_get_by_id(client):
    first = client.post("/api/peminjaman", json=sample_loan()).json()
    second = client.post("/api/peminjaman", json=sample_loan(nama="Siti Aminah")).json()
    listed = client.get("/api/peminjaman")
    assert listed.status_code == 200
    ids = [item["id"] for item in listed.json()]
    assert ids == [second["id"], first["id"]]
    fetched = client.get(f"/api/peminjaman/{first['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == first["id"]
    missing = client.get("/api/peminjaman/9999")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Peminjaman tidak ditemukan."}


def test_status_transitions_approve_reject_return(client):
    loan = client.post("/api/peminjaman", json=sample_loan(jumlah=2)).json()
    assert client.get("/api/alat/1").json()["stok_tersedia"] == 8

    approved = client.patch(
        f"/api/peminjaman/{loan['id']}/status", json={"status": "disetujui"}
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "disetujui"
    assert client.get("/api/alat/1").json()["stok_tersedia"] == 8

    returned = client.patch(
        f"/api/peminjaman/{loan['id']}/status", json={"status": "dikembalikan"}
    )
    assert returned.status_code == 200
    assert returned.json()["status"] == "dikembalikan"
    assert client.get("/api/alat/1").json()["stok_tersedia"] == 10

    again = client.patch(
        f"/api/peminjaman/{loan['id']}/status", json={"status": "dikembalikan"}
    )
    assert again.status_code == 409
    assert again.json() == {"detail": "Perubahan status peminjaman tidak diizinkan."}
    assert client.get("/api/alat/1").json()["stok_tersedia"] == 10

    rejected_loan = client.post("/api/peminjaman", json=sample_loan(jumlah=1)).json()
    assert client.get("/api/alat/1").json()["stok_tersedia"] == 9
    rejected = client.patch(
        f"/api/peminjaman/{rejected_loan['id']}/status", json={"status": "ditolak"}
    )
    assert rejected.status_code == 200
    assert client.get("/api/alat/1").json()["stok_tersedia"] == 10
    second_reject = client.patch(
        f"/api/peminjaman/{rejected_loan['id']}/status", json={"status": "ditolak"}
    )
    assert second_reject.status_code == 409


@pytest.mark.parametrize("invalid_status", ["dibatalkan", "selesai", "", "MENUNGGU"])
def test_patch_unknown_status_is_422(client, invalid_status):
    loan = client.post("/api/peminjaman", json=sample_loan()).json()
    response = client.patch(
        f"/api/peminjaman/{loan['id']}/status", json={"status": invalid_status}
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("start_status", "target"),
    [
        (None, "dikembalikan"),
        (None, "menunggu"),
        ("disetujui", "ditolak"),
        ("disetujui", "disetujui"),
        ("ditolak", "disetujui"),
        ("ditolak", "menunggu"),
    ],
)
def test_patch_invalid_transition_is_409(client, start_status, target):
    loan = client.post("/api/peminjaman", json=sample_loan()).json()
    if start_status:
        first = client.patch(
            f"/api/peminjaman/{loan['id']}/status", json={"status": start_status}
        )
        assert first.status_code == 200
    response = client.patch(
        f"/api/peminjaman/{loan['id']}/status", json={"status": target}
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Perubahan status peminjaman tidak diizinkan."}


def test_patch_status_unknown_loan_404(client):
    response = client.patch(
        "/api/peminjaman/999/status", json={"status": "disetujui"}
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Peminjaman tidak ditemukan."}


def test_evaluate_deterministic_scores_and_repeatable(client):
    loan = client.post("/api/peminjaman", json=sample_loan(jumlah=1)).json()
    first = client.post(f"/api/peminjaman/{loan['id']}/evaluate")
    assert first.status_code == 200
    data = first.json()
    assert set(data) == {"grade", "similarity_score", "notes", "source"}
    assert data["source"] == "ai"
    # ratio 0.1, long keperluan (+0.15), no conflict: 0.4 + 0.36 + 0.15 = 0.91
    assert data["similarity_score"] == 0.91
    assert data["grade"] == "A"
    assert "Rasio" in data["notes"]
    assert "Konflik jadwal: tidak" in data["notes"]
    assert "Praktikum pemrograman lanjut" in data["notes"]

    second = client.post(f"/api/peminjaman/{loan['id']}/evaluate")
    assert second.status_code == 200
    assert second.json() == data


def test_evaluate_schedule_conflict_penalty_without_blocking_loan(client):
    monday = next_weekday(0)
    conflict_loan = client.post(
        "/api/peminjaman",
        json=sample_loan(
            tanggal=monday,
            ruang_lab="LAB_A",
            jam_ke=1,
            jumlah=1,
            keperluan="Tugas singkat",
        ),
    )
    assert conflict_loan.status_code == 201
    loan = conflict_loan.json()
    # ratio 0.1 -> 0.76; short keperluan; conflict -0.25 => 0.51 (D)
    data = client.post(f"/api/peminjaman/{loan['id']}/evaluate").json()
    assert data["similarity_score"] == 0.51
    assert data["grade"] == "D"
    assert data["source"] == "ai"
    assert "Konflik jadwal: ya" in data["notes"]


def test_evaluate_unknown_loan_404(client):
    response = client.post("/api/peminjaman/999/evaluate")
    assert response.status_code == 404
    assert response.json() == {"detail": "Peminjaman tidak ditemukan."}


def test_today_and_tomorrow_are_valid_dates(client):
    today = client.post(
        "/api/peminjaman",
        json=sample_loan(tanggal=date.today().isoformat()),
    )
    tomorrow = client.post(
        "/api/peminjaman",
        json=sample_loan(tanggal=(date.today() + timedelta(days=1)).isoformat()),
    )
    assert today.status_code == 201
    assert tomorrow.status_code == 201
