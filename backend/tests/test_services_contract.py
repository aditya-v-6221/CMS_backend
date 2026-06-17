"""
Unit tests for app.services.contract_service module.
Tests contract creation, retrieval, updates, and file operations.
"""
import pytest
from unittest.mock import Mock, MagicMock, patch, mock_open
from datetime import date, datetime, timedelta
from pathlib import Path
from io import BytesIO

from fastapi import UploadFile

from app.services.contract_service import (
    create_contract,
    get_contract,
    list_contracts,
    update_contract,
    delete_contract,
    to_csv_row,
    CSV_HEADERS,
    resolve_path,
)
from app.models.contract import Contract


class TestResolv ePath:
    """Test path resolution."""

    def test_resolve_path_absolute(self):
        """Absolute path should be returned as-is."""
        abs_path = "/tmp/uploads/file.pdf"
        result = resolve_path(abs_path)
        assert result == abs_path

    @patch('app.services.contract_service._upload_dir')
    def test_resolve_path_relative(self, mock_upload_dir):
        """Relative path should be resolved against upload dir."""
        mock_upload_dir.return_value = Path("/var/uploads")
        result = resolve_path("uploads/test.pdf")
        # Should extract filename and join with upload dir
        assert "/var/uploads" in result
        assert "test.pdf" in result


class TestCreateContract:
    """Test contract creation."""

    @patch('app.services.contract_service._save_file')
    @patch('app.services.contract_service.audit_service.log')
    @patch('app.services.contract_service.version_service.ensure_initial_version')
    def test_create_contract_minimal(self, mock_version, mock_audit, mock_save):
        """Create contract with minimal required fields."""
        mock_db = Mock()
        mock_save.return_value = ("/path/to/file.pdf", "pdf", 1024)

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.pdf"
        mock_file.file = BytesIO(b"PDF content")

        result = create_contract(mock_db, owner_id=1, file=mock_file)

        # Verify database interactions
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

        # Verify contract object
        added_contract = mock_db.add.call_args[0][0]
        assert added_contract.original_filename == "test.pdf"
        assert added_contract.file_path == "/path/to/file.pdf"
        assert added_contract.file_type == "pdf"
        assert added_contract.file_size_bytes == 1024
        assert added_contract.lifecycle_status == "draft"
        assert added_contract.owner_id == 1

    @patch('app.services.contract_service._save_file')
    @patch('app.services.contract_service.audit_service.log')
    @patch('app.services.contract_service.version_service.ensure_initial_version')
    def test_create_contract_all_fields(self, mock_version, mock_audit, mock_save):
        """Create contract with all optional fields."""
        mock_db = Mock()
        mock_save.return_value = ("/path/to/file.pdf", "pdf", 2048)

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "contract.pdf"
        mock_file.file = BytesIO(b"content")

        result = create_contract(
            mock_db,
            owner_id=5,
            file=mock_file,
            title="Test Contract",
            description="Contract description",
            contract_type="NDA",
            department="Legal",
            jurisdiction="IN",
            governing_law="Indian Contract Act",
            data_region="Asia",
            counterparty_name="Acme Corp",
            counterparty_email="contact@acme.com",
            effective_date=date(2026, 1, 1),
            expiry_date=date(2027, 1, 1),
        )

        added_contract = mock_db.add.call_args[0][0]
        assert added_contract.title == "Test Contract"
        assert added_contract.description == "Contract description"
        assert added_contract.contract_type == "NDA"
        assert added_contract.department == "Legal"
        assert added_contract.jurisdiction == "IN"
        assert added_contract.governing_law == "Indian Contract Act"
        assert added_contract.counterparty_name == "Acme Corp"
        assert added_contract.effective_date == date(2026, 1, 1)

    @patch('app.services.contract_service._save_file')
    @patch('app.services.contract_service.audit_service.log')
    @patch('app.services.contract_service.version_service.ensure_initial_version')
    def test_create_contract_docx_file(self, mock_version, mock_audit, mock_save):
        """Create contract with DOCX file."""
        mock_db = Mock()
        mock_save.return_value = ("/path/to/file.docx", "docx", 3072)

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "contract.docx"
        mock_file.file = BytesIO(b"DOCX content")

        create_contract(mock_db, owner_id=2, file=mock_file)

        added_contract = mock_db.add.call_args[0][0]
        assert added_contract.file_type == "docx"
        assert added_contract.original_pdf_url is None  # Not a PDF

    @patch('app.services.contract_service._save_file')
    @patch('app.services.contract_service.audit_service.log')
    @patch('app.services.contract_service.version_service.ensure_initial_version')
    def test_create_contract_audit_logged(self, mock_version, mock_audit, mock_save):
        """Contract creation should be logged."""
        mock_db = Mock()
        mock_save.return_value = ("/path/file.pdf", "pdf", 1024)

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.pdf"
        mock_file.file = BytesIO(b"content")

        create_contract(mock_db, owner_id=10, file=mock_file, title="Audited Contract")

        mock_audit.assert_called_once()
        call_args = mock_audit.call_args[1]
        assert call_args["entity_type"] == "contract"
        assert call_args["action"] == "created"
        assert call_args["user_id"] == 10

    @patch('app.services.contract_service._save_file')
    @patch('app.services.contract_service.audit_service.log')
    @patch('app.services.contract_service.version_service.ensure_initial_version')
    def test_create_contract_version_error_resilient(self, mock_version, mock_audit, mock_save):
        """Contract creation should continue even if versioning fails."""
        mock_db = Mock()
        mock_save.return_value = ("/path/file.pdf", "pdf", 1024)
        mock_version.side_effect = Exception("Version error")

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.pdf"
        mock_file.file = BytesIO(b"content")

        # Should not raise, contract creation proceeds
        result = create_contract(mock_db, owner_id=1, file=mock_file)

        mock_db.commit.assert_called_once()


