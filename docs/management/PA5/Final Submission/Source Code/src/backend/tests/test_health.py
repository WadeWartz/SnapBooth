import pytest
import httpx
from app.main import app


@pytest.mark.asyncio
async def test_database_health_endpoint():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver"
    ) as client:
        response = await client.get("/api/v1/health/db")
        if response.status_code == 503:
            pytest.skip("PostgreSQL container is offline. Run 'docker compose up -d postgres' to test database connectivity.")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "Database connection is healthy"
        assert "database_version" in data["data"]
        assert "latency_ms" in data["data"]
        assert data["data"]["pool_size"] == 10
        assert "PostgreSQL" in data["data"]["database_version"]


@pytest.mark.asyncio
async def test_root_endpoint():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver"
    ) as client:
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "SnapBooth" in data["message"]
