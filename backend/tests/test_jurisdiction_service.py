"""
Tests for app.services.jurisdiction_service.
"""

import pytest
from fastapi import HTTPException

from app.models.contract import Contract, JURISDICTIONS
from app.services.jurisdiction_service import (
    enrich_contract_region,
    get_data_region,
    get_esign_provider,
    validate_jurisdiction,
    validate_jurisdiction_rules,
)


# ── get_esign_provider ────────────────────────────────────────────────────────

class TestGetEsignProvider:
    def _make_contract(self, jurisdiction):
        c = Contract.__new__(Contract)
        c.jurisdiction = jurisdiction
        return c

    def test_in_returns_leegality(self):
        assert get_esign_provider(self._make_contract("IN")) == "leegality"

    def test_us_returns_docusign(self):
        assert get_esign_provider(self._make_contract("US")) == "docusign"

    def test_eu_returns_docusign(self):
        assert get_esign_provider(self._make_contract("EU")) == "docusign"

    def test_apac_returns_docusign(self):
        assert get_esign_provider(self._make_contract("APAC")) == "docusign"

    def test_global_returns_docusign(self):
        assert get_esign_provider(self._make_contract("GLOBAL")) == "docusign"

    def test_none_returns_docusign(self):
        assert get_esign_provider(self._make_contract(None)) == "docusign"


# ── get_data_region ───────────────────────────────────────────────────────────

class TestGetDataRegion:
    def test_in_returns_ap_south_1(self):
        assert get_data_region("IN") == "ap-south-1"

    def test_eu_returns_eu_west_1(self):
        assert get_data_region("EU") == "eu-west-1"

    def test_us_returns_us_east_1(self):
        assert get_data_region("US") == "us-east-1"

    def test_apac_returns_ap_southeast_1(self):
        assert get_data_region("APAC") == "ap-southeast-1"

    def test_global_returns_us_east_1(self):
        assert get_data_region("GLOBAL") == "us-east-1"

    def test_none_returns_us_east_1(self):
        assert get_data_region(None) == "us-east-1"

    def test_unknown_jurisdiction_returns_us_east_1(self):
        assert get_data_region("UNKNOWN") == "us-east-1"

    def test_empty_string_returns_us_east_1(self):
        assert get_data_region("") == "us-east-1"


# ── validate_jurisdiction ─────────────────────────────────────────────────────

class TestValidateJurisdiction:
    @pytest.mark.parametrize("jur", list(JURISDICTIONS))
    def test_valid_jurisdictions_pass_and_return_value(self, jur):
        result = validate_jurisdiction(jur)
        assert result == jur

    @pytest.mark.parametrize("bad", ["XX", "LATAM", "in", "", "US-EAST", "RANDOM"])
    def test_invalid_jurisdiction_raises_value_error(self, bad):
        with pytest.raises(ValueError):
            validate_jurisdiction(bad)


# ── enrich_contract_region ────────────────────────────────────────────────────

class TestEnrichContractRegion:
    def _make_contract(self, jurisdiction=None, data_region=None):
        c = Contract.__new__(Contract)
        c.jurisdiction = jurisdiction
        c.data_region = data_region
        return c

    def test_sets_data_region_if_not_set_and_jurisdiction_present(self):
        c = self._make_contract(jurisdiction="IN", data_region=None)
        enrich_contract_region(c)
        assert c.data_region == "ap-south-1"

    def test_does_not_overwrite_existing_data_region(self):
        c = self._make_contract(jurisdiction="EU", data_region="custom-region")
        enrich_contract_region(c)
        assert c.data_region == "custom-region"

    def test_does_nothing_if_jurisdiction_is_none(self):
        c = self._make_contract(jurisdiction=None, data_region=None)
        enrich_contract_region(c)
        assert c.data_region is None

    def test_us_sets_correct_region(self):
        c = self._make_contract(jurisdiction="US", data_region=None)
        enrich_contract_region(c)
        assert c.data_region == "us-east-1"

    def test_eu_sets_correct_region_when_not_overriding(self):
        c = self._make_contract(jurisdiction="EU", data_region=None)
        enrich_contract_region(c)
        assert c.data_region == "eu-west-1"


