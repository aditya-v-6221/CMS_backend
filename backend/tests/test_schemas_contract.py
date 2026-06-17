"""
Tests for app.schemas.contract Pydantic models:
  ContractUpdate, ChangeStatusUpdate
"""

import pytest
from pydantic import ValidationError

from app.schemas.contract import ChangeStatusUpdate, ContractUpdate


# ── ContractUpdate — jurisdiction_valid ───────────────────────────────────────

class TestContractUpdateJurisdiction:
    @pytest.mark.parametrize("jur", ["IN", "EU", "US", "APAC", "GLOBAL"])
    def test_valid_jurisdictions_pass(self, jur):
        u = ContractUpdate(jurisdiction=jur)
        assert u.jurisdiction == jur

    def test_invalid_jurisdiction_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            ContractUpdate(jurisdiction="XX")
        assert any("jurisdiction" in str(e) for e in exc_info.value.errors())

    def test_none_jurisdiction_is_allowed(self):
        u = ContractUpdate(jurisdiction=None)
        assert u.jurisdiction is None

    def test_lowercase_jurisdiction_raises(self):
        """Jurisdictions are uppercase only."""
        with pytest.raises(ValidationError):
            ContractUpdate(jurisdiction="in")

    def test_random_string_raises(self):
        with pytest.raises(ValidationError):
            ContractUpdate(jurisdiction="LATAM")


# ── ContractUpdate — type_valid ───────────────────────────────────────────────

class TestContractUpdateType:
    @pytest.mark.parametrize("ctype", [
        "NDA", "MSA", "SLA", "SOW", "Employment", "Vendor", "Partnership", "Other"
    ])
    def test_valid_types_pass(self, ctype):
        u = ContractUpdate(contract_type=ctype)
        assert u.contract_type == ctype

    def test_invalid_type_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            ContractUpdate(contract_type="INVALID")
        assert any("contract_type" in str(e) for e in exc_info.value.errors())

    def test_none_type_is_allowed(self):
        u = ContractUpdate(contract_type=None)
        assert u.contract_type is None

    def test_lowercase_type_raises(self):
        with pytest.raises(ValidationError):
            ContractUpdate(contract_type="nda")

    def test_empty_type_raises(self):
        with pytest.raises(ValidationError):
            ContractUpdate(contract_type="")


# ── ContractUpdate — other fields ─────────────────────────────────────────────

class TestContractUpdateOtherFields:
    def test_all_fields_none_is_valid(self):
        u = ContractUpdate()
        assert u.title is None
        assert u.jurisdiction is None
        assert u.contract_type is None

    def test_title_update(self):
        u = ContractUpdate(title="New Title")
        assert u.title == "New Title"

    def test_counterparty_email_update(self):
        u = ContractUpdate(counterparty_email="signer@corp.com")
        assert u.counterparty_email == "signer@corp.com"


# ── ChangeStatusUpdate ────────────────────────────────────────────────────────

class TestChangeStatusUpdate:
    @pytest.mark.parametrize("status", ["pending", "accepted", "rejected"])
    def test_valid_statuses_pass(self, status):
        u = ChangeStatusUpdate(status=status)
        assert u.status == status

    @pytest.mark.parametrize("bad_status", [
        "other", "approved", "signed", "draft", "PENDING", "", "done"
    ])
    def test_invalid_statuses_raise(self, bad_status):
        with pytest.raises(ValidationError):
            ChangeStatusUpdate(status=bad_status)

    def test_missing_status_raises(self):
        """status is required (no default)."""
        with pytest.raises(ValidationError):
            ChangeStatusUpdate()

    def test_pending_is_valid(self):
        u = ChangeStatusUpdate(status="pending")
        assert u.status == "pending"

    def test_accepted_is_valid(self):
        u = ChangeStatusUpdate(status="accepted")
        assert u.status == "accepted"

    def test_rejected_is_valid(self):
        u = ChangeStatusUpdate(status="rejected")
        assert u.status == "rejected"
