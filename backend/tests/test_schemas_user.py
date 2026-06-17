"""
Unit tests for app.schemas.user module.
Tests Pydantic schema validation for user-related models.
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.user import (
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
    Token,
)


class TestUserCreate:
    """Test UserCreate schema validation."""

    def test_user_create_valid_minimal(self):
        """Should accept minimal valid data."""
        data = {
            "email": "user@example.com",
            "password": "password123"
        }
        user = UserCreate(**data)
        assert user.email == "user@example.com"
        assert user.password == "password123"
        assert user.full_name is None
        assert user.department is None

    def test_user_create_valid_all_fields(self):
        """Should accept all fields."""
        data = {
            "email": "user@example.com",
            "password": "secure_pass",
            "full_name": "John Doe",
            "department": "Legal"
        }
        user = UserCreate(**data)
        assert user.email == "user@example.com"
        assert user.password == "secure_pass"
        assert user.full_name == "John Doe"
        assert user.department == "Legal"

    def test_user_create_email_lowercase(self):
        """Email should be normalized to lowercase."""
        data = {
            "email": "USER@EXAMPLE.COM",
            "password": "password123"
        }
        user = UserCreate(**data)
        assert user.email == "user@example.com"

    def test_user_create_email_strip_whitespace(self):
        """Email should be stripped of whitespace."""
        data = {
            "email": "  user@example.com  ",
            "password": "password123"
        }
        user = UserCreate(**data)
        assert user.email == "user@example.com"

    def test_user_create_password_min_length(self):
        """Password must be at least 8 characters."""
        data = {
            "email": "user@example.com",
            "password": "short"
        }
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(**data)
        assert "at least 8 characters" in str(exc_info.value).lower()

    def test_user_create_password_exactly_8_chars(self):
        """Password with exactly 8 characters should be valid."""
        data = {
            "email": "user@example.com",
            "password": "12345678"
        }
        user = UserCreate(**data)
        assert user.password == "12345678"

    def test_user_create_password_very_long(self):
        """Very long passwords should be accepted."""
        data = {
            "email": "user@example.com",
            "password": "a" * 1000
        }
        user = UserCreate(**data)
        assert len(user.password) == 1000

    def test_user_create_missing_email(self):
        """Missing email should raise validation error."""
        data = {"password": "password123"}
        with pytest.raises(ValidationError):
            UserCreate(**data)

    def test_user_create_missing_password(self):
        """Missing password should raise validation error."""
        data = {"email": "user@example.com"}
        with pytest.raises(ValidationError):
            UserCreate(**data)

    def test_user_create_empty_email(self):
        """Empty email should raise validation error."""
        data = {
            "email": "",
            "password": "password123"
        }
        with pytest.raises(ValidationError):
            UserCreate(**data)

    def test_user_create_empty_password(self):
        """Empty password should fail length validation."""
        data = {
            "email": "user@example.com",
            "password": ""
        }
        with pytest.raises(ValidationError):
            UserCreate(**data)


class TestUserLogin:
    """Test UserLogin schema validation."""

    def test_user_login_valid(self):
        """Should accept valid credentials."""
        data = {
            "email": "user@example.com",
            "password": "password"
        }
        login = UserLogin(**data)
        assert login.email == "user@example.com"
        assert login.password == "password"

    def test_user_login_email_lowercase(self):
        """Email should be normalized to lowercase."""
        data = {
            "email": "USER@EXAMPLE.COM",
            "password": "password"
        }
        login = UserLogin(**data)
        assert login.email == "user@example.com"

    def test_user_login_email_strip_whitespace(self):
        """Email should be stripped of whitespace."""
        data = {
            "email": " user@example.com ",
            "password": "password"
        }
        login = UserLogin(**data)
        assert login.email == "user@example.com"

    def test_user_login_missing_email(self):
        """Missing email should raise validation error."""
        data = {"password": "password"}
        with pytest.raises(ValidationError):
            UserLogin(**data)

    def test_user_login_missing_password(self):
        """Missing password should raise validation error."""
        data = {"email": "user@example.com"}
        with pytest.raises(ValidationError):
            UserLogin(**data)


class TestUserResponse:
    """Test UserResponse schema serialization."""

    def test_user_response_from_dict(self):
        """Should serialize from dict."""
        data = {
            "id": 1,
            "email": "user@example.com",
            "full_name": "Test User",
            "role": "viewer",
            "department": "Legal",
            "is_active": True,
            "created_at": datetime(2026, 1, 1, 10, 0, 0)
        }
        response = UserResponse(**data)
        assert response.id == 1
        assert response.email == "user@example.com"
        assert response.role == "viewer"

    def test_user_response_none_fields(self):
        """Should handle None for optional fields."""
        data = {
            "id": 2,
            "email": "user@example.com",
            "full_name": None,
            "role": "viewer",
            "department": None,
            "is_active": True,
            "created_at": datetime(2026, 1, 1)
        }
        response = UserResponse(**data)
        assert response.full_name is None
        assert response.department is None

    def test_user_response_missing_required(self):
        """Missing required field should raise validation error."""
        data = {
            "id": 1,
            "email": "user@example.com",
            # Missing role
            "is_active": True,
            "created_at": datetime(2026, 1, 1)
        }
        with pytest.raises(ValidationError):
            UserResponse(**data)


class TestUserUpdate:
    """Test UserUpdate schema validation."""

    def test_user_update_all_none(self):
        """All fields optional, can be None."""
        update = UserUpdate()
        assert update.role is None
        assert update.department is None
        assert update.is_active is None

    def test_user_update_single_field(self):
        """Should update single field."""
        update = UserUpdate(role="editor")
        assert update.role == "editor"
        assert update.department is None
        assert update.is_active is None

    def test_user_update_multiple_fields(self):
        """Should update multiple fields."""
        update = UserUpdate(
            role="admin",
            department="IT",
            is_active=False
        )
        assert update.role == "admin"
        assert update.department == "IT"
        assert update.is_active is False

    def test_user_update_valid_roles(self):
        """Should accept valid roles."""
        for role in ["viewer", "editor", "admin"]:
            update = UserUpdate(role=role)
            assert update.role == role

    def test_user_update_invalid_role(self):
        """Invalid role should raise validation error."""
        with pytest.raises(ValidationError) as exc_info:
            UserUpdate(role="superuser")
        assert "role must be one of" in str(exc_info.value).lower()

    def test_user_update_role_case_sensitive(self):
        """Role validation should be case-sensitive."""
        with pytest.raises(ValidationError):
            UserUpdate(role="ADMIN")

    def test_user_update_empty_string_role(self):
        """Empty string role should fail validation."""
        with pytest.raises(ValidationError):
            UserUpdate(role="")


class TestToken:
    """Test Token schema."""

    def test_token_minimal(self):
        """Should accept minimal token data."""
        user_data = {
            "id": 1,
            "email": "user@example.com",
            "full_name": None,
            "role": "viewer",
            "department": None,
            "is_active": True,
            "created_at": datetime(2026, 1, 1)
        }
        user = UserResponse(**user_data)
        token = Token(access_token="jwt_token_here", user=user)

        assert token.access_token == "jwt_token_here"
        assert token.token_type == "bearer"
        assert token.user.id == 1

    def test_token_custom_type(self):
        """Should allow custom token type."""
        user_data = {
            "id": 1,
            "email": "user@example.com",
            "full_name": None,
            "role": "viewer",
            "department": None,
            "is_active": True,
            "created_at": datetime(2026, 1, 1)
        }
        user = UserResponse(**user_data)
        token = Token(access_token="token", token_type="custom", user=user)

        assert token.token_type == "custom"

    def test_token_missing_access_token(self):
        """Missing access_token should raise validation error."""
        user_data = {
            "id": 1,
            "email": "user@example.com",
            "full_name": None,
            "role": "viewer",
            "department": None,
            "is_active": True,
            "created_at": datetime(2026, 1, 1)
        }
        user = UserResponse(**user_data)

        with pytest.raises(ValidationError):
            Token(user=user)

    def test_token_missing_user(self):
        """Missing user should raise validation error."""
        with pytest.raises(ValidationError):
            Token(access_token="token")
