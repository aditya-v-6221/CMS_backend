"""
Tests for app.services.contract_service — functions that don't require real file I/O.
"""

from pathlib import Path
from datetime import datetime
from unittest.mock import patch, MagicMock

import pytest

from app.models.contract import Contract
from app.models.user import User
from app.services import contract_service


# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_user(db, email="owner@test.com"):
    user = User(email=email, hashed_password="x", role="editor", is_active=True)
    db.add(user)
    db.flush()
    return user


def _make_contract(
    db,
    owner_id=None,
    lifecycle_status="draft",
    jurisdiction=None,
    counterparty_name=None,
    department=None,
    title="Test Contract",
):
    c = Contract(
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        file_type="pdf",
        lifecycle_status=lifecycle_status,
        owner_id=owner_id,
        jurisdiction=jurisdiction,
        counterparty_name=counterparty_name,
        department=department,
        title=title,
    )
    db.add(c)
    db.flush()
    return c


# ── resolve_path ──────────────────────────────────────────────────────────────

class TestResolvePath:
    def test_absolute_path_returned_as_is(self):
        abs_path = "/absolute/path/to/contract.pdf"
        result = contract_service.resolve_path(abs_path)
        assert result == abs_path

    def test_relative_path_resolves_to_absolute_containing_filename(self):
        result = contract_service.resolve_path("uploads/abc.pdf")
        assert Path(result).is_absolute()
        assert "abc.pdf" in result

    def test_relative_path_contains_correct_extension(self):
        result = contract_service.resolve_path("uploads/myfile.docx")
        assert result.endswith(".docx")

    def test_filename_only_path_resolves(self):
        result = contract_service.resolve_path("plain.pdf")
        assert Path(result).is_absolute()


# ── to_csv_row ────────────────────────────────────────────────────────────────

class TestToCsvRow:
    def _make_transient_contract(self, **kwargs):
        defaults = {
            "id": 1,
            "title": "My Contract",
            "lifecycle_status": "draft",
            "contract_type": "NDA",
            "jurisdiction": "US",
            "counterparty_name": "Acme Corp",
            "department": "legal",
            "expiry_date": None,
            "created_at": datetime(2024, 1, 15, 12, 0, 0),
        }
        defaults.update(kwargs)
        c = Contract.__new__(Contract)
        for k, v in defaults.items():
            setattr(c, k, v)
        return c

    def test_returns_list_with_nine_items(self):
        row = contract_service.to_csv_row(self._make_transient_contract())
        assert len(row) == 9

    def test_none_expiry_date_becomes_empty_string(self):
        c = self._make_transient_contract(expiry_date=None)
        row = contract_service.to_csv_row(c)
        assert row[7] == ""

    def test_none_title_becomes_empty_string(self):
        c = self._make_transient_contract(title=None)
        row = contract_service.to_csv_row(c)
        assert row[1] == ""

    def test_none_contract_type_becomes_empty_string(self):
        c = self._make_transient_contract(contract_type=None)
        row = contract_service.to_csv_row(c)
        assert row[3] == ""

    def test_none_jurisdiction_becomes_empty_string(self):
        c = self._make_transient_contract(jurisdiction=None)
        row = contract_service.to_csv_row(c)
        assert row[4] == ""

    def test_none_counterparty_name_becomes_empty_string(self):
        c = self._make_transient_contract(counterparty_name=None)
        row = contract_service.to_csv_row(c)
        assert row[5] == ""

    def test_none_department_becomes_empty_string(self):
        c = self._make_transient_contract(department=None)
        row = contract_service.to_csv_row(c)
        assert row[6] == ""

    def test_contract_fields_in_correct_positions(self):
        c = self._make_transient_contract()
        row = contract_service.to_csv_row(c)
        assert row[0] == "1"               # id
        assert row[1] == "My Contract"     # title
        assert row[2] == "draft"           # lifecycle_status
        assert row[3] == "NDA"             # contract_type
        assert row[4] == "US"              # jurisdiction
        assert row[5] == "Acme Corp"       # counterparty_name
        assert row[6] == "legal"           # department


# ── list_contracts ────────────────────────────────────────────────────────────

