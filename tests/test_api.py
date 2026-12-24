"""REST API tests covering success paths, validation, auth, and error mapping."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from tests.helpers import (
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    bearer,
    login_token,
    next_weekday,
    sample_loan,
)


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


def create_class_account(
    client,
    headers,
    *,
    username="ti2a",
    password="rahasia1",
    nama_kelas="TI-2A",
):
    response = client.post(
        "/api/akun",
        json={"username": username, "password": password, "nama_kelas": nama_kelas},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def admin_headers(client):
    return bearer(login_token(client, ADMIN_USERNAME, ADMIN_PASSWORD))


# ------------------------------------------------------------------ basics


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


def test_root_is_api_index_only(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Lab Management API"
    assert data["docs"] == "/docs"
    assert data["health"] == "/health"


# ------------------------------------------------------------------ alat


def test_list_alat_returns_seed_with_images(client):
    response = client.get("/api/alat")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 6
    assert data[0]["nama"] == "Laptop ASUS VivoBook 14"
    assert data[0]["stok_tersedia"] == 10
    assert data[0]["gambar_url"] == "/images/laptop.svg"
    assert set(data[0]) == {
        "id",
        "nama",
        "kategori",
        "stok_total",
        "stok_tersedia",
        "deskripsi",
        "gambar_url",
    }
    assert all(item["gambar_url"] for item in data)


def test_create_alat_and_default_deskripsi_and_image(client):
    response = client.post(
        "/api/alat",
        json={"nama": "Kamera A", "kategori": "Kamera", "stok_total": 4},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["id"] > 0
    assert data["stok_tersedia"] == 4
    assert data["deskripsi"] == ""
    assert data["gambar_url"] == "/images/placeholder.svg"
    assert client.get(f"/api/alat/{data['id']}").status_code == 200


def test_alat_image_normalization_and_update_preservation(client):
    normalized = create_tool(
        client, nama="Laptop Gambar", kategori="Laptop", gambar_url="images/laptop.svg"
    )
    assert normalized["gambar_url"] == "/images/laptop.svg"

    blank = create_tool(client, nama="Alat Placeholder", gambar_url="   ")
    assert blank["gambar_url"] == "/images/placeholder.svg"

    invalid = create_tool(
        client, nama="Alat URL Aneh", gambar_url="javascript:alert(1)"
    )
    assert invalid["gambar_url"] == "/images/placeholder.svg"

    external = create_tool(
        client, nama="Alat URL Luar", gambar_url="https://example.com/alat.png"
    )
    assert external["gambar_url"] == "https://example.com/alat.png"

    preserved = client.put(
        f"/api/alat/{normalized['id']}",
        json={
            "nama": "Laptop Gambar Diubah",
            "kategori": "Laptop",
            "stok_total": 5,
            "deskripsi": "Tetap bergambar.",
            "gambar_url": "",
        },
    )
    assert preserved.status_code == 200
    assert preserved.json()["gambar_url"] == "/images/laptop.svg"

    replaced = client.put(
        f"/api/alat/{normalized['id']}",
        json={
            "nama": "Laptop Gambar Diubah",
            "kategori": "Laptop",
            "stok_total": 5,
            "gambar_url": "/images/pc.svg",
        },
    )
    assert replaced.status_code == 200
    assert replaced.json()["gambar_url"] == "/images/pc.svg"

    reset = client.put(
        f"/api/alat/{normalized['id']}",
        json={
            "nama": "Laptop Gambar Diubah",
            "kategori": "Laptop",
            "stok_total": 5,
            "gambar_url": "bukan-url",
        },
    )
    assert reset.status_code == 200
    assert reset.json()["gambar_url"] == "/images/placeholder.svg"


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
    alat = create_tool(
        client, stok_total=5, gambar_url="/images/laptop.svg"
    )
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
    assert body["gambar_url"] == "/images/laptop.svg"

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


# ------------------------------------------------------------- peminjaman


def test_create_loan_success_and_stock_reduction(client):
    before = client.get("/api/alat/1").json()["stok_tersedia"]
    response = client.post("/api/peminjaman", json=sample_loan(jumlah=2))
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "menunggu"
    assert data["akun_id"] is None
    assert data["nama_kelas"] == ""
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


def test_loan_response_allows_historical_past_tanggal(client, service):
    created = client.post("/api/peminjaman", json=sample_loan()).json()
    past_date = (date.today() - timedelta(days=2)).isoformat()
    repo = service._repository
    with repo._database.transaction() as conn:
        repo._execute(
            conn,
            "UPDATE peminjaman SET tanggal = ? WHERE id = ?",
            (past_date, created["id"]),
        )
    listed = client.get("/api/peminjaman")
    assert listed.status_code == 200
    assert listed.json()[0]["tanggal"] == past_date
    single = client.get(f"/api/peminjaman/{created['id']}")
    assert single.status_code == 200
    assert single.json()["tanggal"] == past_date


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


# ------------------------------------------------------------- auth & akun


def test_api_requires_authentication(anon_client):
    for method, path in [
        ("get", "/api/alat"),
        ("get", "/api/alat/1"),
        ("post", "/api/alat"),
        ("get", "/api/peminjaman"),
        ("post", "/api/peminjaman"),
        ("get", "/api/umpan-balik"),
        ("post", "/api/umpan-balik"),
        ("get", "/api/akun"),
        ("get", "/api/logs/summary"),
        ("get", "/api/auth/me"),
    ]:
        response = getattr(anon_client, method)(path)
        assert response.status_code == 401, f"{method} {path}"
        assert response.json() == {"detail": "Token autentikasi diperlukan."}

    bad = anon_client.get("/api/alat", headers=bearer("token-palsu"))
    assert bad.status_code == 401
    assert bad.json() == {"detail": "Sesi tidak valid atau sudah berakhir."}

    malformed = anon_client.get("/api/alat", headers={"Authorization": "Basic abc"})
    assert malformed.status_code == 401


def test_login_admin_me_and_wrong_password(anon_client):
    wrong = anon_client.post(
        "/api/auth/login", json={"username": ADMIN_USERNAME, "password": "salah"}
    )
    assert wrong.status_code == 401
    assert wrong.json() == {"detail": "Username atau password salah."}

    unknown = anon_client.post(
        "/api/auth/login", json={"username": "tidak-ada", "password": ADMIN_PASSWORD}
    )
    assert unknown.status_code == 401

    token = login_token(anon_client, ADMIN_USERNAME, ADMIN_PASSWORD)
    me = anon_client.get("/api/auth/me", headers=bearer(token))
    assert me.status_code == 200
    user = me.json()
    assert user == {
        "id": 1,
        "username": ADMIN_USERNAME,
        "role": "admin",
        "nama_kelas": "",
        "created_at": user["created_at"],
    }
    assert "password_hash" not in user


def test_admin_account_lifecycle_and_validation(anon_client):
    headers = admin_headers(anon_client)

    initial = anon_client.get("/api/akun", headers=headers)
    assert initial.status_code == 200
    assert [item["username"] for item in initial.json()] == [ADMIN_USERNAME]

    created = create_class_account(
        anon_client, headers, username="kelas_ti2a", password="rahasia1", nama_kelas="TI-2A"
    )
    assert created["role"] == "kelas"
    assert created["nama_kelas"] == "TI-2A"
    assert "password_hash" not in created

    listed = anon_client.get("/api/akun", headers=headers).json()
    assert [(item["username"], item["role"]) for item in listed] == [
        (ADMIN_USERNAME, "admin"),
        ("kelas_ti2a", "kelas"),
    ]

    dup_username = anon_client.post(
        "/api/akun",
        json={"username": "kelas_ti2a", "password": "rahasia1", "nama_kelas": "TI-2B"},
        headers=headers,
    )
    assert dup_username.status_code == 409
    assert dup_username.json() == {
        "detail": "Username atau akun kelas tersebut sudah terdaftar."
    }

    dup_class = anon_client.post(
        "/api/akun",
        json={"username": "kelas_lain", "password": "rahasia1", "nama_kelas": "ti-2a"},
        headers=headers,
    )
    assert dup_class.status_code == 409

    bad_username = anon_client.post(
        "/api/akun",
        json={"username": "ab", "password": "rahasia1", "nama_kelas": "TI-3A"},
        headers=headers,
    )
    assert bad_username.status_code == 422

    short_password = anon_client.post(
        "/api/akun",
        json={"username": "kelas_pendek", "password": "123", "nama_kelas": "TI-3A"},
        headers=headers,
    )
    assert short_password.status_code == 422

    login_old = anon_client.post(
        "/api/auth/login", json={"username": "kelas_ti2a", "password": "rahasia1"}
    )
    assert login_old.status_code == 200
    assert login_old.json()["user"]["role"] == "kelas"

    reset = anon_client.patch(
        f"/api/akun/{created['id']}/password",
        json={"password": "passwordbaru"},
        headers=headers,
    )
    assert reset.status_code == 200
    assert reset.json()["username"] == "kelas_ti2a"

    old_login = anon_client.post(
        "/api/auth/login", json={"username": "kelas_ti2a", "password": "rahasia1"}
    )
    assert old_login.status_code == 401
    assert (
        anon_client.post(
            "/api/auth/login",
            json={"username": "kelas_ti2a", "password": "passwordbaru"},
        ).status_code
        == 200
    )

    reset_short = anon_client.patch(
        f"/api/akun/{created['id']}/password",
        json={"password": "123"},
        headers=headers,
    )
    assert reset_short.status_code == 422

    admin_protect = anon_client.delete("/api/akun/1", headers=headers)
    assert admin_protect.status_code == 422
    assert admin_protect.json() == {"detail": "Akun admin tidak dapat dihapus."}
    admin_reset = anon_client.patch(
        "/api/akun/1/password", json={"password": "passwordbaru"}, headers=headers
    )
    assert admin_reset.status_code == 422

    missing_reset = anon_client.patch(
        "/api/akun/999/password", json={"password": "passwordbaru"}, headers=headers
    )
    assert missing_reset.status_code == 404
    missing_delete = anon_client.delete("/api/akun/999", headers=headers)
    assert missing_delete.status_code == 404

    deleted = anon_client.delete(f"/api/akun/{created['id']}", headers=headers)
    assert deleted.status_code == 204
    assert (
        anon_client.post(
            "/api/auth/login",
            json={"username": "kelas_ti2a", "password": "passwordbaru"},
        ).status_code
        == 401
    )


def test_class_account_permissions_and_own_loan_isolation(anon_client):
    admin = admin_headers(anon_client)
    class_a = create_class_account(
        anon_client, admin, username="ti2a", password="rahasia1", nama_kelas="TI-2A"
    )
    create_class_account(
        anon_client, admin, username="ti2b", password="rahasia1", nama_kelas="TI-2B"
    )
    token_a = login_token(anon_client, "ti2a", "rahasia1")
    token_b = login_token(anon_client, "ti2b", "rahasia1")
    as_a = bearer(token_a)
    as_b = bearer(token_b)

    me = anon_client.get("/api/auth/me", headers=as_a)
    assert me.status_code == 200
    assert me.json()["role"] == "kelas"
    assert me.json()["nama_kelas"] == "TI-2A"

    assert anon_client.get("/api/alat", headers=as_a).status_code == 200
    assert anon_client.get("/api/alat/1", headers=as_a).status_code == 200

    forbidden_calls = [
        anon_client.post(
            "/api/alat",
            json={"nama": "Alat Kelas", "kategori": "X", "stok_total": 1},
            headers=as_a,
        ),
        anon_client.put(
            "/api/alat/1",
            json={"nama": "Nama Baru", "kategori": "X", "stok_total": 1},
            headers=as_a,
        ),
        anon_client.delete("/api/alat/1", headers=as_a),
        anon_client.get("/api/akun", headers=as_a),
        anon_client.post(
            "/api/akun",
            json={"username": "baru", "password": "rahasia1", "nama_kelas": "TI-9Z"},
            headers=as_a,
        ),
        anon_client.get("/api/peminjaman", headers=as_a),
        anon_client.get("/api/umpan-balik", headers=as_a),
        anon_client.get("/api/logs/summary", headers=as_a),
    ]
    for response in forbidden_calls:
        assert response.status_code == 403, response.text
        assert response.json() == {
            "detail": "Akses ditolak. Fitur ini hanya untuk admin."
        }

    assert anon_client.get("/api/peminjaman/saya", headers=as_a).json() == []

    created = anon_client.post(
        "/api/peminjaman", json=sample_loan(jumlah=1), headers=as_a
    )
    assert created.status_code == 201
    loan_a = created.json()
    assert loan_a["akun_id"] == class_a["id"]
    assert loan_a["nama_kelas"] == "TI-2A"

    admin_loan = anon_client.post(
        "/api/peminjaman", json=sample_loan(nama="Admin Loan"), headers=admin
    ).json()
    assert admin_loan["akun_id"] is None

    own_list = anon_client.get("/api/peminjaman/saya", headers=as_a)
    assert own_list.status_code == 200
    assert [item["id"] for item in own_list.json()] == [loan_a["id"]]
    assert anon_client.get("/api/peminjaman/saya", headers=as_b).json() == []
    assert anon_client.get("/api/peminjaman/saya", headers=admin).status_code == 200
    assert len(anon_client.get("/api/peminjaman/saya", headers=admin).json()) == 0

    assert anon_client.get(f"/api/peminjaman/{loan_a['id']}", headers=as_a).status_code == 200
    other_get = anon_client.get(f"/api/peminjaman/{loan_a['id']}", headers=as_b)
    assert other_get.status_code == 403
    assert other_get.json() == {"detail": "Anda hanya dapat melihat peminjaman milik akun ini."}
    admin_get = anon_client.get(
        f"/api/peminjaman/{admin_loan['id']}", headers=as_b
    )
    assert admin_get.status_code == 403
    assert anon_client.get(f"/api/peminjaman/{loan_a['id']}", headers=admin).status_code == 200

    class_status = anon_client.patch(
        f"/api/peminjaman/{loan_a['id']}/status",
        json={"status": "disetujui"},
        headers=as_a,
    )
    assert class_status.status_code == 403
    class_eval = anon_client.post(
        f"/api/peminjaman/{loan_a['id']}/evaluate", headers=as_a
    )
    assert class_eval.status_code == 403

    feedback = anon_client.post(
        "/api/umpan-balik",
        json={"alat_id": 1, "kondisi": "rusak", "pesan": "Layar berkedip saat dinyalakan."},
        headers=as_a,
    )
    assert feedback.status_code == 201
    feedback_data = feedback.json()
    assert feedback_data["akun_id"] == class_a["id"]
    assert feedback_data["nama_kelas"] == "TI-2A"
    assert feedback_data["alat_nama"] == "Laptop ASUS VivoBook 14"
    assert feedback_data["gambar_url"] == "/images/laptop.svg"
    assert feedback_data["status"] == "baru"

    class_feedback_list = anon_client.get("/api/umpan-balik", headers=as_a)
    assert class_feedback_list.status_code == 403
    class_feedback_patch = anon_client.patch(
        f"/api/umpan-balik/{feedback_data['id']}/status",
        json={"status": "ditangani"},
        headers=as_a,
    )
    assert class_feedback_patch.status_code == 403

    admin_list = anon_client.get("/api/umpan-balik", headers=admin)
    assert admin_list.status_code == 200
    assert [item["id"] for item in admin_list.json()] == [feedback_data["id"]]
    handled = anon_client.patch(
        f"/api/umpan-balik/{feedback_data['id']}/status",
        json={"status": "ditangani"},
        headers=admin,
    )
    assert handled.status_code == 200
    assert handled.json()["status"] == "ditangani"

    admin_loans = anon_client.get("/api/peminjaman", headers=admin).json()
    assert {item["id"] for item in admin_loans} == {loan_a["id"], admin_loan["id"]}


# -------------------------------------------------------------- umpan balik


def test_feedback_flow_and_validation(client):
    assert client.get("/api/umpan-balik").json() == []

    created = client.post(
        "/api/umpan-balik",
        json={"alat_id": 2, "kondisi": "error", "pesan": "Tidak mau boot setelah dipakai."},
    )
    assert created.status_code == 201
    data = created.json()
    assert set(data) == {
        "id",
        "alat_id",
        "alat_nama",
        "gambar_url",
        "akun_id",
        "nama_kelas",
        "kondisi",
        "pesan",
        "status",
        "created_at",
    }
    assert data["akun_id"] is None
    assert data["nama_kelas"] == ""
    assert data["alat_nama"] == "PC Desktop Lab"
    assert data["gambar_url"] == "/images/pc.svg"
    assert data["kondisi"] == "error"
    assert data["status"] == "baru"

    second = client.post(
        "/api/umpan-balik",
        json={"alat_id": 1, "kondisi": "baik", "pesan": "Semua fungsi normal."},
    )
    assert second.status_code == 201

    listed = client.get("/api/umpan-balik")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [
        second.json()["id"],
        data["id"],
    ]

    handled = client.patch(
        f"/api/umpan-balik/{data['id']}/status", json={"status": "ditangani"}
    )
    assert handled.status_code == 200
    assert handled.json()["status"] == "ditangani"
    reopened = client.patch(
        f"/api/umpan-balik/{data['id']}/status", json={"status": "baru"}
    )
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "baru"

    bad_status = client.patch(
        f"/api/umpan-balik/{data['id']}/status", json={"status": "selesai"}
    )
    assert bad_status.status_code == 422
    missing_status = client.patch(
        "/api/umpan-balik/999/status", json={"status": "ditangani"}
    )
    assert missing_status.status_code == 404
    assert missing_status.json() == {"detail": "Umpan balik tidak ditemukan."}

    for payload in [
        {"alat_id": 999, "kondisi": "baik", "pesan": "Alat tidak ada."},
        {"alat_id": 1, "kondisi": "hilang", "pesan": "Kondisi tidak dikenal."},
        {"alat_id": 1, "kondisi": "baik", "pesan": "ab"},
        {"alat_id": 1, "kondisi": "baik"},
        {"alat_id": 1, "pesan": "Tanpa kondisi."},
    ]:
        response = client.post("/api/umpan-balik", json=payload)
        if payload["alat_id"] == 999:
            assert response.status_code == 404
            assert response.json() == {"detail": "Alat tidak ditemukan."}
        else:
            assert response.status_code == 422

    assert client.get("/api/umpan-balik").json()[0]["pesan"] == "Semua fungsi normal."
    assert [
        item["pesan"] for item in client.get("/api/umpan-balik").json()
    ] == ["Semua fungsi normal.", "Tidak mau boot setelah dipakai."]
