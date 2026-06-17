"""
Tests for app.utils.enums — controlled vocabulary constants.
"""

import pytest

from app.utils.enums import (
    ACCESS_TYPES,
    APPROVAL_STATUSES,
    COMMENT_TYPES,
    CONTRACT_TYPES,
    ESIGN_PROVIDERS,
    ESIGN_STATUSES,
    FILE_TYPES,
    JURISDICTIONS,
    LIFECYCLE_STATUSES,
    REVIEW_STATUSES,
    ROLES,
)


# ── Type checks — all must be tuples ──────────────────────────────────────────

class TestAllAreTuples:
    def test_roles_is_tuple(self):
        assert isinstance(ROLES, tuple)

    def test_lifecycle_statuses_is_tuple(self):
        assert isinstance(LIFECYCLE_STATUSES, tuple)

    def test_jurisdictions_is_tuple(self):
        assert isinstance(JURISDICTIONS, tuple)

    def test_contract_types_is_tuple(self):
        assert isinstance(CONTRACT_TYPES, tuple)

    def test_esign_providers_is_tuple(self):
        assert isinstance(ESIGN_PROVIDERS, tuple)

    def test_esign_statuses_is_tuple(self):
        assert isinstance(ESIGN_STATUSES, tuple)

    def test_comment_types_is_tuple(self):
        assert isinstance(COMMENT_TYPES, tuple)

    def test_review_statuses_is_tuple(self):
        assert isinstance(REVIEW_STATUSES, tuple)

    def test_approval_statuses_is_tuple(self):
        assert isinstance(APPROVAL_STATUSES, tuple)

    def test_access_types_is_tuple(self):
        assert isinstance(ACCESS_TYPES, tuple)

    def test_file_types_is_tuple(self):
        assert isinstance(FILE_TYPES, tuple)


# ── ROLES ─────────────────────────────────────────────────────────────────────

class TestRoles:
    def test_exactly_three_items(self):
        assert len(ROLES) == 3

    @pytest.mark.parametrize("role", ["viewer", "editor", "admin"])
    def test_contains_expected_roles(self, role):
        assert role in ROLES

    def test_no_unknown_roles(self):
        assert set(ROLES) == {"viewer", "editor", "admin"}


# ── LIFECYCLE_STATUSES ────────────────────────────────────────────────────────

class TestLifecycleStatuses:
    EXPECTED = {
        "draft",
        "review",
        "approval",
        "pending_signature",
        "executed",
        "expired",
        "terminated",
    }

    def test_exactly_seven_items(self):
        assert len(LIFECYCLE_STATUSES) == 7

    @pytest.mark.parametrize("status", [
        "draft", "review", "approval", "pending_signature",
        "executed", "expired", "terminated",
    ])
    def test_contains_expected_status(self, status):
        assert status in LIFECYCLE_STATUSES

    def test_no_unknown_statuses(self):
        assert set(LIFECYCLE_STATUSES) == self.EXPECTED


# ── JURISDICTIONS ─────────────────────────────────────────────────────────────

class TestJurisdictions:
    @pytest.mark.parametrize("jur", ["IN", "EU", "US", "APAC", "GLOBAL"])
    def test_contains_expected_jurisdiction(self, jur):
        assert jur in JURISDICTIONS

    def test_exactly_five_items(self):
        assert len(JURISDICTIONS) == 5


# ── CONTRACT_TYPES ────────────────────────────────────────────────────────────

class TestContractTypes:
    @pytest.mark.parametrize("ctype", ["NDA", "MSA", "SLA", "SOW", "Employment", "Vendor", "Partnership", "Other"])
    def test_contains_expected_type(self, ctype):
        assert ctype in CONTRACT_TYPES

    def test_minimum_count(self):
        assert len(CONTRACT_TYPES) >= 6


# ── ESIGN_PROVIDERS ───────────────────────────────────────────────────────────

class TestEsignProviders:
    def test_contains_leegality(self):
        assert "leegality" in ESIGN_PROVIDERS

    def test_contains_docusign(self):
        assert "docusign" in ESIGN_PROVIDERS

    def test_exactly_two_providers(self):
        assert len(ESIGN_PROVIDERS) == 2


# ── ESIGN_STATUSES ────────────────────────────────────────────────────────────

class TestEsignStatuses:
    @pytest.mark.parametrize("status", ["sent", "viewed", "signed", "declined"])
    def test_contains_expected_status(self, status):
        assert status in ESIGN_STATUSES

    def test_exactly_four_statuses(self):
        assert len(ESIGN_STATUSES) == 4


# ── FILE_TYPES ────────────────────────────────────────────────────────────────

class TestFileTypes:
    def test_contains_pdf(self):
        assert "pdf" in FILE_TYPES

    def test_contains_docx(self):
        assert "docx" in FILE_TYPES
