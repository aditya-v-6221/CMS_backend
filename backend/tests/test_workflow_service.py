import pytest
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.contract import Contract
from app.models.user import User
from app.models.workflow import ReviewAssignment, ApprovalChain, ContractComment
from app.services.workflow_service import (
    submit_for_review,
    submit_for_approval,
    approve_contract,
    reject_contract,
    mark_executed,
    mark_expired,
    terminate,
    assign_reviewers,
    remove_reviewer,
    get_reviewers,
    record_review_decision,
    add_comment,
    get_comments,
    resolve_comment,
)


@pytest.fixture
def draft_contract(test_db: Session, viewer_user: User) -> Contract:
    contract = Contract(
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        file_type="pdf",
        lifecycle_status="draft",
        owner_id=viewer_user.id
    )
    test_db.add(contract)
    test_db.commit()
    test_db.refresh(contract)
    return contract


@pytest.fixture
def review_contract(test_db: Session, viewer_user: User, editor_user: User) -> Contract:
    contract = Contract(
        original_filename="review.pdf",
        file_path="/tmp/review.pdf",
        file_type="pdf",
        lifecycle_status="review",
        owner_id=viewer_user.id
    )
    test_db.add(contract)
    test_db.commit()
    test_db.refresh(contract)

    assignment = ReviewAssignment(
        contract_id=contract.id,
        reviewer_id=editor_user.id,
        review_order=1,
        status="pending"
    )
    test_db.add(assignment)
    test_db.commit()
    return contract


class TestSubmitForReview:
    """Test submitting draft contract for review."""

    def test_submit_for_review_success(
        self, test_db: Session, draft_contract: Contract, editor_user: User
    ):
        assign_reviewers(
            test_db,
            draft_contract,
            [{"user_id": editor_user.id, "review_order": 1}],
            draft_contract.owner_id
        )

        result = submit_for_review(test_db, draft_contract, draft_contract.owner_id)
        assert result.lifecycle_status == "review"

    def test_submit_for_review_without_reviewers(
        self, test_db: Session, draft_contract: Contract
    ):
        with pytest.raises(HTTPException) as exc_info:
            submit_for_review(test_db, draft_contract, draft_contract.owner_id)
        assert exc_info.value.status_code == 422
        assert "at least one reviewer" in exc_info.value.detail.lower()

    def test_submit_for_review_wrong_status(
        self, test_db: Session, review_contract: Contract
    ):
        with pytest.raises(HTTPException) as exc_info:
            submit_for_review(test_db, review_contract, review_contract.owner_id)
        assert exc_info.value.status_code == 422


class TestRecordReviewDecision:
    """Test reviewer approval/rejection."""

    def test_record_review_decision_approved(
        self, test_db: Session, review_contract: Contract, editor_user: User
    ):
        result = record_review_decision(
            test_db,
            review_contract,
            editor_user.id,
            "approved",
            "Looks good"
        )
        assert result.lifecycle_status == "approval"

        assignment = test_db.query(ReviewAssignment).filter(
            ReviewAssignment.contract_id == review_contract.id,
            ReviewAssignment.reviewer_id == editor_user.id
        ).first()
        assert assignment.status == "approved"
        assert assignment.comments == "Looks good"

    def test_record_review_decision_rejected(
        self, test_db: Session, review_contract: Contract, editor_user: User
    ):
        result = record_review_decision(
            test_db,
            review_contract,
            editor_user.id,
            "rejected",
            "Needs changes"
        )
        assert result.lifecycle_status == "draft"

    def test_record_review_decision_not_assigned(
        self, test_db: Session, review_contract: Contract, admin_user: User
    ):
        with pytest.raises(HTTPException) as exc_info:
            record_review_decision(
                test_db,
                review_contract,
                admin_user.id,
                "approved",
                None
            )
        assert exc_info.value.status_code == 403

    def test_record_review_decision_invalid_decision(
        self, test_db: Session, review_contract: Contract, editor_user: User
    ):
        with pytest.raises(HTTPException) as exc_info:
            record_review_decision(
                test_db,
                review_contract,
                editor_user.id,
                "invalid",
                None
            )
        assert exc_info.value.status_code == 422

    def test_record_review_decision_wrong_status(
        self, test_db: Session, draft_contract: Contract, editor_user: User
    ):
        assignment = ReviewAssignment(
            contract_id=draft_contract.id,
            reviewer_id=editor_user.id,
            review_order=1,
            status="pending"
        )
        test_db.add(assignment)
        test_db.commit()

        with pytest.raises(HTTPException) as exc_info:
            record_review_decision(
                test_db,
                draft_contract,
                editor_user.id,
                "approved",
                None
            )
        assert exc_info.value.status_code == 422


