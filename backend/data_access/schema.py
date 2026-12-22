"""Schema, constraints, and seed data for the local SQLite database."""

from __future__ import annotations

import sqlite3

SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS alat (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        kategori TEXT NOT NULL,
        stok_total INTEGER NOT NULL CHECK (stok_total >= 0 AND stok_tersedia BETWEEN 0 AND stok_total),
        stok_tersedia INTEGER NOT NULL,
        deskripsi TEXT NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS peminjaman (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nim TEXT NOT NULL,
        nama TEXT NOT NULL,
        ruang_lab TEXT NOT NULL,
        tanggal TEXT NOT NULL,
        jam_ke INTEGER NOT NULL CHECK (jam_ke BETWEEN 1 AND 8),
        alat_id INTEGER NOT NULL REFERENCES alat(id) ON DELETE RESTRICT,
        jumlah INTEGER NOT NULL CHECK (jumlah >= 1),
        keperluan TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'menunggu'
            CHECK (status IN ('menunggu', 'disetujui', 'ditolak', 'dikembalikan')),
        token TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS jadwal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        matkul TEXT NOT NULL,
        ruang TEXT NOT NULL,
        hari TEXT NOT NULL,
        jam INTEGER NOT NULL
    )
    """,
)

SEED_ALAT = (
    ("Laptop ASUS VivoBook 14", "Laptop", 10, 10, "Laptop untuk praktikum pemrograman."),
    ("PC Desktop Lab", "Komputer", 20, 20, "Komputer desktop untuk praktikum."),
    ("Proyektor Epson EB-X06", "Proyektor", 4, 4, "Proyektor untuk presentasi di kelas."),
    ("Router MikroTik RB750", "Jaringan", 6, 6, "Router untuk praktikum jaringan komputer."),
    ("Arduino Uno R3", "Mikrokontroler", 15, 15, "Board mikrokontroler untuk praktikum."),
    ("Osiloskop Digital", "Elektronik", 3, 3, "Osiloskop untuk praktikum elektronika."),
)

SEED_JADWAL = (
    ("Pemrograman Lanjut", "LAB_A", "Senin", 1),
    ("Basis Data", "LAB_B", "Selasa", 3),
    ("Jaringan Komputer", "LAB_C", "Rabu", 5),
)


def initialize_schema(conn: sqlite3.Connection) -> None:
    """Create tables and seed only tables that are empty."""
    for statement in SCHEMA_STATEMENTS:
        conn.execute(statement)

    alat_count = conn.execute("SELECT COUNT(*) FROM alat").fetchone()[0]
    if alat_count == 0:
        conn.executemany(
            "INSERT INTO alat (nama, kategori, stok_total, stok_tersedia, deskripsi) "
            "VALUES (?, ?, ?, ?, ?)",
            SEED_ALAT,
        )

    jadwal_count = conn.execute("SELECT COUNT(*) FROM jadwal").fetchone()[0]
    if jadwal_count == 0:
        conn.executemany(
            "INSERT INTO jadwal (matkul, ruang, hari, jam) VALUES (?, ?, ?, ?)",
            SEED_JADWAL,
        )
