"""
Unit tests for app.utils.enums module.
Tests controlled vocabularies and enum constants.
"""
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
    """Test ROLES enum."""

    def test_roles_contains_viewer(self):
        """Should contain viewer role."""
        assert "viewer" in ROLES

    def test_roles_contains_editor(self):
        """Should contain editor role."""
        assert "editor" in ROLES

    def test_roles_contains_admin(self):
        """Should contain admin role."""
        assert "admin" in ROLES

    def test_roles_count(self):
        """Should have exactly 3 roles."""
        assert len(ROLES) == 3

    def test_roles_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(ROLES, tuple)

    def test_roles_no_duplicates(self):
        """Should not have duplicate values."""
        assert len(ROLES) == len(set(ROLES))

    def test_roles_all_strings(self):
        """All roles should be strings."""
        assert all(isinstance(role, str) for role in ROLES)

    def test_roles_all_lowercase(self):
        """All roles should be lowercase."""
        assert all(role.islower() for role in ROLES)


class TestLifecycleStatuses:
    """Test LIFECYCLE_STATUSES enum."""

    def test_lifecycle_contains_draft(self):
        """Should contain draft status."""
        assert "draft" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_review(self):
        """Should contain review status."""
        assert "review" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_approval(self):
        """Should contain approval status."""
        assert "approval" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_pending_signature(self):
        """Should contain pending_signature status."""
        assert "pending_signature" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_executed(self):
        """Should contain executed status."""
        assert "executed" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_expired(self):
        """Should contain expired status."""
        assert "expired" in LIFECYCLE_STATUSES

    def test_lifecycle_contains_terminated(self):
        """Should contain terminated status."""
        assert "terminated" in LIFECYCLE_STATUSES

    def test_lifecycle_count(self):
        """Should have exactly 7 statuses."""
        assert len(LIFECYCLE_STATUSES) == 7

    def test_lifecycle_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(LIFECYCLE_STATUSES, tuple)

    def test_lifecycle_no_duplicates(self):
        """Should not have duplicate values."""
        assert len(LIFECYCLE_STATUSES) == len(set(LIFECYCLE_STATUSES))


class TestJurisdictions:
    """Test JURISDICTIONS enum."""

    def test_jurisdictions_contains_india(self):
        """Should contain IN (India)."""
        assert "IN" in JURISDICTIONS

    def test_jurisdictions_contains_eu(self):
        """Should contain EU."""
        assert "EU" in JURISDICTIONS

    def test_jurisdictions_contains_us(self):
        """Should contain US."""
        assert "US" in JURISDICTIONS

    def test_jurisdictions_contains_apac(self):
        """Should contain APAC."""
        assert "APAC" in JURISDICTIONS

    def test_jurisdictions_contains_global(self):
        """Should contain GLOBAL."""
        assert "GLOBAL" in JURISDICTIONS

    def test_jurisdictions_count(self):
        """Should have exactly 5 jurisdictions."""
        assert len(JURISDICTIONS) == 5

    def test_jurisdictions_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(JURISDICTIONS, tuple)

    def test_jurisdictions_all_uppercase(self):
        """All jurisdictions should be uppercase."""
        assert all(j.isupper() for j in JURISDICTIONS)


class TestContractTypes:
    """Test CONTRACT_TYPES enum."""

    def test_contract_types_contains_nda(self):
        """Should contain NDA."""
        assert "NDA" in CONTRACT_TYPES

    def test_contract_types_contains_msa(self):
        """Should contain MSA."""
        assert "MSA" in CONTRACT_TYPES

    def test_contract_types_contains_sla(self):
        """Should contain SLA."""
        assert "SLA" in CONTRACT_TYPES

    def test_contract_types_contains_sow(self):
        """Should contain SOW."""
        assert "SOW" in CONTRACT_TYPES

    def test_contract_types_contains_employment(self):
        """Should contain Employment."""
        assert "Employment" in CONTRACT_TYPES

    def test_contract_types_contains_vendor(self):
        """Should contain Vendor."""
        assert "Vendor" in CONTRACT_TYPES

    def test_contract_types_contains_partnership(self):
        """Should contain Partnership."""
        assert "Partnership" in CONTRACT_TYPES

    def test_contract_types_contains_other(self):
        """Should contain Other."""
        assert "Other" in CONTRACT_TYPES

    def test_contract_types_count(self):
        """Should have exactly 8 types."""
        assert len(CONTRACT_TYPES) == 8

    def test_contract_types_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(CONTRACT_TYPES, tuple)


class TestESignProviders:
    """Test ESIGN_PROVIDERS enum."""

    def test_esign_providers_contains_leegality(self):
        """Should contain leegality."""
        assert "leegality" in ESIGN_PROVIDERS

    def test_esign_providers_contains_docusign(self):
        """Should contain docusign."""
        assert "docusign" in ESIGN_PROVIDERS

    def test_esign_providers_count(self):
        """Should have exactly 2 providers."""
        assert len(ESIGN_PROVIDERS) == 2

    def test_esign_providers_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(ESIGN_PROVIDERS, tuple)

    def test_esign_providers_all_lowercase(self):
        """All providers should be lowercase."""
        assert all(p.islower() for p in ESIGN_PROVIDERS)