class TestApproveContract:
    """Test admin approval."""

    @pytest.fixture
    def approval_contract(self, test_db: Session, viewer_user: User) -> Contract:
        contract = Contract(
            original_filename="approval.pdf",
            file_path="/tmp/approval.pdf",
            file_type="pdf",
            lifecycle_status="approval",
            owner_id=viewer_user.id
        )
        test_db.add(contract)
        test_db.commit()
        test_db.refresh(contract)
        return contract

    def test_approve_contract_success(
        self, test_db: Session, approval_contract: Contract, admin_user: User
    ):
        result = approve_contract(
            test_db,
            approval_contract,
            admin_user.id,
            "Approved for signing"
        )
        assert result.lifecycle_status == "pending_signature"

    def test_approve_contract_wrong_status(
        self, test_db: Session, draft_contract: Contract, admin_user: User
    ):
        with pytest.raises(HTTPException) as exc_info:
            approve_contract(test_db, draft_contract, admin_user.id, None)
        assert exc_info.value.status_code == 422


class TestRejectContract:
    """Test admin rejection."""

    @pytest.fixture
    def approval_contract(self, test_db: Session, viewer_user: User) -> Contract:
        contract = Contract(
            original_filename="approval.pdf",
            file_path="/tmp/approval.pdf",
            file_type="pdf",
            lifecycle_status="approval",
            owner_id=viewer_user.id
        )
        test_db.add(contract)
        test_db.commit()
        test_db.refresh(contract)
        return contract

    def test_reject_contract_success(
        self, test_db: Session, approval_contract: Contract, admin_user: User
    ):
        result = reject_contract(
            test_db,
            approval_contract,
            admin_user.id,
            "Needs revision"
        )
        assert result.lifecycle_status == "draft"

    def test_reject_contract_wrong_status(
        self, test_db: Session, draft_contract: Contract, admin_user: User
    ):
        with pytest.raises(HTTPException) as exc_info:
            reject_contract(test_db, draft_contract, admin_user.id, None)
        assert exc_info.value.status_code == 422


class TestMarkExecuted:
    """Test marking contract as executed."""

    @pytest.fixture
    def pending_sig_contract(self, test_db: Session, viewer_user: User) -> Contract:
        contract = Contract(
            original_filename="pending.pdf",
            file_path="/tmp/pending.pdf",
            file_type="pdf",
            lifecycle_status="pending_signature",
            owner_id=viewer_user.id
        )
        test_db.add(contract)
        test_db.commit()
        test_db.refresh(contract)
        return contract

    def test_mark_executed_success(
        self, test_db: Session, pending_sig_contract: Contract, admin_user: User
    ):
        result = mark_executed(test_db, pending_sig_contract, admin_user.id)
        assert result.lifecycle_status == "executed"

    def test_mark_executed_wrong_status(
        self, test_db: Session, draft_contract: Contract, admin_user: User
    ):
        with pytest.raises(HTTPException) as exc_info:
            mark_executed(test_db, draft_contract, admin_user.id)
        assert exc_info.value.status_code == 422


class TestMarkExpired:
    """Test marking contract as expired."""

    @pytest.fixture
    def executed_contract(self, test_db: Session, viewer_user: User) -> Contract:
        contract = Contract(
            original_filename="executed.pdf",
            file_path="/tmp/executed.pdf",
            file_type="pdf",
            lifecycle_status="executed",
            owner_id=viewer_user.id
        )
        test_db.add(contract)
        test_db.commit()
        test_db.refresh(contract)
        return contract

    def test_mark_expired_success(
        self, test_db: Session, executed_contract: Contract, admin_user: User
    ):
        result = mark_expired(test_db, executed_contract, admin_user.id)
        assert result.lifecycle_status == "expired"

    def test_mark_expired_wrong_status(
        self, test_db: Session, draft_contract: Contract, admin_user: User
    ):
        with pytest.raises(HTTPException) as exc_info:
            mark_expired(test_db, draft_contract, admin_user.id)
        assert exc_info.value.status_code == 422


class TestTerminate:
    """Test contract termination."""

    def test_terminate_from_executed(
        self, test_db: Session, viewer_user: User, admin_user: User
    ):
        contract = Contract(
            original_filename="test.pdf",
            file_path="/tmp/test.pdf",
            file_type="pdf",
            lifecycle_status="executed",
            owner_id=viewer_user.id
        )
        test_db.add(contract)
        test_db.commit()
        test_db.refresh(contract)

        result = terminate(test_db, contract, admin_user.id)
        assert result.lifecycle_status == "terminated"


