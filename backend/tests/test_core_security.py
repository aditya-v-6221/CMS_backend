"""
Unit tests for app.core.security module.
Tests password hashing, verification, and JWT token operations.
"""
import pytest
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from app.core.config import settings


class TestPasswordHashing:
    """Test password hashing and verification."""

    def test_hash_password_returns_different_hash(self):
        """Different hashes should be generated for the same password."""
        password = "test_password_123"
        hash1 = hash_password(password)
        hash2 = hash_password(password)

        assert hash1 != hash2
        assert hash1 != password
        assert len(hash1) > 0

    def test_hash_password_with_empty_string(self):
        """Empty password should be hashable."""
        hashed = hash_password("")
        assert hashed != ""
        assert len(hashed) > 0

    def test_hash_password_with_special_characters(self):
        """Passwords with special characters should be hashed correctly."""
        password = "P@ssw0rd!#$%^&*()_+-=[]{}|;:',.<>?/~`"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed)

    def test_hash_password_with_unicode(self):
        """Unicode passwords should be hashed correctly."""
        password = "пароль密码🔒"
        hashed = hash_password(password)
        assert verify_password(password, hashed)

    def test_hash_password_very_long(self):
        """Very long passwords should be handled."""
        password = "a" * 1000
        hashed = hash_password(password)
        assert verify_password(password, hashed)