class TestListContracts:
    @patch("app.services.contract_service.audit_service.log")
    def test_no_filters_returns_all_contracts(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        _make_contract(in_memory_db, owner_id=user.id)
        _make_contract(in_memory_db, owner_id=user.id, title="Second")
        in_memory_db.commit()
        contracts, total = contract_service.list_contracts(in_memory_db)
        assert total == 2
        assert len(contracts) == 2

    @patch("app.services.contract_service.audit_service.log")
    def test_lifecycle_status_filter(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        _make_contract(in_memory_db, owner_id=user.id, lifecycle_status="draft")
        _make_contract(in_memory_db, owner_id=user.id, lifecycle_status="executed")
        in_memory_db.commit()
        contracts, total = contract_service.list_contracts(in_memory_db, lifecycle_status="draft")
        assert total == 1
        assert contracts[0].lifecycle_status == "draft"

    @patch("app.services.contract_service.audit_service.log")
    def test_jurisdiction_filter(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        _make_contract(in_memory_db, owner_id=user.id, jurisdiction="US")
        _make_contract(in_memory_db, owner_id=user.id, jurisdiction="EU")
        in_memory_db.commit()
        contracts, total = contract_service.list_contracts(in_memory_db, jurisdiction="EU")
        assert total == 1
        assert contracts[0].jurisdiction == "EU"

    @patch("app.services.contract_service.audit_service.log")
    def test_counterparty_filter_ilike(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        _make_contract(in_memory_db, owner_id=user.id, counterparty_name="Acme Corp")
        _make_contract(in_memory_db, owner_id=user.id, counterparty_name="Beta Ltd")
        in_memory_db.commit()
        contracts, total = contract_service.list_contracts(in_memory_db, counterparty="acme")
        assert total == 1
        assert "Acme" in contracts[0].counterparty_name

    @patch("app.services.contract_service.audit_service.log")
    def test_department_filter(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        _make_contract(in_memory_db, owner_id=user.id, department="legal")
        _make_contract(in_memory_db, owner_id=user.id, department="finance")
        in_memory_db.commit()
        contracts, total = contract_service.list_contracts(in_memory_db, department="legal")
        assert total == 1
        assert contracts[0].department == "legal"

    @patch("app.services.contract_service.audit_service.log")
    def test_owner_id_filter(self, mock_log, in_memory_db):
        user1 = _make_user(in_memory_db, email="u1@test.com")
        user2 = _make_user(in_memory_db, email="u2@test.com")
        _make_contract(in_memory_db, owner_id=user1.id)
        _make_contract(in_memory_db, owner_id=user2.id)
        in_memory_db.commit()
        contracts, total = contract_service.list_contracts(in_memory_db, owner_id=user1.id)
        assert total == 1
        assert contracts[0].owner_id == user1.id

    @patch("app.services.contract_service.audit_service.log")
    def test_skip_limit_pagination(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        for i in range(5):
            _make_contract(in_memory_db, owner_id=user.id, title=f"Contract {i}")
        in_memory_db.commit()
        contracts, total = contract_service.list_contracts(in_memory_db, skip=2, limit=2)
        assert total == 5
        assert len(contracts) == 2

    @patch("app.services.contract_service.audit_service.log")
    def test_returns_tuple_of_list_and_total(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        result = contract_service.list_contracts(in_memory_db)
        assert isinstance(result, tuple)
        assert len(result) == 2
        contracts, total = result
        assert isinstance(contracts, list)
        assert isinstance(total, int)


# ── update_contract ───────────────────────────────────────────────────────────

class TestUpdateContract:
    @patch("app.services.contract_service.audit_service.log")
    def test_updates_specified_fields(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id, title="Original")
        in_memory_db.commit()
        updated = contract_service.update_contract(
            in_memory_db, contract, {"title": "Updated Title"}, user_id=user.id
        )
        assert updated.title == "Updated Title"

    @patch("app.services.contract_service.audit_service.log")
    def test_none_values_not_applied_preserves_existing(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id, jurisdiction="US")
        in_memory_db.commit()
        # None should not overwrite "US"
        updated = contract_service.update_contract(
            in_memory_db, contract, {"jurisdiction": None}, user_id=user.id
        )
        assert updated.jurisdiction == "US"

    @patch("app.services.contract_service.audit_service.log")
    def test_creates_audit_log_entry(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        contract_service.update_contract(
            in_memory_db, contract, {"title": "New Title"}, user_id=user.id
        )
        mock_log.assert_called_once()
        call_kwargs = mock_log.call_args
        assert call_kwargs is not None

    @patch("app.services.contract_service.audit_service.log")
    def test_multiple_fields_updated(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        updated = contract_service.update_contract(
            in_memory_db, contract,
            {"title": "Multi Update", "jurisdiction": "EU", "department": "legal"},
            user_id=user.id,
        )
        assert updated.title == "Multi Update"
        assert updated.jurisdiction == "EU"
        assert updated.department == "legal"


# ── delete_contract ───────────────────────────────────────────────────────────

class TestDeleteContract:
    @patch("app.services.contract_service.audit_service.log")
    def test_removes_contract_from_db(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        cid = contract.id
        in_memory_db.commit()
        contract_service.delete_contract(in_memory_db, contract, user_id=user.id)
        remaining = in_memory_db.query(Contract).filter(Contract.id == cid).first()
        assert remaining is None

    @patch("app.services.contract_service.audit_service.log")
    def test_creates_audit_log_entry(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        contract_service.delete_contract(in_memory_db, contract, user_id=user.id)
        mock_log.assert_called_once()


# ── get_contract ──────────────────────────────────────────────────────────────

class TestGetContract:
    def test_returns_contract_for_valid_id(self, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        found = contract_service.get_contract(in_memory_db, contract.id)
        assert found is not None
        assert found.id == contract.id

    def test_returns_none_for_nonexistent_id(self, in_memory_db):
        result = contract_service.get_contract(in_memory_db, 99999)
        assert result is None
