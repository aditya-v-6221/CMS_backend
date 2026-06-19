import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.user import User
from app.services.audit_service import log, get_logs


class TestAuditLog:
    """Test audit logging functionality."""

    def test_log_basic_entry(self, test_db: Session):
        entry = log(
            test_db,
            entity_type="contract",
            entity_id=1,
            action="created",
            user_id=1
        )
        assert entry.id is not None
        assert entry.entity_type == "contract"
        assert entry.entity_id == 1
        assert entry.action == "created"
        assert entry.user_id == 1

    def test_log_with_previous_and_new_values(self, test_db: Session):
        previous = {"status": "draft"}
        new = {"status": "review"}
        entry = log(
            test_db,
            entity_type="contract",
            entity_id=2,
            action="updated",
            user_id=1,
            previous_value=previous,
            new_value=new
        )
        assert entry.previous_value == json.dumps(previous)
        assert entry.new_value == json.dumps(new)

    def test_log_without_user_id(self, test_db: Session):
        entry = log(
            test_db,
            entity_type="contract",
            entity_id=3,
            action="webhook_received"
        )
        assert entry.user_id is None

    def test_log_with_ip_and_user_agent(self, test_db: Session):
        entry = log(
            test_db,
            entity_type="user",
            entity_id=1,
            action="login",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0"
        )
        assert entry.ip_address == "192.168.1.1"
        assert entry.user_agent == "Mozilla/5.0"

    def test_log_null_entity_id(self, test_db: Session):
        entry = log(
            test_db,
            entity_type="system",
            entity_id=None,
            action="startup"
        )
        assert entry.entity_id is None

    def test_log_empty_values(self, test_db: Session):
        entry = log(
            test_db,
            entity_type="contract",
            entity_id=1,
            action="created",
            previous_value={},
            new_value={}
        )
        assert entry.previous_value == "{}"
        assert entry.new_value == "{}"

    def test_log_complex_nested_values(self, test_db: Session):
        complex_value = {
            "nested": {"key": "value"},
            "list": [1, 2, 3],
            "status": "approved"
        }
        entry = log(
            test_db,
            entity_type="contract",
            entity_id=1,
            action="updated",
            new_value=complex_value
        )
        parsed = json.loads(entry.new_value)
        assert parsed["nested"]["key"] == "value"
        assert parsed["list"] == [1, 2, 3]


class TestGetLogs:
    """Test audit log retrieval."""

    def test_get_logs_empty_db(self, test_db: Session):
        logs, total = get_logs(test_db)
        assert logs == []
        assert total == 0

    def test_get_logs_all(self, test_db: Session):
        log(test_db, entity_type="contract", entity_id=1, action="created")
        log(test_db, entity_type="contract", entity_id=2, action="updated")
        test_db.commit()

        logs, total = get_logs(test_db)
        assert len(logs) == 2
        assert total == 2

    def test_get_logs_filter_by_entity_type(self, test_db: Session):
        log(test_db, entity_type="contract", entity_id=1, action="created")
        log(test_db, entity_type="user", entity_id=1, action="created")
        test_db.commit()

        logs, total = get_logs(test_db, entity_type="contract")
        assert len(logs) == 1
        assert total == 1
        assert logs[0].entity_type == "contract"

    def test_get_logs_filter_by_entity_id(self, test_db: Session):
        log(test_db, entity_type="contract", entity_id=1, action="created")
        log(test_db, entity_type="contract", entity_id=1, action="updated")
        log(test_db, entity_type="contract", entity_id=2, action="created")
        test_db.commit()

        logs, total = get_logs(test_db, entity_id=1)
        assert len(logs) == 2
        assert total == 2
        assert all(entry.entity_id == 1 for entry in logs)

    def test_get_logs_filter_by_entity_type_and_id(self, test_db: Session):
        log(test_db, entity_type="contract", entity_id=1, action="created")
        log(test_db, entity_type="contract", entity_id=2, action="created")
        log(test_db, entity_type="user", entity_id=1, action="created")
        test_db.commit()

        logs, total = get_logs(test_db, entity_type="contract", entity_id=1)
        assert len(logs) == 1
        assert total == 1
        assert logs[0].entity_type == "contract"
        assert logs[0].entity_id == 1

    def test_get_logs_filter_by_since(self, test_db: Session):
        log(test_db, entity_type="contract", entity_id=1, action="created")
        test_db.commit()

        cutoff = datetime.now(timezone.utc) + timedelta(seconds=1)
        logs, total = get_logs(test_db, since=cutoff)
        assert len(logs) == 0
        assert total == 0

    def test_get_logs_pagination_skip(self, test_db: Session):
        for i in range(5):
            log(test_db, entity_type="contract", entity_id=i, action="created")
        test_db.commit()

        logs, total = get_logs(test_db, skip=2)
        assert len(logs) == 3
        assert total == 5

    def test_get_logs_pagination_limit(self, test_db: Session):
        for i in range(10):
            log(test_db, entity_type="contract", entity_id=i, action="created")
        test_db.commit()

        logs, total = get_logs(test_db, limit=5)
        assert len(logs) == 5
        assert total == 10

    def test_get_logs_ordered_by_created_at_desc(self, test_db: Session):
        log(test_db, entity_type="contract", entity_id=1, action="first")
        log(test_db, entity_type="contract", entity_id=2, action="second")
        log(test_db, entity_type="contract", entity_id=3, action="third")
        test_db.commit()

        logs, _ = get_logs(test_db)
        assert logs[0].action == "third"
        assert logs[1].action == "second"
        assert logs[2].action == "first"

    def test_get_logs_zero_limit(self, test_db: Session):
        log(test_db, entity_type="contract", entity_id=1, action="created")
        test_db.commit()

        logs, total = get_logs(test_db, limit=0)
        assert len(logs) == 0
        assert total == 1

    def test_get_logs_skip_exceeds_total(self, test_db: Session):
        log(test_db, entity_type="contract", entity_id=1, action="created")
        test_db.commit()

        logs, total = get_logs(test_db, skip=10)
        assert len(logs) == 0
        assert total == 1
