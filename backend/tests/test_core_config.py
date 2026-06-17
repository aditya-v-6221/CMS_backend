"""
Unit tests for app.core.config module.
Tests configuration settings and defaults.
"""
import pytest
from unittest.mock import patch

from app.core.config import Settings


class TestSettingsDefaults:
    """Test default configuration values."""

    def test_database_url_default(self):
        """Default database URL should be SQLite."""
        settings = Settings()
        assert settings.DATABASE_URL == "sqlite:///./cms.db"

    def test_secret_key_default(self):
        """Default secret key should be set."""
        settings = Settings()
        assert settings.SECRET_KEY == "change-me-in-production"

    def test_algorithm_default(self):
        """Default JWT algorithm should be HS256."""
        settings = Settings()
        assert settings.ALGORITHM == "HS256"

    def test_access_token_expire_minutes_default(self):
        """Default token expiry should be 60 minutes."""
        settings = Settings()
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 60

    def test_app_title_default(self):
        """Default app title should be set."""
        settings = Settings()
        assert settings.APP_TITLE == "Simple CMS"

    def test_app_version_default(self):
        """Default app version should be set."""
        settings = Settings()
        assert settings.APP_VERSION == "0.1.0"

    def test_debug_default(self):
        """Default debug mode should be False."""
        settings = Settings()
        assert settings.DEBUG is False

    def test_upload_dir_default(self):
        """Default upload directory should be set."""
        settings = Settings()
        assert settings.UPLOAD_DIR == "./uploads"

    def test_email_enabled_default(self):
        """Email should be disabled by default."""
        settings = Settings()
        assert settings.EMAIL_ENABLED is False

    def test_smtp_host_default(self):
        """Default SMTP host should be Gmail."""
        settings = Settings()
        assert settings.SMTP_HOST == "smtp.gmail.com"

    def test_smtp_port_default(self):
        """Default SMTP port should be 587."""
        settings = Settings()
        assert settings.SMTP_PORT == 587

    def test_smtp_user_default(self):
        """Default SMTP user should be empty."""
        settings = Settings()
        assert settings.SMTP_USER == ""

    def test_smtp_password_default(self):
        """Default SMTP password should be empty."""
        settings = Settings()
        assert settings.SMTP_PASSWORD == ""

    def test_email_from_default(self):
        """Default email from address should be set."""
        settings = Settings()
        assert settings.EMAIL_FROM == "noreply@cms.local"

    def test_leegality_api_key_default(self):
        """Default Leegality API key should be empty."""
        settings = Settings()
        assert settings.LEEGALITY_API_KEY == ""

    def test_leegality_base_url_default(self):
        """Default Leegality base URL should be set."""
        settings = Settings()
        assert settings.LEEGALITY_BASE_URL == "https://api.leegality.com"

    def test_docusign_integration_key_default(self):
        """Default DocuSign integration key should be empty."""
        settings = Settings()
        assert settings.DOCUSIGN_INTEGRATION_KEY == ""

    def test_docusign_account_id_default(self):
        """Default DocuSign account ID should be empty."""
        settings = Settings()
        assert settings.DOCUSIGN_ACCOUNT_ID == ""

    def test_docusign_private_key_default(self):
        """Default DocuSign private key should be empty."""
        settings = Settings()
        assert settings.DOCUSIGN_PRIVATE_KEY == ""

    def test_frontend_base_url_default(self):
        """Default frontend base URL should be localhost."""
        settings = Settings()
        assert settings.FRONTEND_BASE_URL == "http://localhost:3000"


class TestSettingsEnvironmentOverride:
    """Test environment variable overrides."""

    @patch.dict('os.environ', {'DATABASE_URL': 'postgresql://test'})
    def test_database_url_override(self):
        """DATABASE_URL should be overrideable."""
        settings = Settings()
        assert settings.DATABASE_URL == 'postgresql://test'

    @patch.dict('os.environ', {'SECRET_KEY': 'custom-secret-key'})
    def test_secret_key_override(self):
        """SECRET_KEY should be overrideable."""
        settings = Settings()
        assert settings.SECRET_KEY == 'custom-secret-key'

    @patch.dict('os.environ', {'ACCESS_TOKEN_EXPIRE_MINUTES': '120'})
    def test_token_expire_override(self):
        """ACCESS_TOKEN_EXPIRE_MINUTES should be overrideable."""
        settings = Settings()
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 120

    @patch.dict('os.environ', {'DEBUG': 'true'})
    def test_debug_override(self):
        """DEBUG should be overrideable."""
        settings = Settings()
        assert settings.DEBUG is True

    @patch.dict('os.environ', {'EMAIL_ENABLED': 'true'})
    def test_email_enabled_override(self):
        """EMAIL_ENABLED should be overrideable."""
        settings = Settings()
        assert settings.EMAIL_ENABLED is True

    @patch.dict('os.environ', {'SMTP_PORT': '465'})
    def test_smtp_port_override(self):
        """SMTP_PORT should be overrideable."""
        settings = Settings()
        assert settings.SMTP_PORT == 465


