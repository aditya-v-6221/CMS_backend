"""
Tests for app.services.workflow_service using an in-memory SQLite session.

audit_service.log is called inside workflow_service; we patch it to avoid
needing a real DB foreign key (user FK on audit_logs). Individual tests that
need to verify audit output can inspect the mock.
"""

from unittest.mock import patch

import pytest
from fastapi import HTTPException

from app.models.contract import Contract
from app.models.user import User
from app.models.workflow import ContractComment, ReviewAssignment
from app.services import workflow_service


# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_user(db, email="user@test.com", role="editor"):
    user = User(email=email, hashed_password="x", role=role, is_active=True)
    db.add(user)
    db.flush()
    return user


def _make_contract(db, status="draft", owner_id=None, counterparty_email=None, jurisdiction="US"):
    c = Contract(
        original_filename="test.pdf",
        file_path="uploads/test.pdf",
        file_type="pdf",
        lifecycle_status=status,
        owner_id=owner_id,
        counterparty_email=counterparty_email,
        jurisdiction=jurisdiction,
    )
    db.add(c)
    db.flush()
    return c


def _add_reviewer(db, contract_id, reviewer_id, review_order=1, status="pending"):
    ra = ReviewAssignment(
        contract_id=contract_id,
        reviewer_id=reviewer_id,
        review_order=review_order,
        status=status,
    )
    db.add(ra)
    db.flush()
    return ra


# ── _assert_transition (tested via transition helpers) ────────────────────────

class TestAssertTransition:
    @patch("app.services.workflow_service.audit_service.log")
    def test_draft_to_review_allowed(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="draft", owner_id=user.id)
        _add_reviewer(in_memory_db, contract.id, user.id)
        in_memory_db.commit()
        result = workflow_service.submit_for_review(in_memory_db, contract, user.id)
        assert result.lifecycle_status == "review"

    @patch("app.services.workflow_service.audit_service.log")
    def test_draft_to_approval_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="draft")
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.submit_for_approval(in_memory_db, contract, user.id)
        assert exc_info.value.status_code == 422

    @patch("app.services.workflow_service.audit_service.log")
    def test_terminated_to_anything_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="terminated")
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service._assert_transition(contract, "review")
        assert exc_info.value.status_code == 422


# ── submit_for_review ─────────────────────────────────────────────────────────

class TestSubmitForReview:
    @patch("app.services.workflow_service.audit_service.log")
    def test_draft_with_reviewers_transitions_to_review(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="draft", owner_id=user.id)
        _add_reviewer(in_memory_db, contract.id, user.id)
        in_memory_db.commit()
        result = workflow_service.submit_for_review(in_memory_db, contract, user.id)
        assert result.lifecycle_status == "review"

    @patch("app.services.workflow_service.audit_service.log")
    def test_draft_without_reviewers_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="draft")
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.submit_for_review(in_memory_db, contract, user.id)
        assert exc_info.value.status_code == 422
        assert "reviewer" in exc_info.value.detail.lower()

    @patch("app.services.workflow_service.audit_service.log")
    def test_non_draft_contract_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="executed")
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.submit_for_review(in_memory_db, contract, user.id)
        assert exc_info.value.status_code == 422


# ── submit_for_approval ───────────────────────────────────────────────────────

class TestSubmitForApproval:
    @patch("app.services.workflow_service.audit_service.log")
    def test_review_contract_transitions_to_approval(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="review")
        in_memory_db.commit()
        result = workflow_service.submit_for_approval(in_memory_db, contract, user.id)
        assert result.lifecycle_status == "approval"

    @patch("app.services.workflow_service.audit_service.log")
    def test_draft_contract_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="draft")
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.submit_for_approval(in_memory_db, contract, user.id)
        assert exc_info.value.status_code == 422


# ── approve_contract ──────────────────────────────────────────────────────────

class TestApproveContract:
    @patch("app.services.workflow_service.audit_service.log")
    def test_approval_status_transitions_to_pending_signature(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="approval")
        in_memory_db.commit()
        # Patch esign_service to avoid real file I/O
        with patch("app.services.esign_service.send_for_signature"):
            result = workflow_service.approve_contract(in_memory_db, contract, user.id, comment=None)
        assert result.lifecycle_status == "pending_signature"

    @patch("app.services.workflow_service.audit_service.log")
    def test_non_approval_status_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="draft")
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.approve_contract(in_memory_db, contract, user.id, comment=None)
        assert exc_info.value.status_code == 422


# ── reject_contract ───────────────────────────────────────────────────────────

class TestRejectContract:
    @patch("app.services.workflow_service.audit_service.log")
    def test_approval_status_transitions_back_to_draft(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="approval")
        in_memory_db.commit()
        result = workflow_service.reject_contract(in_memory_db, contract, user.id, comment="Needs revision")
        assert result.lifecycle_status == "draft"

    @patch("app.services.workflow_service.audit_service.log")
    def test_non_approval_status_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="review")
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.reject_contract(in_memory_db, contract, user.id, comment=None)
        assert exc_info.value.status_code == 422


