import pytest
from sqlalchemy.orm import Session

from app.models.user import User
from app.services.auth_service import (
    register_user,
    authenticate_user,
    get_user_by_id,
    get_user_by_email,
    list_users,
    search_users,
    update_user,
)


class TestRegisterUser:
    """Test user registration."""

    def test_register_user_basic(self, test_db: Session):
        user = register_user(
            test_db,
            email="newuser@example.com",
            password="securepass"
        )
        assert user.id is not None
        assert user.email == "newuser@example.com"
        assert user.role == "viewer"
        assert user.is_active is True
        assert user.hashed_password != "securepass"

    def test_register_user_with_full_name(self, test_db: Session):
        user = register_user(
            test_db,
            email="john@example.com",
            password="pass123",
            full_name="John Doe"
        )
        assert user.full_name == "John Doe"

    def test_register_user_with_department(self, test_db: Session):
        user = register_user(
            test_db,
            email="sales@example.com",
            password="pass123",
            department="Sales"
        )
        assert user.department == "Sales"

    def test_register_user_email_lowercase(self, test_db: Session):
        user = register_user(
            test_db,
            email="UPPERCASE@EXAMPLE.COM",
            password="pass123"
        )
        assert user.email == "uppercase@example.com"

    def test_register_user_defaults_to_viewer_role(self, test_db: Session):
        user = register_user(
            test_db,
            email="test@example.com",
            password="pass123"
        )
        assert user.role == "viewer"


class TestAuthenticateUser:
    """Test user authentication."""

    def test_authenticate_user_correct_credentials(self, test_db: Session):
        register_user(test_db, email="auth@test.com", password="correctpass")
        user = authenticate_user(test_db, "auth@test.com", "correctpass")
        assert user is not None
        assert user.email == "auth@test.com"

    def test_authenticate_user_wrong_password(self, test_db: Session):
        register_user(test_db, email="auth@test.com", password="correctpass")
        user = authenticate_user(test_db, "auth@test.com", "wrongpass")
        assert user is None

    def test_authenticate_user_nonexistent_email(self, test_db: Session):
        user = authenticate_user(test_db, "nonexistent@test.com", "anypass")
        assert user is None

    def test_authenticate_user_inactive(self, test_db: Session):
        user = register_user(test_db, email="inactive@test.com", password="pass123")
        user.is_active = False
        test_db.commit()

        result = authenticate_user(test_db, "inactive@test.com", "pass123")
        assert result is None

    def test_authenticate_user_case_insensitive_email(self, test_db: Session):
        register_user(test_db, email="test@example.com", password="pass123")
        user = authenticate_user(test_db, "TEST@EXAMPLE.COM", "pass123")
        assert user is not None
        assert user.email == "test@example.com"

    def test_authenticate_user_empty_password(self, test_db: Session):
        register_user(test_db, email="test@example.com", password="")
        user = authenticate_user(test_db, "test@example.com", "")
        assert user is not None


class TestGetUserById:
    """Test fetching user by ID."""

    def test_get_user_by_id_exists(self, test_db: Session, viewer_user: User):
        user = get_user_by_id(test_db, viewer_user.id)
        assert user is not None
        assert user.id == viewer_user.id
        assert user.email == viewer_user.email

    def test_get_user_by_id_not_exists(self, test_db: Session):
        user = get_user_by_id(test_db, 99999)
        assert user is None

    def test_get_user_by_id_zero(self, test_db: Session):
        user = get_user_by_id(test_db, 0)
        assert user is None

    def test_get_user_by_id_negative(self, test_db: Session):
        user = get_user_by_id(test_db, -1)
        assert user is None


class TestGetUserByEmail:
    """Test fetching user by email."""

    def test_get_user_by_email_exists(self, test_db: Session, viewer_user: User):
        user = get_user_by_email(test_db, viewer_user.email)
        assert user is not None
        assert user.email == viewer_user.email

    def test_get_user_by_email_not_exists(self, test_db: Session):
        user = get_user_by_email(test_db, "notfound@example.com")
        assert user is None

    def test_get_user_by_email_case_insensitive(self, test_db: Session, viewer_user: User):
        user = get_user_by_email(test_db, viewer_user.email.upper())
        assert user is not None
        assert user.email == viewer_user.email

    def test_get_user_by_email_empty_string(self, test_db: Session):
        user = get_user_by_email(test_db, "")
        assert user is None


