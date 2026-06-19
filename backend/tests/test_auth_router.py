import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User
from app.services.auth_service import register_user


class TestRegisterEndpoint:
    """Test /auth/register endpoint."""

    def test_register_success(self, client: TestClient):
        response = client.post(
            "/auth/register",
            json={
                "email": "newuser@test.com",
                "password": "password123",
                "full_name": "New User",
                "department": "Engineering"
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@test.com"
        assert data["full_name"] == "New User"
        assert data["department"] == "Engineering"
        assert data["role"] == "viewer"
        assert "hashed_password" not in data

    def test_register_minimal_fields(self, client: TestClient):
        response = client.post(
            "/auth/register",
            json={"email": "minimal@test.com", "password": "pass123"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "minimal@test.com"

    def test_register_duplicate_email(self, client: TestClient, viewer_user: User):
        response = client.post(
            "/auth/register",
            json={"email": viewer_user.email, "password": "pass123"}
        )
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"]

    def test_register_invalid_email_format(self, client: TestClient):
        response = client.post(
            "/auth/register",
            json={"email": "notanemail", "password": "pass123"}
        )
        assert response.status_code == 422

    def test_register_missing_password(self, client: TestClient):
        response = client.post(
            "/auth/register",
            json={"email": "test@test.com"}
        )
        assert response.status_code == 422

    def test_register_empty_password(self, client: TestClient):
        response = client.post(
            "/auth/register",
            json={"email": "test@test.com", "password": ""}
        )
        assert response.status_code == 422


class TestLoginEndpoint:
    """Test /auth/login endpoint."""

    def test_login_success(self, client: TestClient, test_db: Session):
        register_user(test_db, email="login@test.com", password="correctpass")

        response = client.post(
            "/auth/login",
            data={"username": "login@test.com", "password": "correctpass"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data
        assert data["user"]["email"] == "login@test.com"

    def test_login_wrong_password(self, client: TestClient, viewer_user: User):
        response = client.post(
            "/auth/login",
            data={"username": viewer_user.email, "password": "wrongpassword"}
        )
        assert response.status_code == 401
        assert "Incorrect email or password" in response.json()["detail"]

    def test_login_nonexistent_user(self, client: TestClient):
        response = client.post(
            "/auth/login",
            data={"username": "notfound@test.com", "password": "anypass"}
        )
        assert response.status_code == 401

    def test_login_inactive_user(self, client: TestClient, test_db: Session, viewer_user: User):
        viewer_user.is_active = False
        test_db.commit()

        response = client.post(
            "/auth/login",
            data={"username": viewer_user.email, "password": "password123"}
        )
        assert response.status_code == 401

    def test_login_case_insensitive_email(self, client: TestClient, test_db: Session):
        register_user(test_db, email="test@example.com", password="pass123")

        response = client.post(
            "/auth/login",
            data={"username": "TEST@EXAMPLE.COM", "password": "pass123"}
        )
        assert response.status_code == 200


class TestMeEndpoint:
    """Test /auth/me endpoint."""

    def test_me_authenticated(self, client: TestClient, auth_headers_viewer: dict, viewer_user: User):
        response = client.get("/auth/me", headers=auth_headers_viewer)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == viewer_user.email
        assert data["role"] == viewer_user.role

    def test_me_unauthenticated(self, client: TestClient):
        response = client.get("/auth/me")
        assert response.status_code == 401

    def test_me_invalid_token(self, client: TestClient):
        response = client.get("/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
        assert response.status_code == 401


class TestListUsersEndpoint:
    """Test /auth/users endpoint."""

    def test_list_users_as_admin(
        self, client: TestClient, auth_headers_admin: dict, viewer_user: User, editor_user: User, admin_user: User
    ):
        response = client.get("/auth/users", headers=auth_headers_admin)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3

    def test_list_users_as_non_admin(self, client: TestClient, auth_headers_viewer: dict):
        response = client.get("/auth/users", headers=auth_headers_viewer)
        assert response.status_code == 403

    def test_list_users_unauthenticated(self, client: TestClient):
        response = client.get("/auth/users")
        assert response.status_code == 401

    def test_list_users_with_pagination(
        self, client: TestClient, auth_headers_admin: dict, viewer_user: User, editor_user: User, admin_user: User
    ):
        response = client.get("/auth/users?skip=1&limit=2", headers=auth_headers_admin)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2


class TestSearchUsersEndpoint:
    """Test /auth/users/search endpoint."""

    def test_search_users_authenticated(self, client: TestClient, auth_headers_viewer: dict, viewer_user: User):
        response = client.get(f"/auth/users/search?q={viewer_user.email}", headers=auth_headers_viewer)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["email"] == viewer_user.email

    def test_search_users_no_results(self, client: TestClient, auth_headers_viewer: dict):
        response = client.get("/auth/users/search?q=nonexistent", headers=auth_headers_viewer)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 0

    def test_search_users_unauthenticated(self, client: TestClient):
        response = client.get("/auth/users/search?q=test")
        assert response.status_code == 401


class TestUpdateUserEndpoint:
    """Test /auth/users/{user_id} PATCH endpoint."""

    def test_update_user_as_admin(self, client: TestClient, auth_headers_admin: dict, viewer_user: User):
        response = client.patch(
            f"/auth/users/{viewer_user.id}",
            json={"full_name": "Updated Name", "role": "editor"},
            headers=auth_headers_admin
        )
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Updated Name"
        assert data["role"] == "editor"

    def test_update_user_as_non_admin(self, client: TestClient, auth_headers_viewer: dict, editor_user: User):
        response = client.patch(
            f"/auth/users/{editor_user.id}",
            json={"full_name": "Hacked Name"},
            headers=auth_headers_viewer
        )
        assert response.status_code == 403

    def test_update_user_nonexistent(self, client: TestClient, auth_headers_admin: dict):
        response = client.patch(
            "/auth/users/99999",
            json={"full_name": "Test"},
            headers=auth_headers_admin
        )
        assert response.status_code == 404

    def test_update_user_partial_update(self, client: TestClient, auth_headers_admin: dict, viewer_user: User):
        original_email = viewer_user.email
        response = client.patch(
            f"/auth/users/{viewer_user.id}",
            json={"department": "Finance"},
            headers=auth_headers_admin
        )
        assert response.status_code == 200
        data = response.json()
        assert data["department"] == "Finance"
        assert data["email"] == original_email
