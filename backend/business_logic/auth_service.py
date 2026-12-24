"""Authentication and shared class-account rules."""

from __future__ import annotations

import re
from typing import Any

from backend.business_logic.interfaces import IAuthService
from backend.data_access.interfaces import IAuthRepository
from backend.exceptions import (
    AccountNotFoundError,
    AuthenticationError,
    DuplicateAccountError,
    InvalidAccountError,
    InvalidCredentialsError,
)
from backend.security import create_token, decode_token, hash_password, verify_password
from backend.utils import utc_now_iso

MIN_PASSWORD_LENGTH = 6
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,32}$")
PUBLIC_AKUN_FIELDS = ("id", "username", "role", "nama_kelas", "created_at")


def _public_akun(akun: dict[str, Any]) -> dict[str, Any]:
    return {field: akun.get(field, "") for field in PUBLIC_AKUN_FIELDS}


class AuthServiceImpl(IAuthService):
    """Credential checks, signed tokens, and admin-managed class accounts."""

    def __init__(self, repository: IAuthRepository, secret_token: str) -> None:
        self._repository = repository
        self._secret_token = secret_token

    def login(self, username: str, password: str) -> dict[str, Any]:
        akun = self._repository.find_akun_by_username((username or "").strip())
        if akun is None or not verify_password(password or "", akun["password_hash"]):
            raise InvalidCredentialsError()
        token = create_token(
            {
                "sub": akun["id"],
                "username": akun["username"],
                "role": akun["role"],
                "kelas": akun["nama_kelas"],
            },
            self._secret_token,
        )
        return {"token": token, "token_type": "bearer", "user": _public_akun(akun)}

    def authenticate(self, token: str) -> dict[str, Any]:
        payload = decode_token(token or "", self._secret_token)
        if payload is None:
            raise AuthenticationError()
        try:
            akun_id = int(payload.get("sub"))
        except (TypeError, ValueError) as exc:
            raise AuthenticationError() from exc
        akun = self._repository.get_akun(akun_id)
        if akun is None:
            raise AuthenticationError()
        return _public_akun(akun)

    def list_akun(self) -> list[dict[str, Any]]:
        return self._repository.list_akun()

    def create_akun(self, data: dict[str, Any]) -> dict[str, Any]:
        username = str(data.get("username") or "").strip()
        password = str(data.get("password") or "")
        nama_kelas = str(data.get("nama_kelas") or "").strip()
        if not USERNAME_PATTERN.match(username):
            raise InvalidAccountError(
                "Username harus 3-32 karakter dan hanya boleh berisi huruf, angka, titik, garis bawah, atau tanda hubung."
            )
        if len(password) < MIN_PASSWORD_LENGTH:
            raise InvalidAccountError(
                f"Password minimal {MIN_PASSWORD_LENGTH} karakter."
            )
        if len(nama_kelas) < 2:
            raise InvalidAccountError("Nama kelas minimal 2 karakter.")
        if self._repository.find_akun_by_username(username) is not None:
            raise DuplicateAccountError()
        if self._repository.class_exists(nama_kelas):
            raise DuplicateAccountError()
        record = {
            "username": username,
            "password_hash": hash_password(password),
            "role": "kelas",
            "nama_kelas": nama_kelas,
            "created_at": utc_now_iso(),
        }
        return self._repository.create_akun(record)

    def reset_password(self, akun_id: int, password: str) -> dict[str, Any]:
        akun = self._repository.get_akun(akun_id)
        if akun is None:
            raise AccountNotFoundError()
        if akun["role"] != "kelas":
            raise InvalidAccountError("Password akun admin dikelola lewat environment.")
        if len(password or "") < MIN_PASSWORD_LENGTH:
            raise InvalidAccountError(
                f"Password minimal {MIN_PASSWORD_LENGTH} karakter."
            )
        updated = self._repository.update_akun_password(
            akun_id, hash_password(password)
        )
        if updated is None:
            raise AccountNotFoundError()
        return updated

    def delete_akun(self, akun_id: int) -> None:
        akun = self._repository.get_akun(akun_id)
        if akun is None:
            raise AccountNotFoundError()
        if akun["role"] != "kelas":
            raise InvalidAccountError("Akun admin tidak dapat dihapus.")
        if not self._repository.delete_akun(akun_id):
            raise AccountNotFoundError()
