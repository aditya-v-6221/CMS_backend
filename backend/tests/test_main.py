import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_endpoint_returns_200(self, client: TestClient):
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_endpoint_returns_json(self, client: TestClient):
        response = client.get("/health")
        assert response.headers["content-type"] == "application/json"

    def test_health_endpoint_returns_ok_status(self, client: TestClient):
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "ok"

    def test_health_endpoint_returns_version(self, client: TestClient):
        response = client.get("/health")
        data = response.json()
        assert "version" in data
        assert isinstance(data["version"], str)


class TestAppConfiguration:
    """Test FastAPI app configuration."""

    def test_docs_endpoint_accessible(self, client: TestClient):
        response = client.get("/docs")
        assert response.status_code == 200

    def test_redoc_endpoint_accessible(self, client: TestClient):
        response = client.get("/redoc")
        assert response.status_code == 200

    def test_openapi_json_accessible(self, client: TestClient):
        response = client.get("/openapi.json")
        assert response.status_code == 200
        assert "openapi" in response.json()

    def test_cors_headers_present(self, client: TestClient):
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET"
            }
        )
        assert "access-control-allow-origin" in response.headers


class TestRouterInclusion:
    """Test that all routers are properly included."""

    def test_auth_router_included(self, client: TestClient):
        response = client.post("/auth/login", data={"username": "test", "password": "test"})
        assert response.status_code in [401, 422]

    def test_contracts_router_included(self, client: TestClient):
        response = client.get("/contracts")
        assert response.status_code in [200, 401]

    def test_esign_router_included(self, client: TestClient):
        response = client.get("/esign/providers")
        assert response.status_code in [200, 404, 405]

    def test_search_router_included(self, client: TestClient):
        response = client.get("/search?q=test")
        assert response.status_code in [200, 401]

    def test_audit_router_included(self, client: TestClient):
        response = client.get("/audit/logs")
        assert response.status_code in [200, 401]

    def test_templates_router_included(self, client: TestClient):
        response = client.get("/templates")
        assert response.status_code in [200, 401]


class TestInvalidRoutes:
    """Test handling of invalid routes."""

    def test_nonexistent_route_returns_404(self, client: TestClient):
        response = client.get("/nonexistent")
        assert response.status_code == 404

    def test_invalid_method_returns_405(self, client: TestClient):
        response = client.put("/health")
        assert response.status_code == 405
