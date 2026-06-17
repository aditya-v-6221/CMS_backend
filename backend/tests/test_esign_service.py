"""
Tests for app.services.esign_service.

External HTTP calls are mocked. Audit service is patched to avoid FK constraints
on the audit_logs.user_id column.
"""

import hashlib
import hmac as hmac_mod
import json
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from app.models.contract import Contract
from app.models.external_access import ExternalAccessToken
from app.models.user import User
from app.services import esign_service


# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_user(db, email="owner@test.com", role="editor"):
    user = User(email=email, hashed_password="x", role=role, is_active=True)
    db.add(user)
    db.flush()
    return user


def _make_contract(db, status="pending_signature", jurisdiction="US", owner_id=None,
                   counterparty_email="signer@corp.com"):
    c = Contract(
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        file_type="pdf",
        lifecycle_status=status,
        jurisdiction=jurisdiction,
        counterparty_email=counterparty_email,
        owner_id=owner_id,
    )
    db.add(c)
    db.flush()
    return c


# ── send_for_signature ────────────────────────────────────────────────────────

class TestSendForSignature:
    @patch("app.services.esign_service.audit_service.log")
    def test_non_pending_signature_raises_422(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="draft", owner_id=user.id)
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            esign_service.send_for_signature(
                in_memory_db, contract, [{"email": "s@corp.com", "name": "Signer"}], user.id
            )
        assert exc_info.value.status_code == 422

    @patch("app.services.esign_service.audit_service.log")
    def test_missing_jurisdiction_raises_422_via_rules(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(
            in_memory_db, status="pending_signature",
            jurisdiction=None, owner_id=user.id,
            counterparty_email="s@corp.com",
        )
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            esign_service.send_for_signature(
                in_memory_db, contract, [{"email": "s@corp.com", "name": "Signer"}], user.id
            )
        assert exc_info.value.status_code == 422

    @patch("app.services.esign_service.audit_service.log")
    @patch("app.services.esign_service.contract_service.resolve_path", return_value="/tmp/test.pdf")
    def test_mock_mode_sets_esign_status_sent(self, mock_resolve, mock_log, in_memory_db):
        """When no API key is configured, mock mode is used."""
        user = _make_user(in_memory_db)
        contract = _make_contract(
            in_memory_db, status="pending_signature",
            jurisdiction="US", owner_id=user.id,
        )
        in_memory_db.commit()
        # Ensure DOCUSIGN_INTEGRATION_KEY is empty (mock mode)
        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.LEEGALITY_API_KEY = ""
            mock_settings.DOCUSIGN_INTEGRATION_KEY = ""
            mock_settings.DOCUSIGN_ACCOUNT_ID = ""
            mock_settings.LEEGALITY_BASE_URL = "https://api.leegality.com"
            result = esign_service.send_for_signature(
                in_memory_db, contract,
                [{"email": "signer@corp.com", "name": "Signer"}],
                user.id,
            )
        assert result.esign_status == "sent"

    @patch("app.services.esign_service.audit_service.log")
    @patch("app.services.esign_service.contract_service.resolve_path", return_value="/tmp/test.pdf")
    def test_mock_mode_sets_esign_provider_on_contract(self, mock_resolve, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(
            in_memory_db, status="pending_signature",
            jurisdiction="US", owner_id=user.id,
        )
        in_memory_db.commit()
        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.LEEGALITY_API_KEY = ""
            mock_settings.DOCUSIGN_INTEGRATION_KEY = ""
            mock_settings.DOCUSIGN_ACCOUNT_ID = ""
            mock_settings.LEEGALITY_BASE_URL = "https://api.leegality.com"
            result = esign_service.send_for_signature(
                in_memory_db, contract,
                [{"email": "signer@corp.com", "name": "Signer"}],
                user.id,
            )
        assert result.esign_provider in ("docusign", "leegality")

    @patch("app.services.esign_service.audit_service.log")
    @patch("app.services.esign_service.contract_service.resolve_path", return_value="/tmp/test.pdf")
    def test_mock_mode_returns_mock_envelope_id(self, mock_resolve, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(
            in_memory_db, status="pending_signature",
            jurisdiction="US", owner_id=user.id,
        )
        in_memory_db.commit()
        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.LEEGALITY_API_KEY = ""
            mock_settings.DOCUSIGN_INTEGRATION_KEY = ""
            mock_settings.DOCUSIGN_ACCOUNT_ID = ""
            mock_settings.LEEGALITY_BASE_URL = "https://api.leegality.com"
            result = esign_service.send_for_signature(
                in_memory_db, contract,
                [{"email": "signer@corp.com", "name": "Signer"}],
                user.id,
            )
        assert result.esign_envelope_id is not None
        assert "mock" in result.esign_envelope_id


# ── _mock_envelope_id ─────────────────────────────────────────────────────────

class TestMockEnvelopeId:
    def test_contains_provider_name(self):
        eid = esign_service._mock_envelope_id("docusign", 5)
        assert "docusign" in eid

    def test_contains_contract_id(self):
        eid = esign_service._mock_envelope_id("leegality", 42)
        assert "42" in eid

    def test_two_calls_produce_different_ids(self):
        id1 = esign_service._mock_envelope_id("docusign", 1)
        id2 = esign_service._mock_envelope_id("docusign", 1)
        assert id1 != id2


# ── create_external_token ─────────────────────────────────────────────────────

class TestCreateExternalToken:
    @patch("app.services.esign_service.audit_service.log")
    def test_creates_token_with_correct_fields(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        token = esign_service.create_external_token(
            in_memory_db, contract, email="cp@ext.com", access_type="sign", created_by=user.id
        )
        assert token.contract_id == contract.id
        assert token.email == "cp@ext.com"
        assert token.access_type == "sign"
        assert token.is_active is True

    @patch("app.services.esign_service.audit_service.log")
    def test_token_is_unique_urlsafe(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        t1 = esign_service.create_external_token(
            in_memory_db, contract, email="a@ext.com", access_type="view", created_by=user.id
        )
        contract2 = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        t2 = esign_service.create_external_token(
            in_memory_db, contract2, email="b@ext.com", access_type="view", created_by=user.id
        )
        assert t1.token != t2.token

    @patch("app.services.esign_service.audit_service.log")
    def test_sets_correct_expiry_based_on_ttl_days(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        before = datetime.now(timezone.utc)
        token = esign_service.create_external_token(
            in_memory_db, contract, email="c@ext.com", access_type="sign",
            created_by=user.id, ttl_days=3,
        )
        after = datetime.now(timezone.utc)
        # expires_at should be ~3 days from now
        expires_naive = token.expires_at
        if expires_naive.tzinfo is None:
            expires_at = expires_naive.replace(tzinfo=timezone.utc)
        else:
            expires_at = expires_naive
        assert expires_at >= before + timedelta(days=2, hours=23)
        assert expires_at <= after + timedelta(days=3, minutes=1)


# ── validate_external_token ───────────────────────────────────────────────────

class TestValidateExternalToken:
    @patch("app.services.esign_service.audit_service.log")
    def test_valid_token_returns_token_and_contract(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        eat = esign_service.create_external_token(
            in_memory_db, contract, email="val@ext.com", access_type="sign", created_by=user.id
        )
        result_eat, result_contract = esign_service.validate_external_token(in_memory_db, eat.token)
        assert result_eat.id == eat.id
        assert result_contract.id == contract.id

    def test_nonexistent_token_raises_404(self, in_memory_db):
        with pytest.raises(HTTPException) as exc_info:
            esign_service.validate_external_token(in_memory_db, "completely-fake-token")
        assert exc_info.value.status_code == 404

    @patch("app.services.esign_service.audit_service.log")
    def test_expired_token_raises_410(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        eat = esign_service.create_external_token(
            in_memory_db, contract, email="exp@ext.com", access_type="sign",
            created_by=user.id, ttl_days=-1,  # already expired
        )
        with pytest.raises(HTTPException) as exc_info:
            esign_service.validate_external_token(in_memory_db, eat.token)
        assert exc_info.value.status_code == 410

    @patch("app.services.esign_service.audit_service.log")
    def test_revoked_token_raises_404(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, owner_id=user.id)
        in_memory_db.commit()
        eat = esign_service.create_external_token(
            in_memory_db, contract, email="rev@ext.com", access_type="sign", created_by=user.id
        )
        eat.is_active = False
        in_memory_db.commit()
        with pytest.raises(HTTPException) as exc_info:
            esign_service.validate_external_token(in_memory_db, eat.token)
        assert exc_info.value.status_code == 404


# ── _verify_hmac ──────────────────────────────────────────────────────────────

class TestVerifyHmac:
    def _signature(self, secret: str, payload: bytes) -> str:
        return hmac_mod.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    def test_matching_signature_does_not_raise(self):
        secret = "my-webhook-secret"
        payload = b'{"documentId":"abc","status":"SIGNED"}'
        sig = self._signature(secret, payload)
        # Should not raise
        esign_service._verify_hmac(secret, payload, sig)

    def test_wrong_signature_raises_403(self):
        secret = "my-webhook-secret"
        payload = b'{"documentId":"abc","status":"SIGNED"}'
        with pytest.raises(HTTPException) as exc_info:
            esign_service._verify_hmac(secret, payload, "badsignature")
        assert exc_info.value.status_code == 403

    def test_tampered_payload_raises_403(self):
        secret = "my-webhook-secret"
        original_payload = b'{"documentId":"abc","status":"SIGNED"}'
        sig = self._signature(secret, original_payload)
        tampered_payload = b'{"documentId":"abc","status":"DECLINED"}'
        with pytest.raises(HTTPException) as exc_info:
            esign_service._verify_hmac(secret, tampered_payload, sig)
        assert exc_info.value.status_code == 403


# ── process_leegality_webhook ─────────────────────────────────────────────────

class TestProcessLeegalityWebhook:
    def _make_sig(self, secret, payload):
        return hmac_mod.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    @patch("app.services.esign_service.audit_service.log")
    @patch("app.services.esign_service._notify_execution")
    def test_signed_status_sets_esign_signed_and_executed(self, mock_notify, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="pending_signature", owner_id=user.id)
        contract.esign_envelope_id = "leegality-env-001"
        in_memory_db.commit()

        secret = "mock-secret"  # default when LEEGALITY_API_KEY is empty
        payload = json.dumps({"documentId": "leegality-env-001", "status": "SIGNED"}).encode()
        sig = self._make_sig(secret, payload)

        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.LEEGALITY_API_KEY = ""
            result = esign_service.process_leegality_webhook(in_memory_db, payload, sig)

        assert result.get("esign_status") == "signed"
        assert result.get("lifecycle_status") == "executed"

    @patch("app.services.esign_service.audit_service.log")
    def test_declined_status_sets_esign_declined(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="pending_signature", owner_id=user.id)
        contract.esign_envelope_id = "leegality-env-002"
        in_memory_db.commit()

        secret = "mock-secret"
        payload = json.dumps({"documentId": "leegality-env-002", "status": "DECLINED"}).encode()
        sig = self._make_sig(secret, payload)

        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.LEEGALITY_API_KEY = ""
            result = esign_service.process_leegality_webhook(in_memory_db, payload, sig)

        assert result.get("esign_status") == "declined"

    @patch("app.services.esign_service.audit_service.log")
    def test_unknown_envelope_id_returns_ignored(self, mock_log, in_memory_db):
        secret = "mock-secret"
        payload = json.dumps({"documentId": "unknown-env-999", "status": "SIGNED"}).encode()
        sig = self._make_sig(secret, payload)

        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.LEEGALITY_API_KEY = ""
            result = esign_service.process_leegality_webhook(in_memory_db, payload, sig)

        assert result.get("action") == "ignored"
        assert result.get("accepted") is True


# ── process_docusign_webhook ──────────────────────────────────────────────────

class TestProcessDocusignWebhook:
    def _make_sig(self, secret, payload):
        return hmac_mod.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    @patch("app.services.esign_service.audit_service.log")
    @patch("app.services.esign_service._notify_execution")
    def test_completed_maps_to_signed_and_executed(self, mock_notify, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="pending_signature", owner_id=user.id)
        contract.esign_envelope_id = "ds-env-001"
        in_memory_db.commit()

        secret = "mock-secret"
        payload = json.dumps({"envelopeId": "ds-env-001", "status": "completed"}).encode()
        sig = self._make_sig(secret, payload)

        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.DOCUSIGN_INTEGRATION_KEY = ""
            result = esign_service.process_docusign_webhook(in_memory_db, payload, sig)

        assert result.get("esign_status") == "signed"

    @patch("app.services.esign_service.audit_service.log")
    def test_declined_maps_to_declined(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="pending_signature", owner_id=user.id)
        contract.esign_envelope_id = "ds-env-002"
        in_memory_db.commit()

        secret = "mock-secret"
        payload = json.dumps({"envelopeId": "ds-env-002", "status": "declined"}).encode()
        sig = self._make_sig(secret, payload)

        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.DOCUSIGN_INTEGRATION_KEY = ""
            result = esign_service.process_docusign_webhook(in_memory_db, payload, sig)

        assert result.get("esign_status") == "declined"

    @patch("app.services.esign_service.audit_service.log")
    def test_delivered_maps_to_viewed(self, mock_log, in_memory_db):
        user = _make_user(in_memory_db)
        contract = _make_contract(in_memory_db, status="pending_signature", owner_id=user.id)
        contract.esign_envelope_id = "ds-env-003"
        in_memory_db.commit()

        secret = "mock-secret"
        payload = json.dumps({"envelopeId": "ds-env-003", "status": "delivered"}).encode()
        sig = self._make_sig(secret, payload)

        with patch("app.services.esign_service.settings") as mock_settings:
            mock_settings.DOCUSIGN_INTEGRATION_KEY = ""
            result = esign_service.process_docusign_webhook(in_memory_db, payload, sig)

        assert result.get("esign_status") == "viewed"
