"""Pydantic request and response schemas for the REST API."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

StatusLiteral = Literal["menunggu", "disetujui", "ditolak", "dikembalikan"]
RuangLabLiteral = Literal["LAB_A", "LAB_B", "LAB_C"]


class AlatInput(BaseModel):
    """Payload for creating or updating a tool."""

    nama: str = Field(min_length=3)
    kategori: str = Field(min_length=1)
    stok_total: int = Field(ge=0)
    deskripsi: str = ""


class Alat(AlatInput):
    """Tool record returned by the API."""

    id: int
    stok_tersedia: int = Field(ge=0)


class LoanInput(BaseModel):
    """Payload for creating a loan."""

    nim: str = Field(pattern=r"^\d{10}$")
    nama: str = Field(min_length=3)
    ruang_lab: RuangLabLiteral
    tanggal: str
    jam_ke: int = Field(ge=1, le=8)
    alat_id: int = Field(ge=1)
    jumlah: int = Field(ge=1)
    keperluan: str = Field(min_length=3)

    @field_validator("tanggal")
    @classmethod
    def validate_tanggal(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("tanggal must use YYYY-MM-DD format") from exc
        if parsed < date.today():
            raise ValueError("tanggal cannot be in the past")
        return value


class Peminjaman(LoanInput):
    """Loan record returned by the API."""

    id: int
    status: StatusLiteral
    token: str = Field(pattern=r"^[0-9a-f]{32}$")
    created_at: str


class StatusUpdate(BaseModel):
    """Payload for changing a loan status."""

    status: StatusLiteral


class LogSummary(BaseModel):
    """Aggregated activity report from the in-memory tracker."""

    total_requests: int
    by_status: dict[str, int]
    endpoints_by_status: dict[str, list[str]]
    unique_ips: int
