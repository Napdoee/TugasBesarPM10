"""Configuration tests."""

from __future__ import annotations

from pathlib import Path

from backend import config
from backend.config import ROOT_DIR, load_settings


def test_load_settings_reads_environment(monkeypatch, tmp_path):
    db_file = tmp_path / "custom.db"
    monkeypatch.setenv("APP_HOST", "0.0.0.0")
    monkeypatch.setenv("APP_PORT", "9123")
    monkeypatch.setenv("LAB_DB_PATH", str(db_file))
    monkeypatch.setenv("SECRET_TOKEN", "rahasia-uji-coba")

    settings = load_settings()

    assert settings.app_host == "0.0.0.0"
    assert settings.app_port == 9123
    assert settings.lab_db_path == db_file
    assert settings.secret_token == "rahasia-uji-coba"
    assert settings.APP_HOST == "0.0.0.0"
    assert settings.APP_PORT == 9123
    assert settings.LAB_DB_PATH == db_file
    assert "rahasia-uji-coba" not in repr(settings)
    assert "rahasia-uji-coba" not in str(settings)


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