class TestGetContract:
    """Test contract retrieval."""

    def test_get_contract_exists(self):
        """Should return existing contract."""
        mock_db = Mock()
        mock_contract = Contract(
            id=1,
            original_filename="test.pdf",
            file_path="/path/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
        )

        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_contract
        mock_db.query.return_value = mock_query

        result = get_contract(mock_db, 1)
        assert result == mock_contract

    def test_get_contract_not_found(self):
        """Should return None for non-existent contract."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db.query.return_value = mock_query

        result = get_contract(mock_db, 999)
        assert result is None


class TestListContracts:
    """Test contract listing with filters."""

    def test_list_contracts_no_filters(self):
        """Should list all contracts with default pagination."""
        mock_db = Mock()
        mock_contracts = [
            Contract(
                id=i,
                original_filename=f"contract{i}.pdf",
                file_path=f"/path/{i}.pdf",
                file_type="pdf",
                lifecycle_status="draft"
            )
            for i in range(1, 6)
        ]

        mock_query = Mock()
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 5
        mock_query.offset.return_value.limit.return_value.all.return_value = mock_contracts
        mock_db.query.return_value = mock_query

        contracts, total = list_contracts(mock_db)

        assert len(contracts) == 5
        assert total == 5
        mock_query.offset.assert_called_with(0)
        mock_query.offset.return_value.limit.assert_called_with(50)

    def test_list_contracts_lifecycle_status_filter(self):
        """Should filter by lifecycle status."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 2
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(mock_db, lifecycle_status="executed")

        # Verify filter was applied
        assert mock_query.filter.called

    def test_list_contracts_jurisdiction_filter(self):
        """Should filter by jurisdiction."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 3
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(mock_db, jurisdiction="IN")

        assert mock_query.filter.called

    def test_list_contracts_contract_type_filter(self):
        """Should filter by contract type."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 1
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(mock_db, contract_type="NDA")

        assert mock_query.filter.called

    def test_list_contracts_counterparty_filter(self):
        """Should filter by counterparty name (partial match)."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 2
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(mock_db, counterparty="Acme")

        assert mock_query.filter.called

    def test_list_contracts_department_filter(self):
        """Should filter by department."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 4
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(mock_db, department="Legal")

        assert mock_query.filter.called

    def test_list_contracts_owner_filter(self):
        """Should filter by owner ID."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 3
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(mock_db, owner_id=5)

        assert mock_query.filter.called

    def test_list_contracts_expiring_in_filter(self):
        """Should filter by expiring in X days."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 2
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(mock_db, expiring_in=30)

        # Verify filter includes expiry date check
        assert mock_query.filter.called

    def test_list_contracts_date_range_filter(self):
        """Should filter by creation date range."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 5
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(
            mock_db,
            date_from=date(2026, 1, 1),
            date_to=date(2026, 12, 31)
        )

        # Both filters should be applied
        assert mock_query.filter.call_count >= 2

    def test_list_contracts_pagination(self):
        """Should respect custom pagination."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 100
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(mock_db, skip=20, limit=10)

        mock_query.offset.assert_called_with(20)
        mock_query.offset.return_value.limit.assert_called_with(10)

    def test_list_contracts_multiple_filters(self):
        """Should apply multiple filters together."""
        mock_db = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count.return_value = 1
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        list_contracts(
            mock_db,
            lifecycle_status="executed",
            jurisdiction="IN",
            contract_type="MSA",
            department="Legal"
        )

        # Multiple filters applied
        assert mock_query.filter.call_count >= 4


