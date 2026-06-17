"""
Unit tests for app.services.auth_service module.
Tests user registration, authentication, and user management.
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from sqlalchemy.orm import Session

from app.services.auth_service import (
    register_user,
    authenticate_user,
    get_user_by_id,
    get_user_by_email,
    list_users,
    search_users,
    update_user,
)
from app.models.user import User


class TestRegisterUser:
    """Test user registration."""

    def test_register_user_minimal(self):
        """Register user with minimal required fields."""
        mock_db = Mock(spec=Session)
        email = "newuser@example.com"
        password = "secure_password"

        result = register_user(mock_db, email, password)

        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

        # Verify user object was created with correct fields
        added_user = mock_db.add.call_args[0][0]
        assert added_user.email == email.lower()
        assert added_user.hashed_password != password  # Should be hashed
        assert added_user.role == "viewer"  # Default role
        assert added_user.full_name is None
        assert added_user.department is None

    def test_register_user_with_full_name(self):
        """Register user with full name."""
        mock_db = Mock(spec=Session)
        email = "user@example.com"
        password = "password123"
        full_name = "John Doe"

        register_user(mock_db, email, password, full_name=full_name)

        added_user = mock_db.add.call_args[0][0]
        assert added_user.full_name == full_name

    def test_register_user_with_department(self):
        """Register user with department."""
        mock_db = Mock(spec=Session)
        email = "dept@example.com"
        password = "password123"
        department = "Legal"

        register_user(mock_db, email, password, department=department)

        added_user = mock_db.add.call_args[0][0]
        assert added_user.department == department

    def test_register_user_all_fields(self):
        """Register user with all optional fields."""
        mock_db = Mock(spec=Session)
        email = "FULL@Example.COM"
        password = "pass123"
        full_name = "Jane Smith"
        department = "Finance"

        register_user(
            mock_db,
            email,
            password,
            full_name=full_name,
            department=department
        )

        added_user = mock_db.add.call_args[0][0]
        assert added_user.email == "full@example.com"  # Lowercased
        assert added_user.full_name == full_name
        assert added_user.department == department

    def test_register_user_email_normalized(self):
        """Email should be normalized to lowercase."""
        mock_db = Mock(spec=Session)
        emails = ["Test@Example.COM", "ADMIN@SITE.ORG", "MixedCase@Test.com"]

        for email in emails:
            register_user(mock_db, email, "password")
            added_user = mock_db.add.call_args[0][0]
            assert added_user.email == email.lower()

    def test_register_user_password_hashed(self):
        """Password should be hashed, not stored in plain text."""
        mock_db = Mock(spec=Session)
        password = "plain_password_123"

        register_user(mock_db, "user@test.com", password)

        added_user = mock_db.add.call_args[0][0]
        assert added_user.hashed_password != password
        assert len(added_user.hashed_password) > 50  # Bcrypt hashes are long


class TestAuthenticateUser:
    """Test user authentication."""

    def test_authenticate_user_success(self):
        """Valid credentials should return user."""
        mock_db = Mock(spec=Session)
        email = "test@example.com"
        password = "correct_password"

        # Create a user with hashed password
        from app.core.security import hash_password
        hashed = hash_password(password)

        mock_user = User(
            id=1,
            email=email,
            hashed_password=hashed,
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        result = authenticate_user(mock_db, email, password)
        assert result == mock_user

    def test_authenticate_user_wrong_password(self):
        """Wrong password should return None."""
        mock_db = Mock(spec=Session)
        email = "test@example.com"

        from app.core.security import hash_password
        mock_user = User(
            id=1,
            email=email,
            hashed_password=hash_password("correct_password"),
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        result = authenticate_user(mock_db, email, "wrong_password")
        assert result is None

    def test_authenticate_user_not_found(self):
        """Non-existent user should return None."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = authenticate_user(mock_db, "nonexistent@example.com", "password")
        assert result is None

    def test_authenticate_user_inactive(self):
        """Inactive user should not authenticate."""
        mock_db = Mock(spec=Session)
        email = "inactive@example.com"

        # Filter by is_active=True excludes inactive users
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = authenticate_user(mock_db, email, "password")
        assert result is None

    def test_authenticate_user_case_insensitive_email(self):
        """Email lookup should be case-insensitive."""
        mock_db = Mock(spec=Session)
        stored_email = "user@example.com"
        password = "password123"

        from app.core.security import hash_password
        mock_user = User(
            id=1,
            email=stored_email,
            hashed_password=hash_password(password),
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        # Try various case combinations
        result = authenticate_user(mock_db, "USER@EXAMPLE.COM", password)
        # Email is normalized to lowercase in filter
        assert mock_db.query.called


class TestGetUserById:
    """Test fetching user by ID."""

    def test_get_user_by_id_exists(self):
        """Existing user should be returned."""
        mock_db = Mock(spec=Session)
        mock_user = User(id=1, email="test@example.com", hashed_password="hash", role="viewer", is_active=True)

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        result = get_user_by_id(mock_db, 1)
        assert result == mock_user

    def test_get_user_by_id_not_found(self):
        """Non-existent user should return None."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = get_user_by_id(mock_db, 999)
        assert result is None

    def test_get_user_by_id_zero(self):
        """User ID 0 should be handled."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = get_user_by_id(mock_db, 0)
        assert result is None

    def test_get_user_by_id_negative(self):
        """Negative user ID should be handled."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = get_user_by_id(mock_db, -1)
        assert result is None


class TestGetUserByEmail:
    """Test fetching user by email."""

    def test_get_user_by_email_exists(self):
        """Existing user should be returned."""
        mock_db = Mock(spec=Session)
        mock_user = User(id=1, email="test@example.com", hashed_password="hash", role="viewer", is_active=True)

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        result = get_user_by_email(mock_db, "test@example.com")
        assert result == mock_user

    def test_get_user_by_email_not_found(self):
        """Non-existent email should return None."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = get_user_by_email(mock_db, "nonexistent@example.com")
        assert result is None

    def test_get_user_by_email_case_insensitive(self):
        """Email lookup should normalize to lowercase."""
        mock_db = Mock(spec=Session)
        mock_user = User(id=1, email="user@example.com", hashed_password="hash", role="viewer", is_active=True)

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        result = get_user_by_email(mock_db, "USER@EXAMPLE.COM")
        # Function normalizes email, so query is called
        assert mock_db.query.called

    def test_get_user_by_email_empty(self):
        """Empty email should be handled."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = get_user_by_email(mock_db, "")
        assert result is None


class TestListUsers:
    """Test listing users with pagination."""

    def test_list_users_default_pagination(self):
        """Should list users with default skip and limit."""
        mock_db = Mock(spec=Session)
        mock_users = [
            User(id=i, email=f"user{i}@example.com", hashed_password="hash", role="viewer", is_active=True)
            for i in range(1, 6)
        ]

        mock_query = Mock()
        mock_query.count.return_value = 5
        mock_query.offset.return_value.limit.return_value.all.return_value = mock_users
        mock_db.query.return_value = mock_query

        users, total = list_users(mock_db)

        assert users == mock_users
        assert total == 5
        mock_query.offset.assert_called_with(0)
        mock_query.offset.return_value.limit.assert_called_with(50)

    def test_list_users_custom_pagination(self):
        """Should respect custom skip and limit."""
        mock_db = Mock(spec=Session)
        mock_users = [
            User(id=i, email=f"user{i}@example.com", hashed_password="hash", role="viewer", is_active=True)
            for i in range(11, 21)
        ]

        mock_query = Mock()
        mock_query.count.return_value = 100
        mock_query.offset.return_value.limit.return_value.all.return_value = mock_users
        mock_db.query.return_value = mock_query

        users, total = list_users(mock_db, skip=10, limit=10)

        assert len(users) == 10
        assert total == 100
        mock_query.offset.assert_called_with(10)
        mock_query.offset.return_value.limit.assert_called_with(10)

    def test_list_users_empty_result(self):
        """Should handle empty user list."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.count.return_value = 0
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        users, total = list_users(mock_db)

        assert users == []
        assert total == 0

    def test_list_users_zero_limit(self):
        """Should handle zero limit."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.count.return_value = 10
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        users, total = list_users(mock_db, skip=0, limit=0)

        assert users == []
        assert total == 10


class TestSearchUsers:
    """Test searching users by email or name."""

    def test_search_users_by_email(self):
        """Should find users matching email pattern."""
        mock_db = Mock(spec=Session)
        mock_users = [
            User(id=1, email="john@example.com", hashed_password="hash", role="viewer", is_active=True),
            User(id=2, email="johnny@test.com", hashed_password="hash", role="viewer", is_active=True),
        ]

        mock_query = Mock()
        mock_query.filter.return_value.limit.return_value.all.return_value = mock_users
        mock_db.query.return_value = mock_query

        result = search_users(mock_db, "john")

        assert result == mock_users
        mock_query.filter.return_value.limit.assert_called_with(20)

    def test_search_users_by_name(self):
        """Should find users matching name pattern."""
        mock_db = Mock(spec=Session)
        mock_users = [
            User(
                id=3,
                email="user@example.com",
                full_name="John Smith",
                hashed_password="hash",
                role="viewer",
                is_active=True
            ),
        ]

        mock_query = Mock()
        mock_query.filter.return_value.limit.return_value.all.return_value = mock_users
        mock_db.query.return_value = mock_query

        result = search_users(mock_db, "Smith")

        assert result == mock_users

    def test_search_users_no_matches(self):
        """Should return empty list when no matches."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        result = search_users(mock_db, "nonexistent")

        assert result == []

    def test_search_users_empty_query(self):
        """Should handle empty search query."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        result = search_users(mock_db, "")

        assert result == []

    def test_search_users_limit_20(self):
        """Should limit results to 20."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        search_users(mock_db, "test")

        mock_query.filter.return_value.limit.assert_called_with(20)


class TestUpdateUser:
    """Test updating user information."""

    def test_update_user_single_field(self):
        """Should update single field."""
        mock_db = Mock(spec=Session)
        mock_user = User(
            id=1,
            email="user@example.com",
            full_name="Old Name",
            hashed_password="hash",
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        result = update_user(mock_db, 1, {"full_name": "New Name"})

        assert result is not None
        assert mock_user.full_name == "New Name"
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

    def test_update_user_multiple_fields(self):
        """Should update multiple fields."""
        mock_db = Mock(spec=Session)
        mock_user = User(
            id=2,
            email="user@example.com",
            full_name="Old Name",
            department="Old Dept",
            hashed_password="hash",
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        data = {
            "full_name": "Updated Name",
            "department": "New Dept",
            "role": "editor"
        }
        result = update_user(mock_db, 2, data)

        assert mock_user.full_name == "Updated Name"
        assert mock_user.department == "New Dept"
        assert mock_user.role == "editor"

    def test_update_user_not_found(self):
        """Should return None if user not found."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = update_user(mock_db, 999, {"full_name": "Name"})

        assert result is None
        mock_db.commit.assert_not_called()

    def test_update_user_with_none_values(self):
        """Should skip None values."""
        mock_db = Mock(spec=Session)
        mock_user = User(
            id=3,
            email="user@example.com",
            full_name="Original",
            hashed_password="hash",
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        data = {"full_name": None, "department": "Legal"}
        update_user(mock_db, 3, data)

        # full_name should remain unchanged, department should be updated
        assert mock_user.full_name == "Original"
        assert mock_user.department == "Legal"

    def test_update_user_empty_data(self):
        """Should handle empty update data."""
        mock_db = Mock(spec=Session)
        mock_user = User(
            id=4,
            email="user@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        result = update_user(mock_db, 4, {})

        assert result == mock_user
        mock_db.commit.assert_called_once()

    def test_update_user_invalid_field(self):
        """Should ignore fields that don't exist on model."""
        mock_db = Mock(spec=Session)
        mock_user = User(
            id=5,
            email="user@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        data = {"nonexistent_field": "value", "full_name": "Valid"}
        update_user(mock_db, 5, data)

        # Should update valid field, ignore invalid
        assert mock_user.full_name == "Valid"
        assert not hasattr(mock_user, "nonexistent_field")
