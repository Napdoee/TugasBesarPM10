"""PostgreSQL integration tests (run when TEST_DATABASE_URL is set)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
from threading import Barrier

from fastapi.testclient import TestClient
import psycopg
import pytest

from backend import dependencies
from backend.ai_evaluator.mock import MockAIEvaluator
from backend.business_logic.service import LabServiceImpl
from backend.data_access.database import PostgresDatabase
from backend.data_access.repository import LabRepository
from backend.exceptions import (
    InsufficientStockError,
    InvalidStatusError,
    ToolInUseError,
    ToolNotFoundError,
)
from backend.main import app
from tests.helpers import (
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    bearer,
    login_token,
    next_weekday,
    sample_loan,
)

TEST_DSN = os.getenv("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not TEST_DSN, reason="TEST_DATABASE_URL is not set"
)


def _drop_tables() -> None:
    with psycopg.connect(TEST_DSN, autocommit=True) as conn:
        conn.execute(
            "DROP TABLE IF EXISTS umpan_balik, peminjaman, akun, alat, jadwal CASCADE"
        )


@pytest.fixture
def pg_database():
    _drop_tables()
    database = PostgresDatabase(TEST_DSN)
    yield database
    _drop_tables()


def _make_service(database: PostgresDatabase) -> LabServiceImpl:
    repository = LabRepository(database)
    repository.initialize()
    return LabServiceImpl(repository=repository, evaluator=MockAIEvaluator())


def test_postgres_schema_seed_ping_and_idempotent_initialize(pg_database):
    assert pg_database.dialect == "postgres"
    repository = LabRepository(pg_database)
    repository.initialize()
    assert repository.ping() is True

    alat = repository.list_alat()
    assert len(alat) == 6
    assert alat[0]["nama"] == "Laptop ASUS VivoBook 14"
    assert alat[0]["stok_tersedia"] == 10
    assert alat[0]["gambar_url"] == "/images/laptop.svg"
    assert [item["username"] for item in repository.list_akun()] == [ADMIN_USERNAME]

    with pg_database.connection() as conn:
        count = conn.execute("SELECT COUNT(*) AS count FROM jadwal").fetchone()["count"]
    assert count == 3

    repository.initialize()
    assert len(repository.list_alat()) == 6
    assert len(repository.list_akun()) == 1
    with pg_database.connection() as conn:
        count = conn.execute("SELECT COUNT(*) AS count FROM jadwal").fetchone()["count"]
    assert count == 3


def test_postgres_constraints_and_foreign_key(pg_database):
    _make_service(pg_database)
    with pg_database.connection() as conn:
        with pytest.raises(psycopg.IntegrityError):
            conn.execute(
                "INSERT INTO alat (nama, kategori, stok_total, stok_tersedia, deskripsi) "
                "VALUES ('Rusak', 'X', 2, 3, '')"
            )
        conn.rollback()
        conn.execute(
            "INSERT INTO peminjaman (nim, nama, ruang_lab, tanggal, jam_ke, alat_id, "
            "jumlah, keperluan, status, token, created_at) "
            "VALUES ('2410000001', 'Budi', 'LAB_A', '2026-12-23', 2, 1, 1, "
            "'Tugas', 'menunggu', 'tok-pg', '2026-12-23T00:00:00+00:00')"
        )
        conn.commit()
        with pytest.raises(psycopg.IntegrityError):
            conn.execute("DELETE FROM alat WHERE id = 1")
        conn.rollback()
    with pytest.raises(ToolInUseError):
        LabRepository(pg_database).delete_alat(1)


def test_postgres_service_crud_transitions_and_evaluate(pg_database):
    service = _make_service(pg_database)
    alat = service.create_alat(
        {"nama": "Kamera PG", "kategori": "Kamera", "stok_total": 3, "deskripsi": ""}
    )
    assert service.get_alat(alat["id"])["stok_tersedia"] == 3
    assert service.get_alat(alat["id"])["gambar_url"] == "/images/placeholder.svg"

    loan = service.create_peminjaman(sample_loan(alat_id=alat["id"], jumlah=2))
    assert loan["status"] == "menunggu"
    assert service.get_alat(alat["id"])["stok_tersedia"] == 1

    feedback = service.create_umpan_balik(
        alat["id"], {"kondisi": "rusak", "pesan": "Lensa tergores."}
    )
    assert feedback["status"] == "baru"
    assert feedback["alat_nama"] == "Kamera PG"
    listed_feedback = service.list_umpan_balik()
    assert [item["id"] for item in listed_feedback] == [feedback["id"]]
    handled = service.change_umpan_balik_status(feedback["id"], "ditangani")
    assert handled["status"] == "ditangani"

    approved = service.change_status(loan["id"], "disetujui")
    assert approved["status"] == "disetujui"
    assert service.get_alat(alat["id"])["stok_tersedia"] == 1

    returned = service.change_status(loan["id"], "dikembalikan")
    assert returned["status"] == "dikembalikan"
    assert service.get_alat(alat["id"])["stok_tersedia"] == 3
    with pytest.raises(InvalidStatusError):
        service.change_status(loan["id"], "dikembalikan")
    assert service.get_alat(alat["id"])["stok_tersedia"] == 3

    special = service.create_peminjaman(
        sample_loan(
            tanggal=next_weekday(0),
            ruang_lab="LAB_A",
            jam_ke=1,
            jumlah=1,
            keperluan="Tugas singkat",
        )
    )
    summary = service.evaluate(special["id"])
    assert summary["source"] == "ai"
    assert summary["similarity_score"] == 0.51
    assert summary["grade"] == "D"
    assert "Konflik jadwal: ya" in summary["notes"]

    with pytest.raises(ToolInUseError):
        service.delete_alat(alat["id"])

    disposable = service.create_alat(
        {"nama": "Mouse PG", "kategori": "Aksesori", "stok_total": 2, "deskripsi": ""}
    )
    service.delete_alat(disposable["id"])
    with pytest.raises(ToolNotFoundError):
        service.get_alat(disposable["id"])


def test_postgres_atomic_last_item_and_double_return(pg_database):
    service = _make_service(pg_database)
    alat = service.create_alat(
        {"nama": "Item Terakhir PG", "kategori": "Uji", "stok_total": 1, "deskripsi": ""}
    )
    workers = 6
    barrier = Barrier(workers)

    def attempt(index: int):
        barrier.wait()
        try:
            loan = service.create_peminjaman(
                sample_loan(
                    nim=f"24100000{index:02d}",
                    nama=f"Mahasiswa {index}",
                    alat_id=alat["id"],
                    jumlah=1,
                )
            )
            return ("ok", loan)
        except InsufficientStockError:
            return ("stock", None)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        outcomes = list(pool.map(attempt, range(workers)))
    successes = [item for item in outcomes if item[0] == "ok"]
    assert len(successes) == 1
    assert service.get_alat(alat["id"])["stok_tersedia"] == 0

    loan = successes[0][1]
    service.change_status(loan["id"], "disetujui")
    barrier2 = Barrier(2)

    def do_return(_: int) -> str:
        barrier2.wait()
        try:
            service.change_status(loan["id"], "dikembalikan")
            return "ok"
        except InvalidStatusError:
            return "invalid"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(do_return, range(2)))
    assert sorted(results) == ["invalid", "ok"]
    assert service.get_alat(alat["id"])["stok_tersedia"] == 1


def test_postgres_api_end_to_end(pg_database, monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", TEST_DSN)
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path / "unused.db"))
    monkeypatch.setenv("SECRET_TOKEN", "test-pg-secret")
    monkeypatch.setenv("ADMIN_USERNAME", ADMIN_USERNAME)
    monkeypatch.setenv("ADMIN_PASSWORD", ADMIN_PASSWORD)
    monkeypatch.setattr(
        dependencies, "AI_LOG_PATH", tmp_path / "logs" / "application.json"
    )
    tracker = dependencies.get_log_tracker()
    tracker.clear()

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "dependencies": {"db": "ok"}}

        admin_token = login_token(client, ADMIN_USERNAME, ADMIN_PASSWORD)
        admin = bearer(admin_token)

        alat = client.get("/api/alat", headers=admin)
        assert alat.status_code == 200
        assert len(alat.json()) == 6
        assert alat.json()[0]["gambar_url"] == "/images/laptop.svg"

        akun = client.post(
            "/api/akun",
            json={"username": "ti2a", "password": "rahasia1", "nama_kelas": "TI-2A"},
            headers=admin,
        )
        assert akun.status_code == 201
        akun_id = akun.json()["id"]

        class_token = login_token(client, "ti2a", "rahasia1")
        class_headers = bearer(class_token)

        created = client.post(
            "/api/peminjaman", json=sample_loan(jumlah=1), headers=class_headers
        )
        assert created.status_code == 201
        loan = created.json()
        assert loan["status"] == "menunggu"
        assert loan["akun_id"] == akun_id
        assert loan["nama_kelas"] == "TI-2A"

        own = client.get("/api/peminjaman/saya", headers=class_headers)
        assert own.status_code == 200
        assert [item["id"] for item in own.json()] == [loan["id"]]

        forbidden = client.get("/api/peminjaman", headers=class_headers)
        assert forbidden.status_code == 403

        feedback = client.post(
            "/api/umpan-balik",
            json={
                "alat_id": loan["alat_id"],
                "kondisi": "error",
                "pesan": "Perangkat mati saat dipakai.",
            },
            headers=class_headers,
        )
        assert feedback.status_code == 201
        feedback_data = feedback.json()
        assert feedback_data["akun_id"] == akun_id
        assert feedback_data["gambar_url"] == "/images/laptop.svg"

        evaluated = client.post(
            f"/api/peminjaman/{loan['id']}/evaluate", headers=admin
        )
        assert evaluated.status_code == 200
        assert evaluated.json()["source"] == "ai"
        assert evaluated.json()["similarity_score"] == 0.91

        approved = client.patch(
            f"/api/peminjaman/{loan['id']}/status",
            json={"status": "disetujui"},
            headers=admin,
        )
        assert approved.status_code == 200
        returned = client.patch(
            f"/api/peminjaman/{loan['id']}/status",
            json={"status": "dikembalikan"},
            headers=admin,
        )
        assert returned.status_code == 200
        assert client.get("/api/alat/1", headers=admin).json()["stok_tersedia"] == 10

        feedback_list = client.get("/api/umpan-balik", headers=admin)
        assert feedback_list.status_code == 200
        assert [item["id"] for item in feedback_list.json()] == [feedback_data["id"]]
        handled = client.patch(
            f"/api/umpan-balik/{feedback_data['id']}/status",
            json={"status": "ditangani"},
            headers=admin,
        )
        assert handled.status_code == 200
        assert handled.json()["status"] == "ditangani"

        summary = client.get("/api/logs/summary", headers=admin)
        assert summary.status_code == 200
        assert summary.json()["total_requests"] >= 7