class TestUpdateContract:
    """Test contract updates."""

    @patch('app.services.contract_service.audit_service.log')
    def test_update_contract_single_field(self, mock_audit):
        """Should update single field and log change."""
        mock_db = Mock()
        mock_contract = Contract(
            id=1,
            original_filename="test.pdf",
            file_path="/path/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            title="Old Title"
        )

        data = {"title": "New Title"}
        result = update_contract(mock_db, mock_contract, data, user_id=10)

        assert mock_contract.title == "New Title"
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()
        mock_audit.assert_called_once()

    @patch('app.services.contract_service.audit_service.log')
    def test_update_contract_multiple_fields(self, mock_audit):
        """Should update multiple fields."""
        mock_db = Mock()
        mock_contract = Contract(
            id=2,
            original_filename="test.pdf",
            file_path="/path/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            title="Old",
            description="Old desc",
            jurisdiction=None
        )

        data = {
            "title": "Updated Title",
            "description": "Updated description",
            "jurisdiction": "EU"
        }
        update_contract(mock_db, mock_contract, data, user_id=5)

        assert mock_contract.title == "Updated Title"
        assert mock_contract.description == "Updated description"
        assert mock_contract.jurisdiction == "EU"

    @patch('app.services.contract_service.audit_service.log')
    def test_update_contract_ignores_none(self, mock_audit):
        """Should skip None values."""
        mock_db = Mock()
        mock_contract = Contract(
            id=3,
            original_filename="test.pdf",
            file_path="/path/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            title="Original"
        )

        data = {"title": None, "jurisdiction": "IN"}
        update_contract(mock_db, mock_contract, data, user_id=1)

        # title should remain unchanged
        assert mock_contract.title == "Original"
        assert mock_contract.jurisdiction == "IN"

    @patch('app.services.contract_service.audit_service.log')
    def test_update_contract_audit_logged(self, mock_audit):
        """Should log update in audit."""
        mock_db = Mock()
        mock_contract = Contract(
            id=4,
            original_filename="test.pdf",
            file_path="/path/file.pdf",
            file_type="pdf",
            lifecycle_status="draft"
        )

        data = {"lifecycle_status": "review"}
        update_contract(mock_db, mock_contract, data, user_id=20)

        mock_audit.assert_called_once()
        call_args = mock_audit.call_args[1]
        assert call_args["entity_type"] == "contract"
        assert call_args["entity_id"] == 4
        assert call_args["action"] == "updated"
        assert call_args["user_id"] == 20


class TestDeleteContract:
    """Test contract deletion."""

    @patch('app.services.contract_service.audit_service.log')
    def test_delete_contract(self, mock_audit):
        """Should delete contract and log action."""
        mock_db = Mock()
        mock_contract = Contract(
            id=1,
            original_filename="test.pdf",
            file_path="/path/file.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            title="To Delete"
        )

        delete_contract(mock_db, mock_contract, user_id=15)

        mock_db.delete.assert_called_once_with(mock_contract)
        mock_db.commit.assert_called_once()
        mock_audit.assert_called_once()

    @patch('app.services.contract_service.audit_service.log')
    def test_delete_contract_audit_logged(self, mock_audit):
        """Should log deletion in audit."""
        mock_db = Mock()
        mock_contract = Contract(
            id=2,
            original_filename="test.pdf",
            file_path="/path/file.pdf",
            file_type="pdf",
            lifecycle_status="executed",
            title="Deleted Contract"
        )

        delete_contract(mock_db, mock_contract, user_id=25)

        call_args = mock_audit.call_args[1]
        assert call_args["entity_type"] == "contract"
        assert call_args["entity_id"] == 2
        assert call_args["action"] == "deleted"
        assert call_args["user_id"] == 25


class TestToCSVRow:
    """Test CSV export formatting."""

    def test_to_csv_row_all_fields(self):
        """Should format contract with all fields to CSV row."""
        contract = Contract(
            id=1,
            original_filename="test.pdf",
            file_path="/path/file.pdf",
            file_type="pdf",
            lifecycle_status="executed",
            title="Test Contract",
            contract_type="NDA",
            jurisdiction="IN",
            counterparty_name="Acme Corp",
            department="Legal",
            expiry_date=date(2027, 12, 31),
            created_at=datetime(2026, 1, 1, 10, 0, 0)
        )

        row = to_csv_row(contract)

        assert row[0] == "1"
        assert row[1] == "Test Contract"
        assert row[2] == "executed"
        assert row[3] == "NDA"
        assert row[4] == "IN"
        assert row[5] == "Acme Corp"
        assert row[6] == "Legal"
        assert row[7] == "2027-12-31"
        assert row[8] == "2026-01-01"

    def test_to_csv_row_minimal_fields(self):
        """Should handle contract with minimal fields."""
        contract = Contract(
            id=2,
            original_filename="minimal.pdf",
            file_path="/path/minimal.pdf",
            file_type="pdf",
            lifecycle_status="draft",
            title=None,
            contract_type=None,
            jurisdiction=None,
            counterparty_name=None,
            department=None,
            expiry_date=None,
            created_at=datetime(2026, 6, 15)
        )

        row = to_csv_row(contract)

        assert row[0] == "2"
        assert row[1] == ""  # Empty title
        assert row[2] == "draft"
        assert row[3] == ""  # Empty type
        assert row[4] == ""  # Empty jurisdiction
        assert row[5] == ""  # Empty counterparty
        assert row[6] == ""  # Empty department
        assert row[7] == ""  # Empty expiry
        assert row[8] == "2026-06-15"

    def test_csv_headers(self):
        """CSV headers should match row structure."""
        assert len(CSV_HEADERS) == 9
        assert CSV_HEADERS[0] == "id"
        assert CSV_HEADERS[1] == "title"
        assert CSV_HEADERS[8] == "created_at"
