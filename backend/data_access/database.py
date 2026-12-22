"""Database connection, transaction helpers, and backend selection."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any, Iterator


class Database:
    """SQLite connection factory with foreign keys enabled."""

    dialect = "sqlite"

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path) if str(path) != ":memory:" else str(path)

    def connect(self) -> sqlite3.Connection:
        if str(self.path) != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.path), timeout=30.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            else:
                conn.execute("COMMIT")


class PostgresDatabase:
    """PostgreSQL connection factory compatible with Supabase."""

    dialect = "postgres"

    def __init__(
        self,
        dsn: str,
        connect_timeout: int = 10,
    ) -> None:
        self._dsn = dsn
        self._connect_timeout = connect_timeout

    def connect(self) -> Any:
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(
            self._dsn,
            row_factory=dict_row,
            prepare_threshold=None,
            connect_timeout=self._connect_timeout,
        )

    @contextmanager
    def connection(self) -> Iterator[Any]:
        conn = self.connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[Any]:
        with self.connection() as conn:
            try:
                yield conn
            except BaseException:
                conn.rollback()
                raise
            else:
                conn.commit()


def create_database(
    database_url: str = "",
    sqlite_path: str | Path = "backend/data/lab.db",
) -> Database | PostgresDatabase:
    """Use PostgreSQL when DATABASE_URL is configured, otherwise SQLite."""
    if database_url and database_url.strip():
        return PostgresDatabase(database_url.strip())
    return Database(sqlite_path)
