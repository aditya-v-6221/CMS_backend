"""
Tests for app.schemas.user Pydantic models:
  UserCreate, UserLogin, UserUpdate
"""

import pytest
from pydantic import ValidationError

from app.schemas.user import UserCreate, UserLogin, UserUpdate


# ── UserCreate ────────────────────────────────────────────────────────────────

class TestUserCreate:
    def test_email_lowercased(self):
        u = UserCreate(email="User@EXAMPLE.COM", password="password123")
        assert u.email == "user@example.com"

    def test_email_stripped_and_lowercased(self):
        u = UserCreate(email="  USER@Test.Org  ", password="password123")
        assert u.email == "user@test.org"

    def test_password_too_short_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(email="a@b.com", password="short")
        errors = exc_info.value.errors()
        assert any("password" in (e.get("loc") or ("",))[0] for e in errors)

    def test_password_exactly_8_chars_passes(self):
        u = UserCreate(email="a@b.com", password="exactly8")
        assert u.password == "exactly8"

    def test_password_longer_than_8_passes(self):
        u = UserCreate(email="a@b.com", password="longenoughpassword")
        assert len(u.password) >= 8

    def test_password_7_chars_raises(self):
        with pytest.raises(ValidationError):
            UserCreate(email="a@b.com", password="seven77")

    def test_valid_full_construction(self):
        u = UserCreate(
            email="valid@example.com",
            password="validpass",
            full_name="Jane Doe",
            department="legal",
        )
        assert u.email == "valid@example.com"
        assert u.full_name == "Jane Doe"
        assert u.department == "legal"

    def test_optional_fields_default_none(self):
        u = UserCreate(email="a@b.com", password="password123")
        assert u.full_name is None
        assert u.department is None

    @pytest.mark.parametrize("length", [1, 4, 7])
    def test_short_passwords_always_raise(self, length):
        with pytest.raises(ValidationError):
            UserCreate(email="a@b.com", password="x" * length)

    @pytest.mark.parametrize("length", [8, 9, 20, 100])
    def test_sufficient_passwords_pass(self, length):
        u = UserCreate(email="a@b.com", password="a" * length)
        assert len(u.password) >= 8


# ── UserLogin ─────────────────────────────────────────────────────────────────

class TestUserLogin:
    def test_email_lowercased(self):
        u = UserLogin(email="Admin@COMPANY.COM", password="secret")
        assert u.email == "admin@company.com"

    def test_email_stripped(self):
        u = UserLogin(email="   user@example.com   ", password="pass")
        assert u.email == "user@example.com"

    def test_email_stripped_and_lowercased_together(self):
        u = UserLogin(email=" USER@TEST.IO ", password="pass")
        assert u.email == "user@test.io"

    def test_password_stored_as_is(self):
        """UserLogin does NOT validate password length — that is only in UserCreate."""
        u = UserLogin(email="a@b.com", password="123")
        assert u.password == "123"


# ── UserUpdate ────────────────────────────────────────────────────────────────

class TestUserUpdate:
    def test_invalid_role_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            UserUpdate(role="superuser")
        errors = exc_info.value.errors()
        assert any("role" in str(e) for e in errors)

    def test_none_role_is_allowed(self):
        u = UserUpdate(role=None)
        assert u.role is None

    def test_all_fields_none_is_valid(self):
        u = UserUpdate()
        assert u.role is None
        assert u.department is None
        assert u.is_active is None

    @pytest.mark.parametrize("role", ["viewer", "editor", "admin"])
    def test_valid_roles_pass(self, role):
        u = UserUpdate(role=role)
        assert u.role == role

    def test_department_update_allowed(self):
        u = UserUpdate(department="finance")
        assert u.department == "finance"

    def test_is_active_update_allowed(self):
        u = UserUpdate(is_active=False)
        assert u.is_active is False

    @pytest.mark.parametrize("bad_role", ["ADMIN", "superadmin", "guest", ""])
    def test_bad_roles_raise(self, bad_role):
        with pytest.raises(ValidationError):
            UserUpdate(role=bad_role)
