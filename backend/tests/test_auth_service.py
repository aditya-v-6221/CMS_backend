"""
Tests for app.services.auth_service using a real in-memory SQLite session.
"""

import pytest
from sqlalchemy.exc import IntegrityError

from app.services import auth_service
from app.models.user import User


# ── register_user ──────────────────────────────────────────────────────────────

class TestRegisterUser:
    def test_creates_user_with_lowercase_email(self, in_memory_db):
        user = auth_service.register_user(in_memory_db, "User@Example.COM", "password123")
        assert user.email == "user@example.com"

    def test_sets_role_to_viewer(self, in_memory_db):
        user = auth_service.register_user(in_memory_db, "a@b.com", "password123")
        assert user.role == "viewer"

    def test_sets_is_active_to_true(self, in_memory_db):
        user = auth_service.register_user(in_memory_db, "a@b.com", "password123")
        assert user.is_active is True

    def test_stores_hashed_password_not_plain(self, in_memory_db):
        plain = "my-plain-password"
        user = auth_service.register_user(in_memory_db, "a@b.com", plain)
        assert user.hashed_password != plain
        assert len(user.hashed_password) > 0

    def test_hashed_password_is_bcrypt(self, in_memory_db):
        user = auth_service.register_user(in_memory_db, "a@b.com", "password123")
        assert user.hashed_password.startswith("$2")

    def test_optional_fields_stored(self, in_memory_db):
        user = auth_service.register_user(
            in_memory_db, "a@b.com", "password123",
            full_name="Jane Doe", department="legal"
        )
        assert user.full_name == "Jane Doe"
        assert user.department == "legal"

    def test_duplicate_email_raises_integrity_error(self, in_memory_db):
        auth_service.register_user(in_memory_db, "dup@b.com", "password123")
        with pytest.raises(IntegrityError):
            auth_service.register_user(in_memory_db, "dup@b.com", "different_pass")

    def test_user_persisted_in_db(self, in_memory_db):
        auth_service.register_user(in_memory_db, "stored@b.com", "password123")
        found = in_memory_db.query(User).filter(User.email == "stored@b.com").first()
        assert found is not None


# ── authenticate_user ──────────────────────────────────────────────────────────

class TestAuthenticateUser:
    def test_returns_user_with_correct_credentials(self, in_memory_db):
        auth_service.register_user(in_memory_db, "login@b.com", "correctpass")
        user = auth_service.authenticate_user(in_memory_db, "login@b.com", "correctpass")
        assert user is not None
        assert user.email == "login@b.com"

    def test_returns_none_for_wrong_password(self, in_memory_db):
        auth_service.register_user(in_memory_db, "login2@b.com", "correctpass")
        result = auth_service.authenticate_user(in_memory_db, "login2@b.com", "wrongpass")
        assert result is None

    def test_returns_none_for_nonexistent_email(self, in_memory_db):
        result = auth_service.authenticate_user(in_memory_db, "ghost@b.com", "pass")
        assert result is None

    def test_returns_none_for_inactive_user(self, in_memory_db):
        user = auth_service.register_user(in_memory_db, "inactive@b.com", "password123")
        user.is_active = False
        in_memory_db.commit()
        result = auth_service.authenticate_user(in_memory_db, "inactive@b.com", "password123")
        assert result is None

    def test_email_is_case_insensitive(self, in_memory_db):
        auth_service.register_user(in_memory_db, "case@b.com", "password123")
        result = auth_service.authenticate_user(in_memory_db, "CASE@B.COM", "password123")
        assert result is not None


# ── get_user_by_id ────────────────────────────────────────────────────────────

class TestGetUserById:
    def test_returns_user_for_valid_id(self, in_memory_db):
        user = auth_service.register_user(in_memory_db, "byid@b.com", "password123")
        found = auth_service.get_user_by_id(in_memory_db, user.id)
        assert found is not None
        assert found.id == user.id

    def test_returns_none_for_nonexistent_id(self, in_memory_db):
        result = auth_service.get_user_by_id(in_memory_db, 99999)
        assert result is None


# ── get_user_by_email ─────────────────────────────────────────────────────────