class TestPasswordVerification:
    """Test password verification against hashes."""

    def test_verify_password_correct(self):
        """Correct password should verify successfully."""
        password = "secure_password"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Incorrect password should fail verification."""
        password = "secure_password"
        hashed = hash_password(password)
        assert verify_password("wrong_password", hashed) is False

    def test_verify_password_case_sensitive(self):
        """Password verification should be case-sensitive."""
        password = "Password123"
        hashed = hash_password(password)
        assert verify_password("password123", hashed) is False
        assert verify_password("PASSWORD123", hashed) is False

    def test_verify_password_empty_against_hash(self):
        """Empty password against valid hash should fail."""
        hashed = hash_password("some_password")
        assert verify_password("", hashed) is False

    def test_verify_password_against_plaintext(self):
        """Plain password against plaintext should fail."""
        password = "test123"
        assert verify_password(password, password) is False

    def test_verify_password_with_invalid_hash(self):
        """Invalid hash format should be handled."""
        # Invalid bcrypt hash should not raise, just return False
        result = verify_password("password", "invalid_hash")
        assert result is False


class TestCreateAccessToken:
    """Test JWT access token creation."""

    def test_create_access_token_with_default_expiry(self):
        """Token should be created with default expiration."""
        data = {"sub": "123", "email": "user@example.com"}
        token = create_access_token(data)

        assert isinstance(token, str)
        assert len(token) > 0

        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert decoded["sub"] == "123"
        assert decoded["email"] == "user@example.com"
        assert "exp" in decoded

    def test_create_access_token_with_custom_expiry(self):
        """Token should be created with custom expiration."""
        data = {"sub": "456"}
        expires = timedelta(minutes=15)
        token = create_access_token(data, expires_delta=expires)

        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        exp_time = datetime.fromtimestamp(decoded["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)

        # Should expire within 15-16 minutes (accounting for execution time)
        time_diff = (exp_time - now).total_seconds() / 60
        assert 14.9 < time_diff < 16

    def test_create_access_token_with_zero_expiry(self):
        """Token with zero expiry should be created (immediate expiration)."""
        data = {"sub": "789"}
        expires = timedelta(seconds=0)
        token = create_access_token(data, expires_delta=expires)

        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert "exp" in decoded

    def test_create_access_token_preserves_data(self):
        """Token should preserve all provided data fields."""
        data = {
            "sub": "100",
            "email": "test@test.com",
            "role": "admin",
            "custom_field": "value"
        }
        token = create_access_token(data)
        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        assert decoded["sub"] == "100"
        assert decoded["email"] == "test@test.com"
        assert decoded["role"] == "admin"
        assert decoded["custom_field"] == "value"

    def test_create_access_token_with_empty_data(self):
        """Token should be created even with empty data dict."""
        data = {}
        token = create_access_token(data)
        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        assert "exp" in decoded

    def test_create_access_token_does_not_modify_input(self):
        """Original data dict should not be modified."""
        data = {"sub": "200"}
        original_data = data.copy()
        create_access_token(data)

        assert data == original_data
        assert "exp" not in data


class TestDecodeAccessToken:
    """Test JWT access token decoding."""

    def test_decode_access_token_valid(self):
        """Valid token should be decoded successfully."""
        data = {"sub": "123", "email": "user@example.com"}
        token = create_access_token(data)

        decoded = decode_access_token(token)
        assert decoded["sub"] == "123"
        assert decoded["email"] == "user@example.com"

    def test_decode_access_token_expired(self):
        """Expired token should raise JWTError."""
        data = {"sub": "456"}
        # Create token that expires immediately
        expires = timedelta(seconds=-1)
        token = create_access_token(data, expires_delta=expires)

        with pytest.raises(JWTError):
            decode_access_token(token)

    def test_decode_access_token_invalid_signature(self):
        """Token with invalid signature should raise JWTError."""
        data = {"sub": "789"}
        token = create_access_token(data)

        # Tamper with the token
        tampered_token = token[:-10] + "tampered00"

        with pytest.raises(JWTError):
            decode_access_token(tampered_token)

    def test_decode_access_token_malformed(self):
        """Malformed token should raise JWTError."""
        invalid_tokens = [
            "not.a.token",
            "invalid",
            "",
            "a.b",  # Only 2 parts
            "a.b.c.d",  # 4 parts
        ]

        for token in invalid_tokens:
            with pytest.raises(JWTError):
                decode_access_token(token)

    def test_decode_access_token_wrong_algorithm(self):
        """Token signed with different algorithm should fail."""
        data = {"sub": "999"}
        # Create token with HS512 instead of configured algorithm
        wrong_token = jwt.encode(data, settings.SECRET_KEY, algorithm="HS512")

        with pytest.raises(JWTError):
            decode_access_token(wrong_token)

    def test_decode_access_token_wrong_secret(self):
        """Token signed with different secret should fail."""
        data = {"sub": "111"}
        wrong_token = jwt.encode(data, "wrong_secret_key", algorithm=settings.ALGORITHM)

        with pytest.raises(JWTError):
            decode_access_token(wrong_token)


class TestTokenRoundTrip:
    """Integration tests for token creation and decoding."""

    def test_token_roundtrip_basic(self):
        """Token should survive encode-decode roundtrip."""
        data = {"sub": "user_123", "role": "editor"}
        token = create_access_token(data)
        decoded = decode_access_token(token)

        assert decoded["sub"] == "user_123"
        assert decoded["role"] == "editor"

    def test_token_roundtrip_with_various_data_types(self):
        """Token should handle various data types."""
        data = {
            "sub": "123",
            "integer": 42,
            "float": 3.14,
            "boolean": True,
            "null": None,
            "list": [1, 2, 3],
            "dict": {"nested": "value"}
        }
        token = create_access_token(data)
        decoded = decode_access_token(token)

        assert decoded["sub"] == "123"
        assert decoded["integer"] == 42
        assert decoded["float"] == 3.14
        assert decoded["boolean"] is True
        assert decoded["null"] is None
        assert decoded["list"] == [1, 2, 3]
        assert decoded["dict"] == {"nested": "value"}

    def test_multiple_tokens_are_independent(self):
        """Multiple tokens should not interfere with each other."""
        token1 = create_access_token({"sub": "user1"})
        token2 = create_access_token({"sub": "user2"})

        decoded1 = decode_access_token(token1)
        decoded2 = decode_access_token(token2)

        assert decoded1["sub"] == "user1"
        assert decoded2["sub"] == "user2"
        assert token1 != token2
