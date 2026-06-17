"""
Tests for app.core.config.Settings — verify default values.
"""

from app.core.config import Settings, settings


class TestSettingsDefaults:
    """Instantiate a fresh Settings() to check defaults (no .env override)."""

    def setup_method(self):
        # We test on a clean Settings instance rather than the module-level
        # singleton so that env-file values don't interfere.
        self.s = Settings()

    def test_database_url_default(self):
        assert self.s.DATABASE_URL == "sqlite:///./cms.db"

    def test_algorithm_default(self):
        assert self.s.ALGORITHM == "HS256"

    def test_access_token_expire_minutes_default(self):
        assert self.s.ACCESS_TOKEN_EXPIRE_MINUTES == 60

    def test_secret_key_default_present(self):
        """SECRET_KEY must be a non-empty string."""
        assert isinstance(self.s.SECRET_KEY, str)
        assert len(self.s.SECRET_KEY) > 0

    def test_app_title_default(self):
        assert self.s.APP_TITLE == "Simple CMS"

    def test_app_version_default(self):
        assert self.s.APP_VERSION == "0.1.0"

    def test_debug_default_false(self):
        assert self.s.DEBUG is False

    def test_upload_dir_default(self):
        assert self.s.UPLOAD_DIR == "./uploads"

    def test_email_enabled_default_false(self):
        assert self.s.EMAIL_ENABLED is False

    def test_smtp_host_default(self):
        assert self.s.SMTP_HOST == "smtp.gmail.com"

    def test_smtp_port_default(self):
        assert self.s.SMTP_PORT == 587

    def test_smtp_user_default_empty(self):
        assert self.s.SMTP_USER == ""

    def test_smtp_password_default_empty(self):
        assert self.s.SMTP_PASSWORD == ""

    def test_email_from_default(self):
        assert self.s.EMAIL_FROM == "noreply@cms.local"

    def test_leegality_api_key_default_empty(self):
        assert self.s.LEEGALITY_API_KEY == ""

    def test_leegality_base_url_default(self):
        assert self.s.LEEGALITY_BASE_URL == "https://api.leegality.com"

    def test_docusign_integration_key_default_empty(self):
        assert self.s.DOCUSIGN_INTEGRATION_KEY == ""

    def test_docusign_account_id_default_empty(self):
        assert self.s.DOCUSIGN_ACCOUNT_ID == ""

    def test_docusign_private_key_default_empty(self):
        assert self.s.DOCUSIGN_PRIVATE_KEY == ""

    def test_frontend_base_url_default(self):
        assert self.s.FRONTEND_BASE_URL == "http://localhost:3000"


class TestSettingsSingleton:
    """The module-level singleton must also be a Settings instance."""

    def test_singleton_is_settings_instance(self):
        assert isinstance(settings, Settings)

    def test_singleton_has_algorithm(self):
        assert settings.ALGORITHM in ("HS256", "RS256", "HS512")