# ── validate_jurisdiction_rules ───────────────────────────────────────────────

class TestValidateJurisdictionRules:
    def _make_contract(
        self,
        jurisdiction=None,
        data_region=None,
        governing_law=None,
        counterparty_email=None,
        esign_provider=None,
    ):
        c = Contract.__new__(Contract)
        c.jurisdiction = jurisdiction
        c.data_region = data_region
        c.governing_law = governing_law
        c.counterparty_email = counterparty_email
        c.esign_provider = esign_provider
        return c

    def _valid_us_contract(self):
        return self._make_contract(
            jurisdiction="US",
            counterparty_email="signer@corp.com",
        )

    def test_valid_us_contract_does_not_raise(self):
        """A well-formed US contract should pass all rules."""
        validate_jurisdiction_rules(self._valid_us_contract())

    def test_missing_jurisdiction_raises_422(self):
        c = self._make_contract(
            jurisdiction=None,
            counterparty_email="signer@corp.com",
        )
        with pytest.raises(HTTPException) as exc_info:
            validate_jurisdiction_rules(c)
        assert exc_info.value.status_code == 422
        detail = exc_info.value.detail
        assert any("jurisdiction" in msg.lower() for msg in detail)

    def test_eu_without_data_region_raises_422(self):
        c = self._make_contract(
            jurisdiction="EU",
            data_region=None,
            governing_law="English Law",
            counterparty_email="signer@corp.com",
        )
        with pytest.raises(HTTPException) as exc_info:
            validate_jurisdiction_rules(c)
        assert exc_info.value.status_code == 422
        detail = exc_info.value.detail
        assert any("data_region" in msg for msg in detail)

    def test_eu_without_governing_law_raises_422(self):
        c = self._make_contract(
            jurisdiction="EU",
            data_region="eu-west-1",
            governing_law=None,
            counterparty_email="signer@corp.com",
        )
        with pytest.raises(HTTPException) as exc_info:
            validate_jurisdiction_rules(c)
        assert exc_info.value.status_code == 422
        detail = exc_info.value.detail
        assert any("governing_law" in msg for msg in detail)

    def test_missing_counterparty_email_raises_422(self):
        c = self._make_contract(
            jurisdiction="US",
            counterparty_email=None,
        )
        with pytest.raises(HTTPException) as exc_info:
            validate_jurisdiction_rules(c)
        assert exc_info.value.status_code == 422
        detail = exc_info.value.detail
        assert any("counterparty_email" in msg for msg in detail)

    def test_wrong_esign_provider_for_jurisdiction_raises_422(self):
        """IN requires leegality; using docusign should fail."""
        c = self._make_contract(
            jurisdiction="IN",
            counterparty_email="signer@corp.com",
            esign_provider="docusign",
        )
        with pytest.raises(HTTPException) as exc_info:
            validate_jurisdiction_rules(c)
        assert exc_info.value.status_code == 422
        detail = exc_info.value.detail
        assert any("leegality" in msg or "provider" in msg for msg in detail)

    def test_correct_esign_provider_does_not_raise(self):
        """IN + leegality should be fine."""
        c = self._make_contract(
            jurisdiction="IN",
            counterparty_email="signer@corp.com",
            esign_provider="leegality",
        )
        validate_jurisdiction_rules(c)  # should not raise

    def test_eu_valid_contract_does_not_raise(self):
        """A complete EU contract should pass all rules."""
        c = self._make_contract(
            jurisdiction="EU",
            data_region="eu-west-1",
            governing_law="English Law",
            counterparty_email="signer@eu-corp.com",
        )
        validate_jurisdiction_rules(c)

    def test_multiple_errors_collected_into_single_422(self):
        """Missing jurisdiction AND counterparty_email should both appear in errors."""
        c = self._make_contract(jurisdiction=None, counterparty_email=None)
        with pytest.raises(HTTPException) as exc_info:
            validate_jurisdiction_rules(c)
        assert exc_info.value.status_code == 422
        assert len(exc_info.value.detail) >= 2
