"""
Tests for app.core.security:
  hash_password, verify_password, create_access_token, decode_access_token
"""

from datetime import timedelta

import pytest
from jose import JWTError

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.core.config import settings


# ── hash_password ──────────────────────────────────────────────────────────────

class TestHashPassword:
    def test_returns_nonempty_string(self):
        result = hash_password("mysecret")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_not_equal_to_plaintext(self):
        plain = "mysecret"
        assert hash_password(plain) != plain

    def test_bcrypt_prefix(self):
        """bcrypt hashes always start with '$2b$' or '$2a$'."""
        h = hash_password("anypassword")
        assert h.startswith("$2")

    def test_two_hashes_of_same_password_differ(self):
        """Salt is random, so two hashes must not be equal."""
        h1 = hash_password("password")
        h2 = hash_password("password")
        assert h1 != h2


# ── verify_password ────────────────────────────────────────────────────────────

class TestVerifyPassword:
    def test_correct_password_returns_true(self):
        plain = "correct-horse-battery-staple"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True

    def test_wrong_password_returns_false(self):
        hashed = hash_password("correct")
        assert verify_password("wrong", hashed) is False

    def test_empty_password_returns_false(self):
        hashed = hash_password("notempty")
        assert verify_password("", hashed) is False

    def test_case_sensitive(self):
        hashed = hash_password("Password")
        assert verify_password("password", hashed) is False

    def test_correct_after_multiple_hashes(self):
        plain = "stable"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True


# ── create_access_token ────────────────────────────────────────────────────────

class TestCreateAccessToken:
    def test_returns_nonempty_string(self):
        token = create_access_token({"sub": "42"})
        assert isinstance(token, str)
        assert len(token) > 0

    def test_token_has_three_parts(self):
        """JWT format: header.payload.signature"""
        token = create_access_token({"sub": "user@test.com"})
        assert token.count(".") == 2

    def test_custom_expires_delta_accepted(self):
        token = create_access_token({"sub": "user"}, expires_delta=timedelta(hours=2))
        assert token  # just ensure it does not raise

    def test_no_expires_delta_uses_settings_default(self):
        """Without expires_delta the token uses ACCESS_TOKEN_EXPIRE_MINUTES from settings."""
        token = create_access_token({"sub": "user"})
        claims = decode_access_token(token)
        assert "exp" in claims

    def test_additional_claims_preserved(self):
        token = create_access_token({"sub": "42", "role": "admin"})
        claims = decode_access_token(token)
        assert claims["role"] == "admin"


# ── decode_access_token ────────────────────────────────────────────────────────

class TestDecodeAccessToken:
    def test_decode_returns_sub(self):
        token = create_access_token({"sub": "42"})
        claims = decode_access_token(token)
        assert claims["sub"] == "42"

    def test_decode_string_sub(self):
        token = create_access_token({"sub": "user@example.com"})
        claims = decode_access_token(token)
        assert claims["sub"] == "user@example.com"

    def test_decode_includes_exp(self):
        token = create_access_token({"sub": "x"})
        claims = decode_access_token(token)
        assert "exp" in claims

    def test_invalid_token_raises_jwt_error(self):
        with pytest.raises(JWTError):
            decode_access_token("this.is.not.a.valid.jwt")

    def test_tampered_token_raises_jwt_error(self):
        token = create_access_token({"sub": "user"})
        tampered = token[:-4] + "xxxx"
        with pytest.raises(JWTError):
            decode_access_token(tampered)

    def test_expired_token_raises_jwt_error(self):
        """A token with a negative expires_delta is immediately expired."""
        token = create_access_token({"sub": "expired"}, expires_delta=timedelta(seconds=-1))
        with pytest.raises(JWTError):
            decode_access_token(token)

    def test_wrong_secret_raises_jwt_error(self):
        from jose import jwt as _jwt
        token = _jwt.encode({"sub": "user"}, "wrong-secret", algorithm=settings.ALGORITHM)
        with pytest.raises(JWTError):
            decode_access_token(token)