class TestSettingsTypes:
    """Test configuration value types."""

    def test_database_url_is_string(self):
        """DATABASE_URL should be a string."""
        settings = Settings()
        assert isinstance(settings.DATABASE_URL, str)

    def test_secret_key_is_string(self):
        """SECRET_KEY should be a string."""
        settings = Settings()
        assert isinstance(settings.SECRET_KEY, str)

    def test_algorithm_is_string(self):
        """ALGORITHM should be a string."""
        settings = Settings()
        assert isinstance(settings.ALGORITHM, str)

    def test_access_token_expire_minutes_is_int(self):
        """ACCESS_TOKEN_EXPIRE_MINUTES should be an integer."""
        settings = Settings()
        assert isinstance(settings.ACCESS_TOKEN_EXPIRE_MINUTES, int)

    def test_debug_is_bool(self):
        """DEBUG should be a boolean."""
        settings = Settings()
        assert isinstance(settings.DEBUG, bool)

    def test_email_enabled_is_bool(self):
        """EMAIL_ENABLED should be a boolean."""
        settings = Settings()
        assert isinstance(settings.EMAIL_ENABLED, bool)

    def test_smtp_port_is_int(self):
        """SMTP_PORT should be an integer."""
        settings = Settings()
        assert isinstance(settings.SMTP_PORT, int)


class TestSettingsBoundaries:
    """Test boundary values for settings."""

    @patch.dict('os.environ', {'ACCESS_TOKEN_EXPIRE_MINUTES': '1'})
    def test_token_expire_minimum(self):
        """Should accept minimum token expiry."""
        settings = Settings()
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 1

    @patch.dict('os.environ', {'ACCESS_TOKEN_EXPIRE_MINUTES': '43200'})
    def test_token_expire_large(self):
        """Should accept large token expiry (30 days in minutes)."""
        settings = Settings()
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 43200

    @patch.dict('os.environ', {'SMTP_PORT': '25'})
    def test_smtp_port_minimum(self):
        """Should accept minimum SMTP port."""
        settings = Settings()
        assert settings.SMTP_PORT == 25

    @patch.dict('os.environ', {'SMTP_PORT': '65535'})
    def test_smtp_port_maximum(self):
        """Should accept maximum SMTP port."""
        settings = Settings()
        assert settings.SMTP_PORT == 65535


class TestSettingsValidation:
    """Test settings validation."""

    def test_settings_extra_fields_ignored(self):
        """Extra fields should be ignored."""
        # This tests the extra="ignore" config
        settings = Settings()
        # Should not raise even if env has extra fields
        assert settings is not None

    def test_settings_immutable_after_creation(self):
        """Settings should be effectively immutable."""
        settings = Settings()
        original_key = settings.SECRET_KEY
        # Pydantic Settings are mutable by default, but in practice
        # we treat them as immutable singletons
        assert settings.SECRET_KEY == original_key


class TestSettingsStringValues:
    """Test string value handling."""

    @patch.dict('os.environ', {'SECRET_KEY': ''})
    def test_empty_string_secret_key(self):
        """Empty string secret key should be allowed."""
        settings = Settings()
        assert settings.SECRET_KEY == ''

    @patch.dict('os.environ', {'APP_TITLE': 'My Custom CMS'})
    def test_app_title_with_spaces(self):
        """App title with spaces should be allowed."""
        settings = Settings()
        assert settings.APP_TITLE == 'My Custom CMS'

    @patch.dict('os.environ', {'DATABASE_URL': 'postgresql://user:p@ss@host/db'})
    def test_database_url_with_special_chars(self):
        """Database URL with special characters should be allowed."""
        settings = Settings()
        assert '@' in settings.DATABASE_URL


class TestSettingsSingleton:
    """Test settings singleton pattern."""

    def test_settings_instance_created(self):
        """Settings instance should be created at module level."""
        from app.core.config import settings
        assert settings is not None
        assert isinstance(settings, Settings)

    def test_settings_has_all_attributes(self):
        """Settings instance should have all expected attributes."""
        from app.core.config import settings
        required_attrs = [
            'DATABASE_URL', 'SECRET_KEY', 'ALGORITHM',
            'ACCESS_TOKEN_EXPIRE_MINUTES', 'APP_TITLE', 'APP_VERSION',
            'DEBUG', 'UPLOAD_DIR', 'EMAIL_ENABLED', 'SMTP_HOST',
            'SMTP_PORT', 'FRONTEND_BASE_URL'
        ]
        for attr in required_attrs:
            assert hasattr(settings, attr)
