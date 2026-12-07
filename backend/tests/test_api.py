"""Core API, Memory, Knowledge(RAG), Skills, Agents, and MCP default-OFF tests."""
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


def test_memory_crud():
    with TestClient(app) as client:
        res = client.post("/api/memories", json={"memory_type": "long", "title": "선호 언어", "content": "Python 3.12"})
        assert res.status_code == 200
        mem_id = res.json()["id"]
        listed = client.get("/api/memories?memory_type=long").json()["memories"]
        assert any(m["id"] == mem_id for m in listed)
        assert client.delete(f"/api/memories/{mem_id}").status_code == 200


def test_knowledge_ingest_and_search():
    with TestClient(app) as client:
        res = client.post("/api/knowledge", json={"filename": "guide.md", "content": "MY AI STUDIO uses Ollama and FastAPI."})
        assert res.status_code == 200
        doc_id = res.json()["id"]
        search = client.get("/api/knowledge/search?q=Ollama").json()["results"]
        assert len(search) >= 1
        assert search[0]["filename"] == "guide.md"
        assert client.delete(f"/api/knowledge/{doc_id}").status_code == 200


def test_skills_and_agents():
    with TestClient(app) as client:
        skills = client.get("/api/skills").json()["skills"]
        assert any(s["id"] == "mcp-lifecycle-management" for s in skills)
        agents = client.get("/api/agents").json()["agents"]
        assert len(agents) >= 6


def test_automations_and_mcp_toggle():
    with TestClient(app) as client:
        created = client.post("/api/automations", json={"name": "아침 요약", "schedule": "0 8 * * *", "action_prompt": "오늘 일정 요약"}).json()
        assert created["enabled"] == 0
        assert client.patch(f"/api/automations/{created['id']}?enabled=true").status_code == 200
        assert client.delete(f"/api/automations/{created['id']}").status_code == 200

        assert client.post("/api/mcp/filesystem/toggle?enabled=true").status_code == 200
        test_res = client.post("/api/mcp/filesystem/test")
        assert test_res.status_code == 200
        assert test_res.json()["final_status"] == "OFF"
        assert client.post("/api/mcp/filesystem/toggle?enabled=false").status_code == 200
