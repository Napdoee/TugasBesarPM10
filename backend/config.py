"""Application configuration loaded from the environment and .env."""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent


def _resolve_path(raw: str) -> Path:
    path = Path(raw)
    if path.is_absolute():
        return path
    return ROOT_DIR / path


@dataclass(frozen=True)
class Settings:
    """Resolved runtime settings. The secret is hidden from repr()."""

    app_host: str
    app_port: int
    lab_db_path: Path
    secret_token: str = field(repr=False)

    @property
    def APP_HOST(self) -> str:  # noqa: N802 - contract name
        return self.app_host

    @property
    def APP_PORT(self) -> int:  # noqa: N802 - contract name
        return self.app_port

    @property
    def LAB_DB_PATH(self) -> Path:  # noqa: N802 - contract name
        return self.lab_db_path

    @property
    def SECRET_TOKEN(self) -> str:  # noqa: N802 - contract name
        return self.secret_token


def load_settings() -> Settings:
    """Load .env without overriding existing environment variables."""
    load_dotenv(dotenv_path=ROOT_DIR / ".env", override=False)
    host = os.getenv("APP_HOST", "127.0.0.1")
    try:
        port = int(os.getenv("APP_PORT", "8000"))
    except ValueError:
        port = 8000
    db_path = _resolve_path(os.getenv("LAB_DB_PATH", "backend/data/lab.db"))
    secret = os.getenv("SECRET_TOKEN", "")
    return Settings(app_host=host, app_port=port, lab_db_path=db_path, secret_token=secret)


_INITIAL_SETTINGS = load_settings()
APP_HOST = _INITIAL_SETTINGS.app_host
APP_PORT = _INITIAL_SETTINGS.app_port
LAB_DB_PATH = _INITIAL_SETTINGS.lab_db_path
SECRET_TOKEN = _INITIAL_SETTINGS.secret_token
