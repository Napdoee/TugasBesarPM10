"""Pydantic request and response schemas for the REST API."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

StatusLiteral = Literal["menunggu", "disetujui", "ditolak", "dikembalikan"]
RuangLabLiteral = Literal["LAB_A", "LAB_B", "LAB_C"]
RoleLiteral = Literal["admin", "kelas"]
KondisiLiteral = Literal["baik", "rusak", "error"]
FeedbackStatusLiteral = Literal["baru", "ditangani"]

DEFAULT_GAMBAR_URL = "/images/placeholder.svg"


class AlatInput(BaseModel):
    """Payload for creating or updating a tool."""

    nama: str = Field(min_length=3)
    kategori: str = Field(min_length=1)
    stok_total: int = Field(ge=0)
    deskripsi: str = ""
    gambar_url: str | None = None


class Alat(BaseModel):
    """Tool record returned by the API."""

    id: int
    nama: str = Field(min_length=3)
    kategori: str = Field(min_length=1)
    stok_total: int = Field(ge=0)
    stok_tersedia: int = Field(ge=0)
    deskripsi: str = ""
    gambar_url: str = DEFAULT_GAMBAR_URL


class LoanBase(BaseModel):
    """Shared fields for loan requests and responses."""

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
    def validate_tanggal_format(cls, value: str) -> str:
        try:
            date.fromisoformat(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("tanggal must use YYYY-MM-DD format") from exc
        return value


class LoanInput(LoanBase):
    """Payload for creating a loan."""

    @field_validator("tanggal")
    @classmethod
    def validate_tanggal_not_past(cls, value: str) -> str:
        if date.fromisoformat(value) < date.today():
            raise ValueError("tanggal cannot be in the past")
        return value


class Peminjaman(LoanBase):
    """Loan record returned by the API."""

    id: int
    akun_id: int | None = None
    nama_kelas: str = ""
    status: StatusLiteral
    token: str = Field(pattern=r"^[0-9a-f]{32}$")
    created_at: str


class StatusUpdate(BaseModel):
    """Payload for changing a loan status."""

    status: StatusLiteral


class LoginInput(BaseModel):
    """Payload for signing in with an admin or class account."""

    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class AkunPublic(BaseModel):
    """Account record without password hash."""

    id: int
    username: str
    role: RoleLiteral
    nama_kelas: str = ""
    created_at: str = ""


class LoginResponse(BaseModel):
    """Token response returned after a successful login."""

    token: str
    token_type: Literal["bearer"] = "bearer"
    user: AkunPublic


class AkunCreateInput(BaseModel):
    """Payload for creating a shared class account."""

    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=128)
    nama_kelas: str = Field(min_length=2, max_length=50)


class PasswordResetInput(BaseModel):
    """Payload for resetting a class account password."""

    password: str = Field(min_length=6, max_length=128)


class UmpanBalikInput(BaseModel):
    """Payload for reporting tool condition from the catalog."""

    alat_id: int = Field(ge=1)
    kondisi: KondisiLiteral
    pesan: str = Field(min_length=3, max_length=1000)


class UmpanBalik(BaseModel):
    """Feedback record returned by the API."""

    id: int
    alat_id: int
    alat_nama: str = ""
    gambar_url: str = DEFAULT_GAMBAR_URL
    akun_id: int | None = None
    nama_kelas: str = ""
    kondisi: KondisiLiteral
    pesan: str
    status: FeedbackStatusLiteral
    created_at: str


class UmpanBalikStatusUpdate(BaseModel):
    """Payload for marking feedback as handled or new."""

    status: FeedbackStatusLiteral


class LogSummary(BaseModel):
    """Aggregated activity report from the in-memory tracker."""

    total_requests: int
    by_status: dict[str, int]
    endpoints_by_status: dict[str, list[str]]
    unique_ips: int
