"""Configuration tests."""

from __future__ import annotations

from pathlib import Path

from backend import config
from backend.config import ROOT_DIR, load_settings, normalize_database_url
from backend.data_access.database import (
    Database,
    PostgresDatabase,
    create_database,
)


def test_load_settings_reads_environment(monkeypatch, tmp_path):
    db_file = tmp_path / "custom.db"
    monkeypatch.setenv("APP_HOST", "0.0.0.0")
    monkeypatch.setenv("APP_PORT", "9123")
    monkeypatch.setenv("LAB_DB_PATH", str(db_file))
    monkeypatch.setenv("SECRET_TOKEN", "rahasia-uji-coba")
    monkeypatch.setenv("ADMIN_USERNAME", "admin_uji")
    monkeypatch.setenv("ADMIN_PASSWORD", "password-uji-rahasia")

    settings = load_settings()

    assert settings.app_host == "0.0.0.0"
    assert settings.app_port == 9123
    assert settings.lab_db_path == db_file
    assert settings.secret_token == "rahasia-uji-coba"
    assert settings.admin_username == "admin_uji"
    assert settings.admin_password == "password-uji-rahasia"
    assert settings.APP_HOST == "0.0.0.0"
    assert settings.APP_PORT == 9123
    assert settings.LAB_DB_PATH == db_file
    assert settings.ADMIN_USERNAME == "admin_uji"
    assert settings.ADMIN_PASSWORD == "password-uji-rahasia"
    assert "rahasia-uji-coba" not in repr(settings)
    assert "rahasia-uji-coba" not in str(settings)
    assert "password-uji-rahasia" not in repr(settings)
    assert "password-uji-rahasia" not in str(settings)


def test_load_settings_admin_defaults(monkeypatch):
    monkeypatch.delenv("ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    settings = load_settings()
    assert settings.admin_username == "admin"
    assert settings.admin_password == "admin123"


def test_relative_db_path_resolves_from_repository_root(monkeypatch):
    monkeypatch.setenv("LAB_DB_PATH", "backend/data/relatif.db")

    settings = load_settings()

    assert settings.lab_db_path == ROOT_DIR / "backend" / "data" / "relatif.db"
    assert settings.lab_db_path.is_absolute()


def test_config_module_exposes_contract_names():
    assert isinstance(config.APP_HOST, str)
    assert isinstance(config.APP_PORT, int)
    assert isinstance(config.LAB_DB_PATH, Path)
    assert isinstance(config.SECRET_TOKEN, str)
    assert isinstance(config.DATABASE_URL, str)
    assert isinstance(config.ADMIN_USERNAME, str)
    assert isinstance(config.ADMIN_PASSWORD, str)


def test_database_url_loaded_normalized_and_hidden_from_repr(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgres://user:supersecret@db.example.com:5432/postgres?sslmode=require",
    )
    settings = load_settings()
    assert settings.database_url == (
        "postgresql://user:supersecret@db.example.com:5432/postgres?sslmode=require"
    )
    assert settings.DATABASE_URL == settings.database_url
    assert "supersecret" not in repr(settings)
    assert "supersecret" not in str(settings)


def test_normalize_database_url_variants():
    assert normalize_database_url("") == ""
    assert normalize_database_url("  ") == ""
    assert normalize_database_url("postgres://u:p@h:5432/d") == "postgresql://u:p@h:5432/d"
    assert (
        normalize_database_url("postgresql+psycopg://u:p@h:5432/d")
        == "postgresql://u:p@h:5432/d"
    )
    assert (
        normalize_database_url("postgresql+asyncpg://u:p@h:5432/d")
        == "postgresql://u:p@h:5432/d"
    )
    assert (
        normalize_database_url("postgresql://u:p@h:5432/d?sslmode=require")
        == "postgresql://u:p@h:5432/d?sslmode=require"
    )


def test_create_database_prefers_postgres_and_falls_back_to_sqlite(tmp_path):
    pg = create_database("postgresql://u:p@localhost:5432/db", tmp_path / "x.db")
    assert isinstance(pg, PostgresDatabase)
    assert pg.dialect == "postgres"
    assert "u:p" not in repr(pg)

    sqlite_db = create_database("", tmp_path / "x.db")
    assert isinstance(sqlite_db, Database)
    assert sqlite_db.dialect == "sqlite"
