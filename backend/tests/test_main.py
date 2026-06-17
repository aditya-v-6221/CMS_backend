"""
Unit tests for app.main module.
Tests FastAPI application setup, middleware, and health endpoint.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings


@pytest.fixture
def client():
    """Test client for FastAPI app."""
    return TestClient(app)


class TestAppConfiguration:
    """Test FastAPI app configuration."""

    def test_app_title(self):
        """App should have correct title."""
        assert app.title == settings.APP_TITLE

    def test_app_version(self):
        """App should have correct version."""
        assert app.version == settings.APP_VERSION

    def test_app_docs_url(self):
        """App should have docs endpoint."""
        assert app.docs_url == "/docs"

    def test_app_redoc_url(self):
        """App should have redoc endpoint."""
        assert app.redoc_url == "/redoc"


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_returns_200(self, client):
        """Health endpoint should return 200."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_status_ok(self, client):
        """Health endpoint should return status ok."""
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "ok"

    def test_health_returns_version(self, client):
        """Health endpoint should return app version."""
        response = client.get("/health")
        data = response.json()
        assert "version" in data
        assert data["version"] == settings.APP_VERSION

    def test_health_response_structure(self, client):
        """Health endpoint should have correct response structure."""
        response = client.get("/health")
        data = response.json()
        assert isinstance(data, dict)
        assert "status" in data
        assert "version" in data
        assert len(data) == 2


class TestRouterRegistration:
    """Test that all routers are registered."""

    def test_auth_router_registered(self, client):
        """Auth router should be registered at /auth."""
        # Try to access an auth endpoint (should get method not allowed or 401, not 404)
        response = client.get("/auth/me")
        assert response.status_code != 404

    def test_contracts_router_registered(self, client):
        """Contracts router should be registered at /contracts."""
        response = client.get("/contracts")
        # Should not be 404 (will be 401 without auth)
        assert response.status_code != 404

    def test_workflow_router_registered(self, client):
        """Workflow router should be registered at /contracts (workflow prefix)."""
        # Workflow routes are under /contracts prefix
        response = client.post("/contracts/1/submit-for-review")
        # Should not be 404 (will be 401/405 without auth)
        assert response.status_code != 404

    def test_esign_router_registered(self, client):
        """eSign router should be registered at /esign."""
        response = client.get("/esign/providers")
        assert response.status_code != 404

    def test_search_router_registered(self, client):
        """Search router should be registered at /search."""
        response = client.get("/search?q=test")
        assert response.status_code != 404

    def test_audit_router_registered(self, client):
        """Audit router should be registered at /audit."""
        response = client.get("/audit")
        assert response.status_code != 404

    def test_templates_router_registered(self, client):
        """Templates router should be registered at /templates."""
        response = client.get("/templates")
        assert response.status_code != 404


class TestCORSMiddleware:
    """Test CORS middleware configuration."""

    def test_cors_options_request(self, client):
        """CORS preflight OPTIONS request should be handled."""
        response = client.options(
            "/health",
            headers={"Origin": "http://localhost:5173"}
        )
        # Should not be 404 or 405
        assert response.status_code in [200, 204]

    def test_cors_headers_present(self, client):
        """CORS headers should be present in responses."""
        response = client.get(
            "/health",
            headers={"Origin": "http://localhost:5173"}
        )
        # Check for CORS headers
        assert "access-control-allow-origin" in response.headers or \
               "Access-Control-Allow-Origin" in response.headers


class TestDocumentation:
    """Test API documentation endpoints."""

    def test_openapi_json_available(self, client):
        """OpenAPI JSON should be available."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

    def test_swagger_ui_available(self, client):
        """Swagger UI should be available."""
        response = client.get("/docs")
        assert response.status_code == 200

    def test_redoc_available(self, client):
        """ReDoc should be available."""
        response = client.get("/redoc")
        assert response.status_code == 200


class TestRouteNotFound:
    """Test 404 handling."""

    def test_nonexistent_route_returns_404(self, client):
        """Non-existent routes should return 404."""
        response = client.get("/this-route-does-not-exist")
        assert response.status_code == 404

    def test_invalid_method_returns_405(self, client):
        """Invalid HTTP method should return 405."""
        # Health is GET only
        response = client.post("/health")
        assert response.status_code == 405


class TestAppMetadata:
    """Test app metadata in OpenAPI schema."""

    def test_openapi_title(self, client):
        """OpenAPI schema should have correct title."""
        response = client.get("/openapi.json")
        schema = response.json()
        assert schema["info"]["title"] == settings.APP_TITLE

    def test_openapi_version(self, client):
        """OpenAPI schema should have correct version."""
        response = client.get("/openapi.json")
        schema = response.json()
        assert schema["info"]["version"] == settings.APP_VERSION

    def test_openapi_paths_exist(self, client):
        """OpenAPI schema should have paths defined."""
        response = client.get("/openapi.json")
        schema = response.json()
        assert "paths" in schema
        assert len(schema["paths"]) > 0

    def test_openapi_health_endpoint_documented(self, client):
        """Health endpoint should be documented in OpenAPI."""
        response = client.get("/openapi.json")
        schema = response.json()
        assert "/health" in schema["paths"]
        assert "get" in schema["paths"]["/health"]


class TestRequestValidation:
    """Test request validation behavior."""

    def test_invalid_json_returns_422(self, client):
        """Invalid JSON in request body should return 422."""
        response = client.post(
            "/auth/register",
            content="invalid json{",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    def test_missing_required_field_returns_422(self, client):
        """Missing required field should return 422."""
        response = client.post(
            "/auth/register",
            json={"email": "test@example.com"}  # Missing password
        )
        assert response.status_code == 422


class TestContentNegotiation:
    """Test content type handling."""

    def test_json_content_type_accepted(self, client):
        """JSON content type should be accepted."""
        response = client.post(
            "/auth/register",
            json={"email": "test@example.com", "password": "password123"},
            headers={"Content-Type": "application/json"}
        )
        # Will fail validation or auth, but should accept JSON
        assert response.status_code != 415

    def test_health_returns_json(self, client):
        """Health endpoint should return JSON."""
        response = client.get("/health")
        assert "application/json" in response.headers["content-type"]