class TestAssignReviewers:
    """Test reviewer assignment."""

    def test_assign_reviewers_to_draft(
        self, test_db: Session, draft_contract: Contract, editor_user: User
    ):
        assignments = [{"user_id": editor_user.id, "review_order": 1}]
        result = assign_reviewers(
            test_db,
            draft_contract,
            assignments,
            draft_contract.owner_id
        )
        assert len(result) == 1
        assert result[0].reviewer_id == editor_user.id

    def test_assign_reviewers_duplicate_updates_order(
        self, test_db: Session, draft_contract: Contract, editor_user: User
    ):
        assignments = [{"user_id": editor_user.id, "review_order": 1}]
        assign_reviewers(test_db, draft_contract, assignments, draft_contract.owner_id)

        updated_assignments = [{"user_id": editor_user.id, "review_order": 2}]
        result = assign_reviewers(
            test_db,
            draft_contract,
            updated_assignments,
            draft_contract.owner_id
        )
        assert result[0].review_order == 2

    def test_assign_reviewers_wrong_status(
        self, test_db: Session, viewer_user: User, editor_user: User
    ):
        contract = Contract(
            original_filename="test.pdf",
            file_path="/tmp/test.pdf",
            file_type="pdf",
            lifecycle_status="executed",
            owner_id=viewer_user.id
        )
        test_db.add(contract)
        test_db.commit()

        with pytest.raises(HTTPException) as exc_info:
            assign_reviewers(
                test_db,
                contract,
                [{"user_id": editor_user.id}],
                viewer_user.id
            )
        assert exc_info.value.status_code == 422


class TestRemoveReviewer:
    """Test reviewer removal."""

    def test_remove_reviewer_success(
        self, test_db: Session, review_contract: Contract, editor_user: User
    ):
        remove_reviewer(
            test_db,
            review_contract,
            editor_user.id,
            review_contract.owner_id
        )

        assignment = test_db.query(ReviewAssignment).filter(
            ReviewAssignment.contract_id == review_contract.id,
            ReviewAssignment.reviewer_id == editor_user.id
        ).first()
        assert assignment is None

    def test_remove_reviewer_not_found(
        self, test_db: Session, draft_contract: Contract, editor_user: User
    ):
        with pytest.raises(HTTPException) as exc_info:
            remove_reviewer(
                test_db,
                draft_contract,
                editor_user.id,
                draft_contract.owner_id
            )
        assert exc_info.value.status_code == 404


class TestGetReviewers:
    """Test reviewer listing."""

    def test_get_reviewers_empty(self, test_db: Session, draft_contract: Contract):
        reviewers = get_reviewers(test_db, draft_contract.id)
        assert len(reviewers) == 0

    def test_get_reviewers_ordered(
        self, test_db: Session, draft_contract: Contract, editor_user: User, admin_user: User
    ):
        assign_reviewers(
            test_db,
            draft_contract,
            [
                {"user_id": admin_user.id, "review_order": 2},
                {"user_id": editor_user.id, "review_order": 1}
            ],
            draft_contract.owner_id
        )

        reviewers = get_reviewers(test_db, draft_contract.id)
        assert len(reviewers) == 2
        assert reviewers[0].reviewer_id == editor_user.id
        assert reviewers[1].reviewer_id == admin_user.id


class TestComments:
    """Test contract comments."""

    def test_add_comment_success(
        self, test_db: Session, draft_contract: Contract, viewer_user: User
    ):
        comment = add_comment(
            test_db,
            draft_contract.id,
            viewer_user.id,
            "This is a test comment"
        )
        assert comment.id is not None
        assert comment.content == "This is a test comment"
        assert comment.comment_type == "general"

    def test_add_comment_with_type(
        self, test_db: Session, draft_contract: Contract, viewer_user: User
    ):
        comment = add_comment(
            test_db,
            draft_contract.id,
            viewer_user.id,
            "Review note",
            comment_type="review_note"
        )
        assert comment.comment_type == "review_note"

    def test_get_comments_empty(self, test_db: Session, draft_contract: Contract):
        comments = get_comments(test_db, draft_contract.id)
        assert len(comments) == 0

    def test_get_comments_with_user_name(
        self, test_db: Session, draft_contract: Contract, viewer_user: User
    ):
        add_comment(test_db, draft_contract.id, viewer_user.id, "Test")
        comments = get_comments(test_db, draft_contract.id)
        assert len(comments) == 1
        assert comments[0].user_name == viewer_user.full_name

    def test_resolve_comment_success(
        self, test_db: Session, draft_contract: Contract, viewer_user: User
    ):
        comment = add_comment(test_db, draft_contract.id, viewer_user.id, "Test")
        resolved = resolve_comment(test_db, comment.id, viewer_user.id)
        assert resolved.is_resolved is True

    def test_resolve_comment_not_found(self, test_db: Session, viewer_user: User):
        with pytest.raises(HTTPException) as exc_info:
            resolve_comment(test_db, 99999, viewer_user.id)
        assert exc_info.value.status_code == 404