# ── mark_executed ─────────────────────────────────────────────────────────────

class TestMarkExecuted:
    @patch("app.services.workflow_service.audit_service.log")
    def test_pending_signature_transitions_to_executed(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="pending_signature")
        in_memory_db.commit()
        result = workflow_service.mark_executed(in_memory_db, contract, user.id)
        assert result.lifecycle_status == "executed"

    @patch("app.services.workflow_service.audit_service.log")
    def test_wrong_status_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="draft")
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.mark_executed(in_memory_db, contract, user.id)
        assert exc_info.value.status_code == 422


# ── mark_expired ──────────────────────────────────────────────────────────────

class TestMarkExpired:
    @patch("app.services.workflow_service.audit_service.log")
    def test_executed_transitions_to_expired(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="executed")
        in_memory_db.commit()
        result = workflow_service.mark_expired(in_memory_db, contract, user.id)
        assert result.lifecycle_status == "expired"


# ── terminate ─────────────────────────────────────────────────────────────────

class TestTerminate:
    @patch("app.services.workflow_service.audit_service.log")
    def test_any_non_terminated_status_transitions_to_terminated_for_admin(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db, role="admin")
        for status in ("draft", "review", "approval", "pending_signature", "executed", "expired"):
            contract = _make_contract(in_memory_db, status=status)
            in_memory_db.commit()
            result = workflow_service.terminate(in_memory_db, contract, user.id)
            assert result.lifecycle_status == "terminated"


# ── assign_reviewers ──────────────────────────────────────────────────────────

class TestAssignReviewers:
    @patch("app.services.workflow_service.audit_service.log")
    def test_draft_contract_adds_review_assignment_rows(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="owner@test.com")
        reviewer = _make_user(in_memory_db, email="reviewer@test.com")
        contract = _make_contract(in_memory_db, status="draft", owner_id=owner.id)
        in_memory_db.commit()
        assignments = [{"user_id": reviewer.id, "review_order": 1}]
        rows = workflow_service.assign_reviewers(in_memory_db, contract, assignments, owner.id)
        assert len(rows) == 1
        assert rows[0].reviewer_id == reviewer.id

    @patch("app.services.workflow_service.audit_service.log")
    def test_in_review_contract_allowed(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="owner2@test.com")
        reviewer = _make_user(in_memory_db, email="rev2@test.com")
        contract = _make_contract(in_memory_db, status="review", owner_id=owner.id)
        in_memory_db.commit()
        assignments = [{"user_id": reviewer.id, "review_order": 1}]
        rows = workflow_service.assign_reviewers(in_memory_db, contract, assignments, owner.id)
        assert len(rows) == 1

    @patch("app.services.workflow_service.audit_service.log")
    def test_executed_contract_raises_422(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="owner3@test.com")
        reviewer = _make_user(in_memory_db, email="rev3@test.com")
        contract = _make_contract(in_memory_db, status="executed", owner_id=owner.id)
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.assign_reviewers(
                in_memory_db, contract, [{"user_id": reviewer.id, "review_order": 1}], owner.id
            )
        assert exc_info.value.status_code == 422

    @patch("app.services.workflow_service.audit_service.log")
    def test_duplicate_reviewer_updates_existing_not_creates_new_row(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="owner4@test.com")
        reviewer = _make_user(in_memory_db, email="dup@test.com")
        contract = _make_contract(in_memory_db, status="draft", owner_id=owner.id)
        _add_reviewer(in_memory_db, contract.id, reviewer.id, review_order=1)
        in_memory_db.commit()

        # Reassign with a different order
        assignments = [{"user_id": reviewer.id, "review_order": 2}]
        rows = workflow_service.assign_reviewers(in_memory_db, contract, assignments, owner.id)
        # Should still be only 1 row total, with updated order
        total = in_memory_db.query(ReviewAssignment).filter(
            ReviewAssignment.contract_id == contract.id
        ).count()
        assert total == 1
        assert rows[0].review_order == 2


# ── remove_reviewer ───────────────────────────────────────────────────────────

class TestRemoveReviewer:
    @patch("app.services.workflow_service.audit_service.log")
    def test_removes_existing_assignment(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="own5@test.com")
        reviewer = _make_user(in_memory_db, email="rm@test.com")
        contract = _make_contract(in_memory_db, status="draft", owner_id=owner.id)
        _add_reviewer(in_memory_db, contract.id, reviewer.id)
        in_memory_db.commit()
        workflow_service.remove_reviewer(in_memory_db, contract, reviewer.id, owner.id)
        remaining = in_memory_db.query(ReviewAssignment).filter(
            ReviewAssignment.contract_id == contract.id
        ).count()
        assert remaining == 0

    @patch("app.services.workflow_service.audit_service.log")
    def test_nonexistent_assignment_raises_404(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="own6@test.com")
        contract = _make_contract(in_memory_db, status="draft", owner_id=owner.id)
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.remove_reviewer(in_memory_db, contract, 99999, owner.id)
        assert exc_info.value.status_code == 404


