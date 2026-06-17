"""
Tests for app.services.audit_service using a real in-memory SQLite session.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest

from app.services import audit_service
from app.models.audit_log import AuditLog


# ── log() ─────────────────────────────────────────────────────────────────────

class TestAuditLog:
    def test_creates_audit_log_with_correct_entity_type(self, in_memory_db):
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="created",
        )
        in_memory_db.commit()
        assert entry.entity_type == "contract"

    def test_creates_audit_log_with_correct_entity_id(self, in_memory_db):
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=42,
            action="updated",
        )
        in_memory_db.commit()
        assert entry.entity_id == 42

    def test_creates_audit_log_with_correct_action(self, in_memory_db):
        entry = audit_service.log(
            in_memory_db,
            entity_type="user",
            entity_id=7,
            action="deleted",
        )
        in_memory_db.commit()
        assert entry.action == "deleted"

    def test_serializes_previous_value_to_json_string(self, in_memory_db):
        prev = {"lifecycle_status": "draft", "title": "Old Title"}
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="updated",
            previous_value=prev,
        )
        in_memory_db.commit()
        assert entry.previous_value is not None
        parsed = json.loads(entry.previous_value)
        assert parsed == prev

    def test_serializes_new_value_to_json_string(self, in_memory_db):
        new = {"lifecycle_status": "review", "note": "moved"}
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="lifecycle:draft->review",
            new_value=new,
        )
        in_memory_db.commit()
        assert entry.new_value is not None
        parsed = json.loads(entry.new_value)
        assert parsed == new

    def test_none_previous_value_stored_as_none(self, in_memory_db):
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="created",
            previous_value=None,
        )
        in_memory_db.commit()
        assert entry.previous_value is None

    def test_none_new_value_stored_as_none(self, in_memory_db):
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="created",
            new_value=None,
        )
        in_memory_db.commit()
        assert entry.new_value is None

    def test_user_id_can_be_none(self, in_memory_db):
        """System/webhook calls don't have a user_id."""
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="esign:webhook:signed",
            user_id=None,
        )
        in_memory_db.commit()
        assert entry.user_id is None

    def test_returns_audit_log_object(self, in_memory_db):
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="created",
        )
        in_memory_db.commit()
        assert isinstance(entry, AuditLog)

    def test_entry_persisted_in_db(self, in_memory_db):
        audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=5,
            action="viewed",
        )
        in_memory_db.commit()
        rows = in_memory_db.query(AuditLog).filter(AuditLog.entity_id == 5).all()
        assert len(rows) == 1

    def test_ip_address_stored(self, in_memory_db):
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="created",
            ip_address="192.168.1.1",
        )
        in_memory_db.commit()
        assert entry.ip_address == "192.168.1.1"

    def test_user_agent_stored(self, in_memory_db):
        entry = audit_service.log(
            in_memory_db,
            entity_type="contract",
            entity_id=1,
            action="created",
            user_agent="TestBrowser/1.0",
        )
        in_memory_db.commit()
        assert entry.user_agent == "TestBrowser/1.0"


# ── get_logs() ────────────────────────────────────────────────────────────────

def _add_log(db, entity_type="contract", entity_id=1, action="created", user_id=None):
    """Helper to add a committed log entry."""
    entry = audit_service.log(
        db,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        user_id=user_id,
    )
    db.commit()
    return entry


class TestGetLogs:
    def test_returns_all_logs_without_filters(self, in_memory_db):
        _add_log(in_memory_db, entity_type="contract", entity_id=1, action="created")
        _add_log(in_memory_db, entity_type="user", entity_id=2, action="updated")
        logs, total = audit_service.get_logs(in_memory_db)
        assert total == 2
        assert len(logs) == 2

    def test_filters_by_entity_type(self, in_memory_db):
        _add_log(in_memory_db, entity_type="contract", entity_id=1, action="created")
        _add_log(in_memory_db, entity_type="user", entity_id=2, action="updated")
        logs, total = audit_service.get_logs(in_memory_db, entity_type="user")
        assert total == 1
        assert logs[0].entity_type == "user"

    def test_filters_by_entity_id(self, in_memory_db):
        _add_log(in_memory_db, entity_type="contract", entity_id=10, action="created")
        _add_log(in_memory_db, entity_type="contract", entity_id=20, action="updated")
        logs, total = audit_service.get_logs(in_memory_db, entity_id=10)
        assert total == 1
        assert logs[0].entity_id == 10

    def test_filters_by_entity_type_and_id(self, in_memory_db):
        _add_log(in_memory_db, entity_type="contract", entity_id=1, action="created")
        _add_log(in_memory_db, entity_type="contract", entity_id=2, action="created")
        _add_log(in_memory_db, entity_type="user", entity_id=1, action="updated")
        logs, total = audit_service.get_logs(in_memory_db, entity_type="contract", entity_id=1)
        assert total == 1
        assert logs[0].entity_type == "contract"
        assert logs[0].entity_id == 1

    def test_respects_skip_and_limit(self, in_memory_db):
        for i in range(5):
            _add_log(in_memory_db, action=f"action_{i}")
        logs, total = audit_service.get_logs(in_memory_db, skip=2, limit=2)
        assert total == 5
        assert len(logs) == 2

    def test_returns_empty_when_no_logs_match(self, in_memory_db):
        _add_log(in_memory_db, entity_type="contract", entity_id=1, action="created")
        logs, total = audit_service.get_logs(in_memory_db, entity_type="template")
        assert total == 0
        assert logs == []

    def test_returns_zero_total_for_empty_db(self, in_memory_db):
        logs, total = audit_service.get_logs(in_memory_db)
        assert total == 0
        assert logs == []

    def test_ordered_by_created_at_desc(self, in_memory_db):
        """Newer entries should appear first."""
        _add_log(in_memory_db, action="first")
        _add_log(in_memory_db, action="second")
        logs, _ = audit_service.get_logs(in_memory_db)
        # Most recently added comes first
        assert logs[0].action == "second"
        assert logs[1].action == "first"

    def test_filters_by_since(self, in_memory_db):
        """Only logs at or after `since` are returned."""
        _add_log(in_memory_db, action="old_action")
        future_since = datetime.now(timezone.utc) + timedelta(hours=1)
        logs, total = audit_service.get_logs(in_memory_db, since=future_since)
        assert total == 0
        assert logs == []