class TestListUsers:
    """Test listing users with pagination."""

    def test_list_users_empty_db(self, test_db: Session):
        users, total = list_users(test_db)
        assert users == []
        assert total == 0

    def test_list_users_single_user(self, test_db: Session, viewer_user: User):
        users, total = list_users(test_db)
        assert len(users) == 1
        assert total == 1
        assert users[0].id == viewer_user.id

    def test_list_users_multiple_users(
        self, test_db: Session, viewer_user: User, editor_user: User, admin_user: User
    ):
        users, total = list_users(test_db)
        assert len(users) == 3
        assert total == 3

    def test_list_users_with_skip(
        self, test_db: Session, viewer_user: User, editor_user: User, admin_user: User
    ):
        users, total = list_users(test_db, skip=1)
        assert len(users) == 2
        assert total == 3

    def test_list_users_with_limit(
        self, test_db: Session, viewer_user: User, editor_user: User, admin_user: User
    ):
        users, total = list_users(test_db, limit=2)
        assert len(users) == 2
        assert total == 3

    def test_list_users_skip_exceeds_total(self, test_db: Session, viewer_user: User):
        users, total = list_users(test_db, skip=10)
        assert len(users) == 0
        assert total == 1

    def test_list_users_zero_limit(self, test_db: Session, viewer_user: User):
        users, total = list_users(test_db, limit=0)
        assert len(users) == 0
        assert total == 1


class TestSearchUsers:
    """Test user search functionality."""

    def test_search_users_by_email(self, test_db: Session):
        register_user(test_db, email="john.doe@example.com", password="pass")
        register_user(test_db, email="jane.smith@example.com", password="pass")

        results = search_users(test_db, "john")
        assert len(results) == 1
        assert results[0].email == "john.doe@example.com"

    def test_search_users_by_full_name(self, test_db: Session):
        register_user(test_db, email="user1@example.com", password="pass", full_name="Alice Wonder")
        register_user(test_db, email="user2@example.com", password="pass", full_name="Bob Builder")

        results = search_users(test_db, "Alice")
        assert len(results) == 1
        assert results[0].full_name == "Alice Wonder"

    def test_search_users_case_insensitive(self, test_db: Session):
        register_user(test_db, email="test@example.com", password="pass", full_name="Test User")

        results = search_users(test_db, "TEST")
        assert len(results) == 1

    def test_search_users_partial_match(self, test_db: Session):
        register_user(test_db, email="testing@example.com", password="pass")

        results = search_users(test_db, "est")
        assert len(results) == 1

    def test_search_users_no_match(self, test_db: Session, viewer_user: User):
        results = search_users(test_db, "nonexistent")
        assert len(results) == 0

    def test_search_users_empty_query(self, test_db: Session, viewer_user: User):
        results = search_users(test_db, "")
        assert len(results) == 1

    def test_search_users_limit_20(self, test_db: Session):
        for i in range(25):
            register_user(test_db, email=f"user{i}@example.com", password="pass")

        results = search_users(test_db, "user")
        assert len(results) == 20


class TestUpdateUser:
    """Test user update functionality."""

    def test_update_user_full_name(self, test_db: Session, viewer_user: User):
        updated = update_user(test_db, viewer_user.id, {"full_name": "Updated Name"})
        assert updated is not None
        assert updated.full_name == "Updated Name"

    def test_update_user_department(self, test_db: Session, viewer_user: User):
        updated = update_user(test_db, viewer_user.id, {"department": "Finance"})
        assert updated.department == "Finance"

    def test_update_user_role(self, test_db: Session, viewer_user: User):
        updated = update_user(test_db, viewer_user.id, {"role": "editor"})
        assert updated.role == "editor"

    def test_update_user_is_active(self, test_db: Session, viewer_user: User):
        updated = update_user(test_db, viewer_user.id, {"is_active": False})
        assert updated.is_active is False

    def test_update_user_multiple_fields(self, test_db: Session, viewer_user: User):
        updated = update_user(
            test_db,
            viewer_user.id,
            {"full_name": "New Name", "department": "HR", "role": "admin"}
        )
        assert updated.full_name == "New Name"
        assert updated.department == "HR"
        assert updated.role == "admin"

    def test_update_user_nonexistent_id(self, test_db: Session):
        updated = update_user(test_db, 99999, {"full_name": "Test"})
        assert updated is None

    def test_update_user_empty_data(self, test_db: Session, viewer_user: User):
        original_name = viewer_user.full_name
        updated = update_user(test_db, viewer_user.id, {})
        assert updated.full_name == original_name

    def test_update_user_none_values_ignored(self, test_db: Session, viewer_user: User):
        original_name = viewer_user.full_name
        updated = update_user(test_db, viewer_user.id, {"full_name": None, "department": "Sales"})
        assert updated.full_name == original_name
        assert updated.department == "Sales"
