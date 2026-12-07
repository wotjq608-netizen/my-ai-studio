"""Core API and MCP default-OFF policy tests for MY AI STUDIO."""
from fastapi.testclient import TestClient

from app.main import app

def test_health_and_mcp_default_off():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert data["mcp_active_processes"] == 0


def test_mcp_status_policy():
    with TestClient(app) as client:
        res = client.get("/api/mcp/status")
        assert res.status_code == 200
        data = res.json()
        assert data["policy"]["startup_enabled"] is False
        assert data["policy"]["activation_mode"] == "on_demand"
        assert data["active_processes"] == 0
        assert all(s["status"] == "OFF" for s in data["servers"])


def test_conversations_list():
    with TestClient(app) as client:
        res = client.get("/api/conversations")
        assert res.status_code == 200
        assert "conversations" in res.json()
