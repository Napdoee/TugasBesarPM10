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
from tests.helpers import next_weekday, sample_loan

TEST_DSN = os.getenv("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not TEST_DSN, reason="TEST_DATABASE_URL is not set"
)


def _drop_tables() -> None:
    with psycopg.connect(TEST_DSN, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS peminjaman, alat, jadwal CASCADE")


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

    with pg_database.connection() as conn:
        count = conn.execute("SELECT COUNT(*) AS count FROM jadwal").fetchone()["count"]
    assert count == 3

    repository.initialize()
    assert len(repository.list_alat()) == 6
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

    loan = service.create_peminjaman(sample_loan(alat_id=alat["id"], jumlah=2))
    assert loan["status"] == "menunggu"
    assert service.get_alat(alat["id"])["stok_tersedia"] == 1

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
    monkeypatch.setattr(
        dependencies, "AI_LOG_PATH", tmp_path / "logs" / "application.json"
    )
    tracker = dependencies.get_log_tracker()
    tracker.clear()

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "dependencies": {"db": "ok"}}

        alat = client.get("/api/alat")
        assert alat.status_code == 200
        assert len(alat.json()) == 6

        created = client.post("/api/peminjaman", json=sample_loan(jumlah=1))
        assert created.status_code == 201
        loan = created.json()
        assert loan["status"] == "menunggu"

        evaluated = client.post(f"/api/peminjaman/{loan['id']}/evaluate")
        assert evaluated.status_code == 200
        assert evaluated.json()["source"] == "ai"
        assert evaluated.json()["similarity_score"] == 0.91

        approved = client.patch(
            f"/api/peminjaman/{loan['id']}/status", json={"status": "disetujui"}
        )
        assert approved.status_code == 200
        returned = client.patch(
            f"/api/peminjaman/{loan['id']}/status", json={"status": "dikembalikan"}
        )
        assert returned.status_code == 200
        assert client.get("/api/alat/1").json()["stok_tersedia"] == 10

        summary = client.get("/api/logs/summary")
        assert summary.status_code == 200
        assert summary.json()["total_requests"] >= 7
