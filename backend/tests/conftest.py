"""
Pytest configuration and shared fixtures for all test modules.
"""
import pytest
from unittest.mock import Mock
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.contract import Contract


@pytest.fixture
def mock_db():
    """Mock database session."""
    return Mock(spec=Session)


@pytest.fixture
def mock_user():
    """Mock user with viewer role."""
    return User(
        id=1,
        email="test@example.com",
        full_name="Test User",
        hashed_password="$2b$12$hashedhashed",
        role="viewer",
        department=None,
        is_active=True
    )


@pytest.fixture
def mock_admin():
    """Mock user with admin role."""
    return User(
        id=100,
        email="admin@example.com",
        full_name="Admin User",
        hashed_password="$2b$12$hashedhashed",
        role="admin",
        department=None,
        is_active=True
    )


@pytest.fixture
def mock_editor():
    """Mock user with editor role."""
    return User(
        id=50,
        email="editor@example.com",
        full_name="Editor User",
        hashed_password="$2b$12$hashedhashed",
        role="editor",
        department="Sales",
        is_active=True
    )


@pytest.fixture
def mock_contract():
    """Mock contract in draft status."""
    return Contract(
        id=1,
        original_filename="test.pdf",
        file_path="/path/to/test.pdf",
        file_type="pdf",
        file_size_bytes=1024,
        lifecycle_status="draft",
        title="Test Contract",
        description="Test description",
        contract_type="NDA",
        jurisdiction="IN",
        department="Legal",
        owner_id=1
    )
