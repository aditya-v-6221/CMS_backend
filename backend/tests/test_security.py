import pytest
from datetime import timedelta
from jose import jwt, JWTError

from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


class TestPasswordHashing:
    """Test password hashing and verification."""

    def test_hash_password_returns_different_from_plain(self):
        plain = "mypassword123"
        hashed = hash_password(plain)
        assert hashed != plain
        assert len(hashed) > 0

    def test_hash_password_produces_different_hashes_for_same_input(self):
        plain = "samepassword"
        hash1 = hash_password(plain)
        hash2 = hash_password(plain)
        assert hash1 != hash2

    def test_verify_password_correct(self):
        plain = "correctpassword"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True

    def test_verify_password_incorrect(self):
        plain = "correctpassword"
        wrong = "wrongpassword"
        hashed = hash_password(plain)
        assert verify_password(wrong, hashed) is False

    def test_verify_password_empty_string(self):
        plain = ""
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True
        assert verify_password("nonempty", hashed) is False

    def test_verify_password_special_characters(self):
        plain = "p@ssw0rd!#$%^&*()"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True

    def test_verify_password_very_long(self):
        plain = "a" * 1000
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True


class TestJWTTokens:
    """Test JWT token creation and decoding."""

    def test_create_access_token_contains_subject(self):
        data = {"sub": "123"}
        token = create_access_token(data)
        assert isinstance(token, str)
        assert len(token) > 0

        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert decoded["sub"] == "123"

    def test_create_access_token_contains_expiry(self):
        data = {"sub": "123"}
        token = create_access_token(data)

        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert "exp" in decoded
        assert isinstance(decoded["exp"], int)

    def test_create_access_token_custom_expiry(self):
        data = {"sub": "123"}
        expires_delta = timedelta(minutes=5)
        token = create_access_token(data, expires_delta)

        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert "exp" in decoded

    def test_create_access_token_preserves_additional_claims(self):
        data = {"sub": "123", "role": "admin", "email": "test@example.com"}
        token = create_access_token(data)

        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert decoded["sub"] == "123"
        assert decoded["role"] == "admin"
        assert decoded["email"] == "test@example.com"

    def test_decode_access_token_valid(self):
        data = {"sub": "456", "role": "editor"}
        token = create_access_token(data)

        decoded = decode_access_token(token)
        assert decoded["sub"] == "456"
        assert decoded["role"] == "editor"

    def test_decode_access_token_invalid_signature(self):
        data = {"sub": "789"}
        token = create_access_token(data)

        tampered_token = token[:-10] + "x" * 10
        with pytest.raises(JWTError):
            decode_access_token(tampered_token)

    def test_decode_access_token_malformed(self):
        with pytest.raises(JWTError):
            decode_access_token("not.a.valid.jwt")

    def test_decode_access_token_empty_string(self):
        with pytest.raises(JWTError):
            decode_access_token("")

    def test_create_access_token_with_zero_expiry(self):
        data = {"sub": "999"}
        expires_delta = timedelta(seconds=0)
        token = create_access_token(data, expires_delta)

        with pytest.raises(JWTError):
            decode_access_token(token)

    def test_create_access_token_with_negative_expiry(self):
        data = {"sub": "999"}
        expires_delta = timedelta(seconds=-60)
        token = create_access_token(data, expires_delta)

        with pytest.raises(JWTError):
            decode_access_token(token)