class TestESignStatuses:
    """Test ESIGN_STATUSES enum."""

    def test_esign_statuses_contains_sent(self):
        """Should contain sent."""
        assert "sent" in ESIGN_STATUSES

    def test_esign_statuses_contains_viewed(self):
        """Should contain viewed."""
        assert "viewed" in ESIGN_STATUSES

    def test_esign_statuses_contains_signed(self):
        """Should contain signed."""
        assert "signed" in ESIGN_STATUSES

    def test_esign_statuses_contains_declined(self):
        """Should contain declined."""
        assert "declined" in ESIGN_STATUSES

    def test_esign_statuses_count(self):
        """Should have exactly 4 statuses."""
        assert len(ESIGN_STATUSES) == 4

    def test_esign_statuses_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(ESIGN_STATUSES, tuple)


class TestCommentTypes:
    """Test COMMENT_TYPES enum."""

    def test_comment_types_contains_general(self):
        """Should contain general."""
        assert "general" in COMMENT_TYPES

    def test_comment_types_contains_review_note(self):
        """Should contain review_note."""
        assert "review_note" in COMMENT_TYPES

    def test_comment_types_contains_approval_note(self):
        """Should contain approval_note."""
        assert "approval_note" in COMMENT_TYPES

    def test_comment_types_count(self):
        """Should have exactly 3 types."""
        assert len(COMMENT_TYPES) == 3

    def test_comment_types_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(COMMENT_TYPES, tuple)


class TestReviewStatuses:
    """Test REVIEW_STATUSES enum."""

    def test_review_statuses_contains_pending(self):
        """Should contain pending."""
        assert "pending" in REVIEW_STATUSES

    def test_review_statuses_contains_in_progress(self):
        """Should contain in_progress."""
        assert "in_progress" in REVIEW_STATUSES

    def test_review_statuses_contains_approved(self):
        """Should contain approved."""
        assert "approved" in REVIEW_STATUSES

    def test_review_statuses_contains_rejected(self):
        """Should contain rejected."""
        assert "rejected" in REVIEW_STATUSES

    def test_review_statuses_count(self):
        """Should have exactly 4 statuses."""
        assert len(REVIEW_STATUSES) == 4

    def test_review_statuses_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(REVIEW_STATUSES, tuple)


class TestApprovalStatuses:
    """Test APPROVAL_STATUSES enum."""

    def test_approval_statuses_contains_pending(self):
        """Should contain pending."""
        assert "pending" in APPROVAL_STATUSES

    def test_approval_statuses_contains_approved(self):
        """Should contain approved."""
        assert "approved" in APPROVAL_STATUSES

    def test_approval_statuses_contains_rejected(self):
        """Should contain rejected."""
        assert "rejected" in APPROVAL_STATUSES

    def test_approval_statuses_count(self):
        """Should have exactly 3 statuses."""
        assert len(APPROVAL_STATUSES) == 3

    def test_approval_statuses_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(APPROVAL_STATUSES, tuple)


class TestAccessTypes:
    """Test ACCESS_TYPES enum."""

    def test_access_types_contains_view(self):
        """Should contain view."""
        assert "view" in ACCESS_TYPES

    def test_access_types_contains_sign(self):
        """Should contain sign."""
        assert "sign" in ACCESS_TYPES

    def test_access_types_count(self):
        """Should have exactly 2 types."""
        assert len(ACCESS_TYPES) == 2

    def test_access_types_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(ACCESS_TYPES, tuple)


class TestFileTypes:
    """Test FILE_TYPES enum."""

    def test_file_types_contains_pdf(self):
        """Should contain pdf."""
        assert "pdf" in FILE_TYPES

    def test_file_types_contains_docx(self):
        """Should contain docx."""
        assert "docx" in FILE_TYPES

    def test_file_types_count(self):
        """Should have exactly 2 types."""
        assert len(FILE_TYPES) == 2

    def test_file_types_is_tuple(self):
        """Should be a tuple."""
        assert isinstance(FILE_TYPES, tuple)

    def test_file_types_all_lowercase(self):
        """All file types should be lowercase."""
        assert all(ft.islower() for ft in FILE_TYPES)


class TestEnumImmutability:
    """Test that enums are immutable tuples."""

    def test_roles_immutable(self):
        """ROLES should be immutable."""
        with pytest.raises(TypeError):
            ROLES[0] = "newrole"

    def test_lifecycle_immutable(self):
        """LIFECYCLE_STATUSES should be immutable."""
        with pytest.raises(TypeError):
            LIFECYCLE_STATUSES[0] = "newstatus"

    def test_jurisdictions_immutable(self):
        """JURISDICTIONS should be immutable."""
        with pytest.raises(TypeError):
            JURISDICTIONS[0] = "XX"

    def test_contract_types_immutable(self):
        """CONTRACT_TYPES should be immutable."""
        with pytest.raises(TypeError):
            CONTRACT_TYPES[0] = "NewType"