class TestGetUserByEmail:
    def test_returns_user_for_existing_email(self, in_memory_db):
        auth_service.register_user(in_memory_db, "byemail@b.com", "password123")
        found = auth_service.get_user_by_email(in_memory_db, "byemail@b.com")
        assert found is not None
        assert found.email == "byemail@b.com"

    def test_lowercases_query_email(self, in_memory_db):
        auth_service.register_user(in_memory_db, "lower@b.com", "password123")
        found = auth_service.get_user_by_email(in_memory_db, "LOWER@B.COM")
        assert found is not None

    def test_returns_none_for_nonexistent_email(self, in_memory_db):
        result = auth_service.get_user_by_email(in_memory_db, "ghost@nowhere.com")
        assert result is None


# ── list_users ────────────────────────────────────────────────────────────────

class TestListUsers:
    def test_returns_all_users_with_count(self, in_memory_db):
        auth_service.register_user(in_memory_db, "u1@b.com", "password123")
        auth_service.register_user(in_memory_db, "u2@b.com", "password123")
        users, total = auth_service.list_users(in_memory_db)
        assert total == 2
        assert len(users) == 2

    def test_empty_database_returns_zero(self, in_memory_db):
        users, total = auth_service.list_users(in_memory_db)
        assert total == 0
        assert users == []

    def test_respects_limit(self, in_memory_db):
        for i in range(5):
            auth_service.register_user(in_memory_db, f"u{i}@b.com", "password123")
        users, total = auth_service.list_users(in_memory_db, skip=0, limit=3)
        assert len(users) == 3
        assert total == 5

    def test_respects_skip(self, in_memory_db):
        for i in range(5):
            auth_service.register_user(in_memory_db, f"s{i}@b.com", "password123")
        users, total = auth_service.list_users(in_memory_db, skip=3, limit=50)
        assert len(users) == 2
        assert total == 5


# ── search_users ──────────────────────────────────────────────────────────────

class TestSearchUsers:
    def test_returns_users_matching_email_pattern(self, in_memory_db):
        auth_service.register_user(in_memory_db, "alice@acme.com", "password123")
        auth_service.register_user(in_memory_db, "bob@other.com", "password123")
        results = auth_service.search_users(in_memory_db, "acme")
        assert len(results) == 1
        assert results[0].email == "alice@acme.com"

    def test_returns_users_matching_full_name_pattern(self, in_memory_db):
        auth_service.register_user(
            in_memory_db, "charlie@b.com", "password123", full_name="Charlie Brown"
        )
        auth_service.register_user(in_memory_db, "dana@b.com", "password123", full_name="Dana White")
        results = auth_service.search_users(in_memory_db, "Charlie")
        assert any(u.full_name == "Charlie Brown" for u in results)

    def test_returns_empty_list_for_no_matches(self, in_memory_db):
        auth_service.register_user(in_memory_db, "nobody@b.com", "password123")
        results = auth_service.search_users(in_memory_db, "zzz_no_match_zzz")
        assert results == []


# ── update_user ───────────────────────────────────────────────────────────────

class TestUpdateUser:
    def test_updates_specified_fields(self, in_memory_db):
        user = auth_service.register_user(in_memory_db, "upd@b.com", "password123")
        updated = auth_service.update_user(in_memory_db, user.id, {"role": "editor"})
        assert updated is not None
        assert updated.role == "editor"

    def test_none_values_are_not_applied(self, in_memory_db):
        """Passing None for a field should preserve the existing value."""
        user = auth_service.register_user(
            in_memory_db, "preserve@b.com", "password123", department="legal"
        )
        updated = auth_service.update_user(in_memory_db, user.id, {"department": None})
        # department should remain "legal" because update_user skips None values
        assert updated.department == "legal"

    def test_returns_none_for_nonexistent_user_id(self, in_memory_db):
        result = auth_service.update_user(in_memory_db, 99999, {"role": "admin"})
        assert result is None

    def test_multiple_fields_updated_at_once(self, in_memory_db):
        user = auth_service.register_user(in_memory_db, "multi@b.com", "password123")
        updated = auth_service.update_user(
            in_memory_db,
            user.id,
            {"role": "editor", "department": "finance"},
        )
        assert updated.role == "editor"
        assert updated.department == "finance"