# ── record_review_decision ────────────────────────────────────────────────────

class TestRecordReviewDecision:
    @patch("app.services.workflow_service.audit_service.log")
    def test_not_assigned_reviewer_raises_403(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="own7@test.com")
        contract = _make_contract(in_memory_db, status="review", owner_id=owner.id)
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.record_review_decision(
                in_memory_db, contract, reviewer_id=99999, decision="approved", comment=None
            )
        assert exc_info.value.status_code == 403

    @patch("app.services.workflow_service.audit_service.log")
    def test_rejected_contract_goes_to_draft(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="own8@test.com")
        reviewer = _make_user(in_memory_db, email="rev8@test.com")
        contract = _make_contract(in_memory_db, status="review", owner_id=owner.id)
        _add_reviewer(in_memory_db, contract.id, reviewer.id)
        in_memory_db.commit()
        result = workflow_service.record_review_decision(
            in_memory_db, contract, reviewer_id=reviewer.id, decision="rejected", comment=None
        )
        assert result.lifecycle_status == "draft"

    @patch("app.services.workflow_service.audit_service.log")
    def test_approved_by_last_pending_reviewer_advances_to_approval(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="own9@test.com")
        reviewer = _make_user(in_memory_db, email="rev9@test.com")
        contract = _make_contract(in_memory_db, status="review", owner_id=owner.id)
        _add_reviewer(in_memory_db, contract.id, reviewer.id)
        in_memory_db.commit()
        result = workflow_service.record_review_decision(
            in_memory_db, contract, reviewer_id=reviewer.id, decision="approved", comment=None
        )
        assert result.lifecycle_status == "approval"

    @patch("app.services.workflow_service.audit_service.log")
    def test_approved_with_remaining_reviewers_stays_in_review(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="own10@test.com")
        rev1 = _make_user(in_memory_db, email="rev10a@test.com")
        rev2 = _make_user(in_memory_db, email="rev10b@test.com")
        contract = _make_contract(in_memory_db, status="review", owner_id=owner.id)
        # Both at same review_order (parallel)
        _add_reviewer(in_memory_db, contract.id, rev1.id, review_order=1)
        _add_reviewer(in_memory_db, contract.id, rev2.id, review_order=1)
        in_memory_db.commit()
        # rev1 approves; rev2 is still pending → stays in review
        result = workflow_service.record_review_decision(
            in_memory_db, contract, reviewer_id=rev1.id, decision="approved", comment=None
        )
        assert result.lifecycle_status == "review"

    @patch("app.services.workflow_service.audit_service.log")
    def test_invalid_decision_raises_422(self, mock_log, in_memory_db):
        owner = _make_user(in_memory_db, email="own11@test.com")
        reviewer = _make_user(in_memory_db, email="rev11@test.com")
        contract = _make_contract(in_memory_db, status="review", owner_id=owner.id)
        _add_reviewer(in_memory_db, contract.id, reviewer.id)
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.record_review_decision(
                in_memory_db, contract, reviewer_id=reviewer.id, decision="maybe", comment=None
            )
        assert exc_info.value.status_code == 422


# ── add_comment ───────────────────────────────────────────────────────────────

class TestAddComment:
    def test_creates_contract_comment_with_correct_fields(self, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        comment = workflow_service.add_comment(
            in_memory_db,
            contract_id=contract.id,
            user_id=user.id,
            content="Please review clause 3",
            comment_type="review_note",
        )
        assert comment.id is not None
        assert comment.contract_id == contract.id
        assert comment.user_id == user.id
        assert comment.content == "Please review clause 3"
        assert comment.comment_type == "review_note"
        assert comment.is_resolved is False

    def test_default_comment_type_is_general(self, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        comment = workflow_service.add_comment(
            in_memory_db, contract_id=contract.id, user_id=user.id, content="General note"
        )
        assert comment.comment_type == "general"


# ── resolve_comment ───────────────────────────────────────────────────────────

class TestResolveComment:
    def test_sets_is_resolved_true(self, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        comment = workflow_service.add_comment(
            in_memory_db, contract_id=contract.id, user_id=user.id, content="Resolve me"
        )
        resolved = workflow_service.resolve_comment(in_memory_db, comment.id, user.id)
        assert resolved.is_resolved is True

    def test_nonexistent_comment_raises_404(self, in_memory_db):
        with pytest.raises(HTTPException) as exc_info:
            workflow_service.resolve_comment(in_memory_db, comment_id=99999, user_id=1)
        assert exc_info.value.status_code == 404
