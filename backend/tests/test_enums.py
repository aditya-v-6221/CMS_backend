import pytest
from app.utils.enums import (
    ROLES,
    LIFECYCLE_STATUSES,
    JURISDICTIONS,
    CONTRACT_TYPES,
    ESIGN_PROVIDERS,
    ESIGN_STATUSES,
    COMMENT_TYPES,
    REVIEW_STATUSES,
    APPROVAL_STATUSES,
    ACCESS_TYPES,
    FILE_TYPES,
)


class TestRoles:
    """Test role enum values."""

    def test_roles_tuple(self):
        assert isinstance(ROLES, tuple)

    def test_roles_contains_viewer(self):
        assert "viewer" in ROLES

    def test_roles_contains_editor(self):
        assert "editor" in ROLES

    def test_roles_contains_admin(self):
        assert "admin" in ROLES

    def test_roles_count(self):
        assert len(ROLES) == 3


class TestLifecycleStatuses:
    """Test lifecycle status enum values."""

    def test_lifecycle_statuses_tuple(self):
        assert isinstance(LIFECYCLE_STATUSES, tuple)

    def test_lifecycle_contains_draft(self):
        assert "draft" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_review(self):
        assert "review" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_approval(self):
        assert "approval" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_pending_signature(self):
        assert "pending_signature" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_executed(self):
        assert "executed" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_expired(self):
        assert "expired" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_terminated(self):
        assert "terminated" in LIFECYCLE_STATUSES

    def test_lifecycle_count(self):
        assert len(LIFECYCLE_STATUSES) == 7


class TestJurisdictions:
    """Test jurisdiction enum values."""

    def test_jurisdictions_tuple(self):
        assert isinstance(JURISDICTIONS, tuple)

    def test_jurisdictions_contains_india(self):
        assert "IN" in JURISDICTIONS

    def test_jurisdictions_contains_eu(self):
        assert "EU" in JURISDICTIONS

    def test_jurisdictions_contains_us(self):
        assert "US" in JURISDICTIONS

    def test_jurisdictions_contains_apac(self):
        assert "APAC" in JURISDICTIONS

    def test_jurisdictions_contains_global(self):
        assert "GLOBAL" in JURISDICTIONS

    def test_jurisdictions_count(self):
        assert len(JURISDICTIONS) == 5


class TestContractTypes:
    """Test contract type enum values."""

    def test_contract_types_tuple(self):
        assert isinstance(CONTRACT_TYPES, tuple)

    def test_contract_types_contains_nda(self):
        assert "NDA" in CONTRACT_TYPES

    def test_contract_types_contains_msa(self):
        assert "MSA" in CONTRACT_TYPES

    def test_contract_types_contains_sla(self):
        assert "SLA" in CONTRACT_TYPES

    def test_contract_types_contains_sow(self):
        assert "SOW" in CONTRACT_TYPES

    def test_contract_types_contains_employment(self):
        assert "Employment" in CONTRACT_TYPES

    def test_contract_types_contains_vendor(self):
        assert "Vendor" in CONTRACT_TYPES

    def test_contract_types_contains_partnership(self):
        assert "Partnership" in CONTRACT_TYPES

    def test_contract_types_contains_other(self):
        assert "Other" in CONTRACT_TYPES

    def test_contract_types_count(self):
        assert len(CONTRACT_TYPES) == 8


class TestEsignProviders:
    """Test e-signature provider enum values."""

    def test_esign_providers_tuple(self):
        assert isinstance(ESIGN_PROVIDERS, tuple)

    def test_esign_providers_contains_leegality(self):
        assert "leegality" in ESIGN_PROVIDERS

    def test_esign_providers_contains_docusign(self):
        assert "docusign" in ESIGN_PROVIDERS

    def test_esign_providers_count(self):
        assert len(ESIGN_PROVIDERS) == 2


class TestEsignStatuses:
    """Test e-signature status enum values."""

    def test_esign_statuses_tuple(self):
        assert isinstance(ESIGN_STATUSES, tuple)

    def test_esign_statuses_contains_sent(self):
        assert "sent" in ESIGN_STATUSES

    def test_esign_statuses_contains_viewed(self):
        assert "viewed" in ESIGN_STATUSES

    def test_esign_statuses_contains_signed(self):
        assert "signed" in ESIGN_STATUSES

    def test_esign_statuses_contains_declined(self):
        assert "declined" in ESIGN_STATUSES

    def test_esign_statuses_count(self):
        assert len(ESIGN_STATUSES) == 4


class TestCommentTypes:
    """Test comment type enum values."""

    def test_comment_types_tuple(self):
        assert isinstance(COMMENT_TYPES, tuple)

    def test_comment_types_contains_general(self):
        assert "general" in COMMENT_TYPES

    def test_comment_types_contains_review_note(self):
        assert "review_note" in COMMENT_TYPES

    def test_comment_types_contains_approval_note(self):
        assert "approval_note" in COMMENT_TYPES

    def test_comment_types_count(self):
        assert len(COMMENT_TYPES) == 3


class TestReviewStatuses:
    """Test review status enum values."""

    def test_review_statuses_tuple(self):
        assert isinstance(REVIEW_STATUSES, tuple)

    def test_review_statuses_contains_pending(self):
        assert "pending" in REVIEW_STATUSES

    def test_review_statuses_contains_in_progress(self):
        assert "in_progress" in REVIEW_STATUSES

    def test_review_statuses_contains_approved(self):
        assert "approved" in REVIEW_STATUSES

    def test_review_statuses_contains_rejected(self):
        assert "rejected" in REVIEW_STATUSES

    def test_review_statuses_count(self):
        assert len(REVIEW_STATUSES) == 4


class TestApprovalStatuses:
    """Test approval status enum values."""

    def test_approval_statuses_tuple(self):
        assert isinstance(APPROVAL_STATUSES, tuple)

    def test_approval_statuses_contains_pending(self):
        assert "pending" in APPROVAL_STATUSES

    def test_approval_statuses_contains_approved(self):
        assert "approved" in APPROVAL_STATUSES

    def test_approval_statuses_contains_rejected(self):
        assert "rejected" in APPROVAL_STATUSES

    def test_approval_statuses_count(self):
        assert len(APPROVAL_STATUSES) == 3


class TestAccessTypes:
    """Test access type enum values."""

    def test_access_types_tuple(self):
        assert isinstance(ACCESS_TYPES, tuple)

    def test_access_types_contains_view(self):
        assert "view" in ACCESS_TYPES

    def test_access_types_contains_sign(self):
        assert "sign" in ACCESS_TYPES

    def test_access_types_count(self):
        assert len(ACCESS_TYPES) == 2


class TestFileTypes:
    """Test file type enum values."""

    def test_file_types_tuple(self):
        assert isinstance(FILE_TYPES, tuple)

    def test_file_types_contains_pdf(self):
        assert "pdf" in FILE_TYPES

    def test_file_types_contains_docx(self):
        assert "docx" in FILE_TYPES

    def test_file_types_count(self):
        assert len(FILE_TYPES) == 2
