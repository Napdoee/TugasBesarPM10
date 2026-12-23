"""Tests for password hashing and signed bearer tokens."""

from __future__ import annotations

from backend.security import (
    PBKDF2_ITERATIONS,
    TOKEN_TTL_SECONDS,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_uses_pbkdf2_sha256_and_verifies():
    stored = hash_password("rahasia123")
    assert stored.startswith(f"pbkdf2_sha256${PBKDF2_ITERATIONS}$")
    assert "rahasia123" not in stored
    assert verify_password("rahasia123", stored) is True
    assert verify_password("salah", stored) is False

    again = hash_password("rahasia123")
    assert again != stored
    assert verify_password("rahasia123", again) is True


def test_verify_password_rejects_malformed_hashes():
    for stored in ["", "plain", "pbkdf2_sha256$abc$def$ghi", "md5$1$2$3"]:
        assert verify_password("rahasia123", stored) is False


def test_signed_token_roundtrip_and_tamper_rejection():
    token = create_token(
        {"sub": 1, "username": "admin", "role": "admin", "kelas": ""},
        "secret-test",
        now=1_000,
    )
    assert "." in token
    payload = decode_token(token, "secret-test", now=1_001)
    assert payload is not None
    assert payload["sub"] == 1
    assert payload["role"] == "admin"
    assert payload["iat"] == 1_000
    assert payload["exp"] == 1_000 + TOKEN_TTL_SECONDS

    assert decode_token(token, "secret-lain", now=1_001) is None
    assert decode_token(token + "x", "secret-test", now=1_001) is None
    assert decode_token("bukan-token", "secret-test", now=1_001) is None
    assert decode_token(token, "secret-test", now=1_000 + TOKEN_TTL_SECONDS) is None
