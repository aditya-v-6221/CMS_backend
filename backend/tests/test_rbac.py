import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.rbac import get_current_user, require_role, get_contract_with_access
from app.core.security import create_access_token
from app.models.user import User
from app.models.contract import Contract
from app.models.workflow import ReviewAssignment, ApprovalChain


class TestGetCurrentUser:
    """Test current user authentication from JWT."""

    def test_get_current_user_valid_token(self, test_db: Session, viewer_user: User, viewer_token: str):
        user = get_current_user(viewer_token, test_db)
        assert user.id == viewer_user.id
        assert user.email == viewer_user.email

    def test_get_current_user_invalid_token(self, test_db: Session):
        with pytest.raises(HTTPException) as exc_info:
            get_current_user("invalid.token.here", test_db)
        assert exc_info.value.status_code == 401
        assert "Could not validate credentials" in exc_info.value.detail

    def test_get_current_user_missing_sub_claim(self, test_db: Session):
        token = create_access_token({"email": "test@test.com"})
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(token, test_db)
        assert exc_info.value.status_code == 401

    def test_get_current_user_nonexistent_user_id(self, test_db: Session):
        token = create_access_token({"sub": "99999"})
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(token, test_db)
        assert exc_info.value.status_code == 401

    def test_get_current_user_inactive_user(self, test_db: Session, viewer_user: User):
        viewer_user.is_active = False
        test_db.commit()

        token = create_access_token({"sub": str(viewer_user.id)})
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(token, test_db)
        assert exc_info.value.status_code == 401


class TestRequireRole:
    """Test role-based access control."""

    def test_require_role_single_allowed_match(self, viewer_user: User):
        dep = require_role("viewer")
        result = dep(viewer_user)
        assert result.id == viewer_user.id

    def test_require_role_multiple_allowed_match(self, editor_user: User):
        dep = require_role("viewer", "editor", "admin")
        result = dep(editor_user)
        assert result.id == editor_user.id

    def test_require_role_denied(self, viewer_user: User):
        dep = require_role("admin")
        with pytest.raises(HTTPException) as exc_info:
            dep(viewer_user)
        assert exc_info.value.status_code == 403
        assert "not permitted" in exc_info.value.detail

    def test_require_role_admin_only(self, admin_user: User):
        dep = require_role("admin")
        result = dep(admin_user)
        assert result.id == admin_user.id

    def test_require_role_editor_or_above_with_viewer(self, viewer_user: User):
        dep = require_role("editor", "admin")
        with pytest.raises(HTTPException) as exc_info:
            dep(viewer_user)
        assert exc_info.value.status_code == 403


class TestGetContractWithAccess:
    """Test contract access control logic."""

    @pytest.fixture
    def sample_contract(self, test_db: Session, viewer_user: User) -> Contract:
        contract = Contract(
            original_filename="test.pdf",
            file_path="/tmp/test.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            owner_id=viewer_user.id,
            department="Engineering"
        )
        test_db.add(contract)
        test_db.commit()
        test_db.refresh(contract)
        return contract

    def test_admin_has_access_to_any_contract(
        self, test_db: Session, admin_user: User, sample_contract: Contract
    ):
        contract = get_contract_with_access(test_db, sample_contract.id, admin_user)
        assert contract.id == sample_contract.id

    def test_owner_has_access_to_own_contract(
        self, test_db: Session, viewer_user: User, sample_contract: Contract
    ):
        contract = get_contract_with_access(test_db, sample_contract.id, viewer_user)
        assert contract.id == sample_contract.id

    def test_non_owner_denied_access(
        self, test_db: Session, editor_user: User, sample_contract: Contract
    ):
        with pytest.raises(HTTPException) as exc_info:
            get_contract_with_access(test_db, sample_contract.id, editor_user)
        assert exc_info.value.status_code == 403
        assert "Access denied" in exc_info.value.detail

    def test_same_department_has_access(
        self, test_db: Session, viewer_user: User, sample_contract: Contract
    ):
        dept_user = User(
            email="dept@test.com",
            hashed_password="hashed",
            role="viewer",
            department="Engineering",
            is_active=True
        )
        test_db.add(dept_user)
        test_db.commit()
        test_db.refresh(dept_user)

        contract = get_contract_with_access(test_db, sample_contract.id, dept_user)
        assert contract.id == sample_contract.id

    def test_different_department_denied(
        self, test_db: Session, sample_contract: Contract
    ):
        other_dept_user = User(
            email="other@test.com",
            hashed_password="hashed",
            role="viewer",
            department="Sales",
            is_active=True
        )
        test_db.add(other_dept_user)
        test_db.commit()
        test_db.refresh(other_dept_user)

        with pytest.raises(HTTPException) as exc_info:
            get_contract_with_access(test_db, sample_contract.id, other_dept_user)
        assert exc_info.value.status_code == 403

    def test_assigned_reviewer_has_access(
        self, test_db: Session, editor_user: User, sample_contract: Contract
    ):
        assignment = ReviewAssignment(
            contract_id=sample_contract.id,
            reviewer_id=editor_user.id,
            review_order=1,
            status="pending"
        )
        test_db.add(assignment)
        test_db.commit()

        contract = get_contract_with_access(test_db, sample_contract.id, editor_user)
        assert contract.id == sample_contract.id

    def test_assigned_approver_has_access(
        self, test_db: Session, editor_user: User, sample_contract: Contract
    ):
        approval = ApprovalChain(
            contract_id=sample_contract.id,
            approver_id=editor_user.id,
            approval_order=1,
            status="pending"
        )
        test_db.add(approval)
        test_db.commit()

        contract = get_contract_with_access(test_db, sample_contract.id, editor_user)
        assert contract.id == sample_contract.id

    def test_contract_not_found(self, test_db: Session, admin_user: User):
        with pytest.raises(HTTPException) as exc_info:
            get_contract_with_access(test_db, 99999, admin_user)
        assert exc_info.value.status_code == 404
        assert "Contract not found" in exc_info.value.detail

    def test_null_department_no_department_match(
        self, test_db: Session, viewer_user: User, sample_contract: Contract
    ):
        sample_contract.department = None
        test_db.commit()

        no_dept_user = User(
            email="nodept@test.com",
            hashed_password="hashed",
            role="viewer",
            department=None,
            is_active=True
        )
        test_db.add(no_dept_user)
        test_db.commit()
        test_db.refresh(no_dept_user)

        with pytest.raises(HTTPException) as exc_info:
            get_contract_with_access(test_db, sample_contract.id, no_dept_user)
        assert exc_info.value.status_code == 403
