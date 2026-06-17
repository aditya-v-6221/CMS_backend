"""
Shared pytest fixtures for the CMS backend test suite.
"""

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models.user import User
from app.models.contract import Contract

# ── Import all models so their tables are registered on Base.metadata ─────────
import app.models.audit_log       # noqa: F401  AuditLog
import app.models.workflow         # noqa: F401  ReviewAssignment, ApprovalChain, ContractComment
import app.models.external_access  # noqa: F401  ExternalAccessToken
import app.models.template         # noqa: F401  ContractTemplate
import app.models.version          # noqa: F401  ContractVersion, ContractChange


# ── In-memory SQLite engine (shared within a test session for speed) ───────────

@pytest.fixture(scope="function")
def in_memory_db():
    """
    Create a fresh in-memory SQLite database for each test function.
    All ORM tables are created before yielding the session.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )

    # Enable foreign-key enforcement in SQLite
    @event.listens_for(engine, "connect")
    def _set_fk_pragma(dbapi_conn, _):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    db = Session()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


# ── User fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
def mock_user():
    """A plain (transient) User object — not persisted to any DB."""
    return User(
        id=1,
        email="test@example.com",
        hashed_password="hashed_pw",
        role="editor",
        is_active=True,
        department="legal",
        full_name="Test User",
    )


@pytest.fixture
def mock_admin():
    """A plain (transient) admin User object."""
    return User(
        id=2,
        email="admin@example.com",
        hashed_password="hashed_pw",
        role="admin",
        is_active=True,
        full_name="Admin User",
    )


# ── Contract fixture ───────────────────────────────────────────────────────────

@pytest.fixture
def mock_contract():
    """A plain (transient) Contract object — not persisted to any DB."""
    return Contract(
        id=1,
        title="Test Contract",
        lifecycle_status="draft",
        owner_id=1,
        jurisdiction="US",
        file_path="uploads/test.pdf",
        original_filename="test.pdf",
        file_type="pdf",
    )
