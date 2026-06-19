import pytest
import os
from app.core.config import Settings


class TestSettings:
    """Test application configuration."""

    def test_default_settings(self):
        settings = Settings()
        assert settings.DATABASE_URL == "sqlite:///./cms.db"
        assert settings.SECRET_KEY == "change-me-in-production"
        assert settings.ALGORITHM == "HS256"
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 60
        assert settings.APP_TITLE == "Simple CMS"
        assert settings.APP_VERSION == "0.1.0"
        assert settings.DEBUG is False

    def test_upload_dir_default(self):
        settings = Settings()
        assert settings.UPLOAD_DIR == "./uploads"

    def test_email_disabled_by_default(self):
        settings = Settings()
        assert settings.EMAIL_ENABLED is False

    def test_smtp_defaults(self):
        settings = Settings()
        assert settings.SMTP_HOST == "smtp.gmail.com"
        assert settings.SMTP_PORT == 587
        assert settings.SMTP_USER == ""
        assert settings.SMTP_PASSWORD == ""
        assert settings.EMAIL_FROM == "noreply@cms.local"

    def test_esign_defaults(self):
        settings = Settings()
        assert settings.LEEGALITY_API_KEY == ""
        assert settings.LEEGALITY_BASE_URL == "https://api.leegality.com"
        assert settings.DOCUSIGN_INTEGRATION_KEY == ""
        assert settings.DOCUSIGN_ACCOUNT_ID == ""
        assert settings.DOCUSIGN_PRIVATE_KEY == ""

    def test_frontend_base_url_default(self):
        settings = Settings()
        assert settings.FRONTEND_BASE_URL == "http://localhost:3000"

    def test_settings_from_env(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "postgresql://test")
        monkeypatch.setenv("SECRET_KEY", "test-secret")
        monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120")
        monkeypatch.setenv("DEBUG", "true")

        settings = Settings()
        assert settings.DATABASE_URL == "postgresql://test"
        assert settings.SECRET_KEY == "test-secret"
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 120
        assert settings.DEBUG is True

    def test_settings_extra_fields_ignored(self, monkeypatch):
        monkeypatch.setenv("UNKNOWN_FIELD", "value")
        settings = Settings()
        assert not hasattr(settings, "UNKNOWN_FIELD")

    def test_settings_boolean_parsing(self, monkeypatch):
        monkeypatch.setenv("EMAIL_ENABLED", "1")
        settings = Settings()
        assert settings.EMAIL_ENABLED is True

        monkeypatch.setenv("EMAIL_ENABLED", "false")
        settings = Settings()
        assert settings.EMAIL_ENABLED is False

    def test_settings_integer_parsing(self, monkeypatch):
        monkeypatch.setenv("SMTP_PORT", "465")
        settings = Settings()
        assert settings.SMTP_PORT == 465
        assert isinstance(settings.SMTP_PORT, int)
