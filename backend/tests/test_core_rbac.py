"""
Unit tests for app.core.rbac module.
Tests authentication, authorization, and access control functions.
"""
import pytest
from unittest.mock import Mock, MagicMock
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.rbac import (
    get_current_user,
    require_role,
    get_contract_with_access,
    require_editor_or_above,
    require_admin,
)
from app.models.user import User
from app.models.contract import Contract
from app.models.workflow import ReviewAssignment, ApprovalChain


class TestGetCurrentUser:
    """Test get_current_user dependency."""

    def test_get_current_user_valid_token(self):
        """Valid token should return user."""
        mock_db = Mock(spec=Session)
        mock_user = User(
            id=1,
            email="test@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_user
        mock_db.query.return_value = mock_query

        # Mock decode to return valid payload
        from app.core import security
        original_decode = security.decode_access_token
        security.decode_access_token = Mock(return_value={"sub": "1"})

        try:
            result = get_current_user(token="valid_token", db=mock_db)
            assert result == mock_user
        finally:
            security.decode_access_token = original_decode

    def test_get_current_user_missing_sub(self):
        """Token without 'sub' should raise 401."""
        mock_db = Mock(spec=Session)

        from app.core import security
        original_decode = security.decode_access_token
        security.decode_access_token = Mock(return_value={})

        try:
            with pytest.raises(HTTPException) as exc_info:
                get_current_user(token="token_without_sub", db=mock_db)
            assert exc_info.value.status_code == 401
            assert "Could not validate credentials" in exc_info.value.detail
        finally:
            security.decode_access_token = original_decode

    def test_get_current_user_invalid_token(self):
        """Invalid token should raise 401."""
        mock_db = Mock(spec=Session)

        from app.core import security
        from jose import JWTError
        original_decode = security.decode_access_token
        security.decode_access_token = Mock(side_effect=JWTError())

        try:
            with pytest.raises(HTTPException) as exc_info:
                get_current_user(token="invalid_token", db=mock_db)
            assert exc_info.value.status_code == 401
        finally:
            security.decode_access_token = original_decode

    def test_get_current_user_nonexistent(self):
        """Non-existent user should raise 401."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        from app.core import security
        original_decode = security.decode_access_token
        security.decode_access_token = Mock(return_value={"sub": "999"})

        try:
            with pytest.raises(HTTPException) as exc_info:
                get_current_user(token="valid_token", db=mock_db)
            assert exc_info.value.status_code == 401
        finally:
            security.decode_access_token = original_decode

    def test_get_current_user_inactive(self):
        """Inactive user should raise 401."""
        mock_db = Mock(spec=Session)
        mock_user = User(
            id=1,
            email="inactive@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=False
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None  # is_active filter excludes
        mock_db.query.return_value = mock_query

        from app.core import security
        original_decode = security.decode_access_token
        security.decode_access_token = Mock(return_value={"sub": "1"})

        try:
            with pytest.raises(HTTPException) as exc_info:
                get_current_user(token="valid_token", db=mock_db)
            assert exc_info.value.status_code == 401
        finally:
            security.decode_access_token = original_decode


class TestRequireRole:
    """Test require_role dependency factory."""

    def test_require_role_single_allowed(self):
        """User with allowed role should pass."""
        mock_user = User(
            id=1,
            email="admin@example.com",
            hashed_password="hash",
            role="admin",
            is_active=True
        )

        dep = require_role("admin")
        result = dep(current_user=mock_user)
        assert result == mock_user

    def test_require_role_multiple_allowed(self):
        """User with any allowed role should pass."""
        mock_user_editor = User(
            id=2,
            email="editor@example.com",
            hashed_password="hash",
            role="editor",
            is_active=True
        )
        mock_user_admin = User(
            id=3,
            email="admin@example.com",
            hashed_password="hash",
            role="admin",
            is_active=True
        )

        dep = require_role("editor", "admin")
        assert dep(current_user=mock_user_editor) == mock_user_editor
        assert dep(current_user=mock_user_admin) == mock_user_admin

    def test_require_role_forbidden(self):
        """User without allowed role should raise 403."""
        mock_user = User(
            id=4,
            email="viewer@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True
        )

        dep = require_role("admin")
        with pytest.raises(HTTPException) as exc_info:
            dep(current_user=mock_user)

        assert exc_info.value.status_code == 403
        assert "viewer" in exc_info.value.detail
        assert "not permitted" in exc_info.value.detail

    def test_require_editor_or_above_editor(self):
        """Editor should have editor_or_above access."""
        mock_user = User(
            id=5,
            email="editor@example.com",
            hashed_password="hash",
            role="editor",
            is_active=True
        )

        result = require_editor_or_above(current_user=mock_user)
        assert result == mock_user

    def test_require_editor_or_above_admin(self):
        """Admin should have editor_or_above access."""
        mock_user = User(
            id=6,
            email="admin@example.com",
            hashed_password="hash",
            role="admin",
            is_active=True
        )

        result = require_editor_or_above(current_user=mock_user)
        assert result == mock_user

    def test_require_editor_or_above_viewer_forbidden(self):
        """Viewer should not have editor_or_above access."""
        mock_user = User(
            id=7,
            email="viewer@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True
        )

        with pytest.raises(HTTPException) as exc_info:
            require_editor_or_above(current_user=mock_user)
        assert exc_info.value.status_code == 403

    def test_require_admin_allowed(self):
        """Admin should pass admin check."""
        mock_user = User(
            id=8,
            email="admin@example.com",
            hashed_password="hash",
            role="admin",
            is_active=True
        )

        result = require_admin(current_user=mock_user)
        assert result == mock_user

    def test_require_admin_forbidden(self):
        """Non-admin should fail admin check."""
        mock_user = User(
            id=9,
            email="editor@example.com",
            hashed_password="hash",
            role="editor",
            is_active=True
        )

        with pytest.raises(HTTPException) as exc_info:
            require_admin(current_user=mock_user)
        assert exc_info.value.status_code == 403


class TestGetContractWithAccess:
    """Test get_contract_with_access function."""

    def test_get_contract_not_found(self):
        """Non-existent contract should raise 404."""
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        mock_user = User(id=1, email="user@example.com", hashed_password="hash", role="viewer", is_active=True)

        with pytest.raises(HTTPException) as exc_info:
            get_contract_with_access(mock_db, 999, mock_user)
        assert exc_info.value.status_code == 404
        assert "Contract not found" in exc_info.value.detail

    def test_get_contract_admin_access(self):
        """Admin should have unrestricted access to any contract."""
        mock_db = Mock(spec=Session)
        mock_contract = Contract(
            id=1,
            original_filename="test.pdf",
            file_path="/path/to/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            owner_id=99
        )

        # First query returns contract
        mock_query_contract = Mock()
        mock_query_contract.filter.return_value.first.return_value = mock_contract

        mock_db.query.return_value = mock_query_contract

        mock_user = User(id=1, email="admin@example.com", hashed_password="hash", role="admin", is_active=True)

        result = get_contract_with_access(mock_db, 1, mock_user)
        assert result == mock_contract

    def test_get_contract_owner_access(self):
        """Owner should have access to their own contract."""
        mock_db = Mock(spec=Session)
        mock_contract = Contract(
            id=2,
            original_filename="test.pdf",
            file_path="/path/to/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            owner_id=10
        )

        mock_query_contract = Mock()
        mock_query_contract.filter.return_value.first.return_value = mock_contract
        mock_db.query.return_value = mock_query_contract

        mock_user = User(id=10, email="owner@example.com", hashed_password="hash", role="editor", is_active=True)

        result = get_contract_with_access(mock_db, 2, mock_user)
        assert result == mock_contract

    def test_get_contract_department_access(self):
        """User in same department should have access."""
        mock_db = Mock(spec=Session)
        mock_contract = Contract(
            id=3,
            original_filename="test.pdf",
            file_path="/path/to/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            owner_id=99,
            department="Legal"
        )

        mock_query_contract = Mock()
        mock_query_contract.filter.return_value.first.return_value = mock_contract
        mock_db.query.return_value = mock_query_contract

        mock_user = User(
            id=20,
            email="user@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True,
            department="Legal"
        )

        result = get_contract_with_access(mock_db, 3, mock_user)
        assert result == mock_contract

    def test_get_contract_department_case_insensitive(self):
        """Department matching should be case-insensitive."""
        mock_db = Mock(spec=Session)
        mock_contract = Contract(
            id=4,
            original_filename="test.pdf",
            file_path="/path/to/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            owner_id=99,
            department="LEGAL"
        )

        mock_query_contract = Mock()
        mock_query_contract.filter.return_value.first.return_value = mock_contract
        mock_db.query.return_value = mock_query_contract

        mock_user = User(
            id=21,
            email="user@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True,
            department="legal"
        )

        result = get_contract_with_access(mock_db, 4, mock_user)
        assert result == mock_contract

    def test_get_contract_reviewer_access(self):
        """Assigned reviewer should have access."""
        mock_db = Mock(spec=Session)
        mock_contract = Contract(
            id=5,
            original_filename="test.pdf",
            file_path="/path/to/file.pdf",
            file_type="pdf",
            lifecycle_status="review",
            owner_id=99
        )

        queries = []

        def query_side_effect(model):
            mock_query = Mock()
            if model == Contract:
                mock_query.filter.return_value.first.return_value = mock_contract
            elif model == ReviewAssignment:
                # Reviewer is assigned
                mock_query.filter.return_value.first.return_value = Mock()
            else:
                mock_query.filter.return_value.first.return_value = None
            queries.append(model)
            return mock_query

        mock_db.query.side_effect = query_side_effect

        mock_user = User(id=30, email="reviewer@example.com", hashed_password="hash", role="viewer", is_active=True)

        result = get_contract_with_access(mock_db, 5, mock_user)
        assert result == mock_contract

    def test_get_contract_approver_access(self):
        """Assigned approver should have access."""
        mock_db = Mock(spec=Session)
        mock_contract = Contract(
            id=6,
            original_filename="test.pdf",
            file_path="/path/to/file.pdf",
            file_type="pdf",
            lifecycle_status="approval",
            owner_id=99
        )

        queries = []

        def query_side_effect(model):
            mock_query = Mock()
            if model == Contract:
                mock_query.filter.return_value.first.return_value = mock_contract
            elif model == ApprovalChain:
                # Approver is assigned
                mock_query.filter.return_value.first.return_value = Mock()
            else:
                mock_query.filter.return_value.first.return_value = None
            queries.append(model)
            return mock_query

        mock_db.query.side_effect = query_side_effect

        mock_user = User(id=40, email="approver@example.com", hashed_password="hash", role="viewer", is_active=True)

        result = get_contract_with_access(mock_db, 6, mock_user)
        assert result == mock_contract

    def test_get_contract_no_access(self):
        """User without any access grant should raise 403."""
        mock_db = Mock(spec=Session)
        mock_contract = Contract(
            id=7,
            original_filename="test.pdf",
            file_path="/path/to/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            owner_id=99,
            department="Finance"
        )

        def query_side_effect(model):
            mock_query = Mock()
            if model == Contract:
                mock_query.filter.return_value.first.return_value = mock_contract
            else:
                # No reviewer or approver assignment
                mock_query.filter.return_value.first.return_value = None
            return mock_query

        mock_db.query.side_effect = query_side_effect

        mock_user = User(
            id=50,
            email="outsider@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True,
            department="Legal"
        )

        with pytest.raises(HTTPException) as exc_info:
            get_contract_with_access(mock_db, 7, mock_user)

        assert exc_info.value.status_code == 403
        assert "Access denied" in exc_info.value.detail

    def test_get_contract_no_department_no_access(self):
        """User without department should not get department access."""
        mock_db = Mock(spec=Session)
        mock_contract = Contract(
            id=8,
            original_filename="test.pdf",
            file_path="/path/to/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            owner_id=99,
            department="Legal"
        )

        def query_side_effect(model):
            mock_query = Mock()
            if model == Contract:
                mock_query.filter.return_value.first.return_value = mock_contract
            else:
                mock_query.filter.return_value.first.return_value = None
            return mock_query

        mock_db.query.side_effect = query_side_effect

        mock_user = User(
            id=60,
            email="nodept@example.com",
            hashed_password="hash",
            role="viewer",
            is_active=True,
            department=None
        )

        with pytest.raises(HTTPException) as exc_info:
            get_contract_with_access(mock_db, 8, mock_user)
        assert exc_info.value.status_code == 403
