import os
import tempfile
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import create_access_token
from app.db import Base, get_db
from app.main import app
from app.models.user import User
from app.services.auth_service import register_user


@pytest.fixture(scope="function")
def test_db() -> Generator[Session, None, None]:
    """Create a fresh in-memory SQLite database for each test."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db: Session) -> TestClient:
    """FastAPI test client with overridden database dependency."""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def viewer_user(test_db: Session) -> User:
    """Create a test viewer user."""
    return register_user(
        test_db,
        email="viewer@test.com",
        password="password123",
        full_name="Test Viewer",
        department="Engineering"
    )


@pytest.fixture
def editor_user(test_db: Session) -> User:
    """Create a test editor user."""
    user = register_user(
        test_db,
        email="editor@test.com",
        password="password123",
        full_name="Test Editor",
        department="Sales"
    )
    user.role = "editor"
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def admin_user(test_db: Session) -> User:
    """Create a test admin user."""
    user = register_user(
        test_db,
        email="admin@test.com",
        password="password123",
        full_name="Test Admin",
        department="Legal"
    )
    user.role = "admin"
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def viewer_token(viewer_user: User) -> str:
    """Generate JWT token for viewer user."""
    return create_access_token({"sub": str(viewer_user.id)})


@pytest.fixture
def editor_token(editor_user: User) -> str:
    """Generate JWT token for editor user."""
    return create_access_token({"sub": str(editor_user.id)})


@pytest.fixture
def admin_token(admin_user: User) -> str:
    """Generate JWT token for admin user."""
    return create_access_token({"sub": str(admin_user.id)})


@pytest.fixture
def auth_headers_viewer(viewer_token: str) -> dict:
    """Authorization headers for viewer."""
    return {"Authorization": f"Bearer {viewer_token}"}


@pytest.fixture
def auth_headers_editor(editor_token: str) -> dict:
    """Authorization headers for editor."""
    return {"Authorization": f"Bearer {editor_token}"}


@pytest.fixture
def auth_headers_admin(admin_token: str) -> dict:
    """Authorization headers for admin."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def temp_upload_dir():
    """Create a temporary directory for file uploads."""
    with tempfile.TemporaryDirectory() as tmpdir:
        old_upload_dir = os.environ.get("UPLOAD_DIR")
        os.environ["UPLOAD_DIR"] = tmpdir
        yield tmpdir
        if old_upload_dir:
            os.environ["UPLOAD_DIR"] = old_upload_dir
        else:
            os.environ.pop("UPLOAD_DIR", None)
