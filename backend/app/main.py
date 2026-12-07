"""MY AI STUDIO v1.0 FastAPI backend."""
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.agents.registry import create_agent, init_agents_table, list_agents, toggle_agent
from app.api.photos import init_photos_table, router as photos_router
from app.api.weather import router as weather_router
from app.automation.scheduler import create_automation, delete_automation, init_automation_tables, list_automations, toggle_automation
from app.database import get_db, init_db
from app.llm.external_client import call_external_llm
from app.llm.ollama_client import DEFAULT_MODEL, get_ollama_status, stream_ollama_chat
from app.mcp.lifecycle import mcp_manager
from app.memory.store import add_memory, delete_memory, init_memory_tables, list_memories
from app.rag.knowledge import delete_document, ingest_text_document, init_knowledge_tables, list_documents, search_knowledge
from app.skills.router import discover_skills, load_skill_body

ROOT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    init_memory_tables()
    init_knowledge_tables()
    init_agents_table()
    init_automation_tables()
    init_photos_table()
    yield


app = FastAPI(title="MY AI STUDIO v1.0", lifespan=lifespan)
app.include_router(weather_router)
app.include_router(photos_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000", "http://127.0.0.1:8000", "http://myaistudio.com:8000", "http://umbiplace.com:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    model: str = Field(default=DEFAULT_MODEL)
    agent_id: str = Field(default="main-assistant")
    gemini_api_key: Optional[str] = None
    conversation_id: Optional[int] = None
    history: List[ChatMessage] = Field(default_factory=list)


@app.get("/api/health")
async def health():
    ollama = await get_ollama_status()
    return {
        "status": "ok",
        "service": "MY AI STUDIO v1.0",
        "ollama": ollama,
        "mcp_active_processes": mcp_manager.active_process_count(),
    }


@app.get("/api/models")
async def list_models():
    return await get_ollama_status()


@app.get("/api/mcp/status")
async def mcp_status():
    return {
        "policy": {"startup_enabled": False, "activation_mode": "on_demand"},
        "active_processes": mcp_manager.active_process_count(),
        "servers": mcp_manager.list_status(),
    }


@app.get("/api/conversations")
def list_conversations():
    with get_db() as db:
        rows = db.execute("SELECT id, title, model, created_at FROM conversations ORDER BY id DESC LIMIT 50").fetchall()
        return {"conversations": [dict(r) for r in rows]}


class MemoryCreate(BaseModel):
    memory_type: str = Field(pattern="^(short|long|project)$")
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=4000)


@app.get("/api/memories")
def api_list_memories(memory_type: Optional[str] = None):
    return {"memories": list_memories(memory_type)}


@app.post("/api/memories")
def api_add_memory(payload: MemoryCreate):
    return add_memory(payload.memory_type, payload.title, payload.content)


@app.delete("/api/memories/{memory_id}")
def api_delete_memory(memory_id: int):
    if not delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"deleted": True}


class KnowledgeIngest(BaseModel):
    filename: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=200000)


@app.get("/api/knowledge")
def api_list_knowledge():
    return {"documents": list_documents()}


@app.post("/api/knowledge")
def api_ingest_knowledge(payload: KnowledgeIngest):
    return ingest_text_document(payload.filename, payload.content)


@app.get("/api/knowledge/search")
def api_search_knowledge(q: str):
    return {"results": search_knowledge(q)}


@app.delete("/api/knowledge/{doc_id}")
def api_delete_knowledge(doc_id: int):
    if not delete_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"deleted": True}


@app.get("/api/skills")
def api_list_skills():
    return {"skills": discover_skills()}


@app.get("/api/skills/{skill_id}")
def api_get_skill(skill_id: str):
    body = load_skill_body(skill_id)
    if body is None:
        raise HTTPException(status_code=404, detail="Skill not found")
    return {"id": skill_id, "content": body}


class AgentCreate(BaseModel):
    id: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=1, max_length=80)
    role: str = Field(min_length=1, max_length=300)
    model: str = Field(default=DEFAULT_MODEL)


@app.get("/api/agents")
def api_list_agents():
    return {"agents": list_agents()}


@app.post("/api/agents")
def api_create_agent(payload: AgentCreate):
    return create_agent(payload.id, payload.name, payload.role, payload.model)


@app.patch("/api/agents/{agent_id}")
def api_toggle_agent(agent_id: str, enabled: bool):
    if not toggle_agent(agent_id, enabled):
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"id": agent_id, "enabled": enabled}


class AutomationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    schedule: str = Field(min_length=1, max_length=60)
    action_prompt: str = Field(min_length=1, max_length=1000)


@app.get("/api/automations")
def api_list_automations():
    return {"automations": list_automations()}


@app.post("/api/automations")
def api_create_automation(payload: AutomationCreate):
    return create_automation(payload.name, payload.schedule, payload.action_prompt)


@app.patch("/api/automations/{auto_id}")
def api_toggle_automation(auto_id: int, enabled: bool):
    if not toggle_automation(auto_id, enabled):
        raise HTTPException(status_code=404, detail="Automation not found")
    return {"id": auto_id, "enabled": enabled}


@app.delete("/api/automations/{auto_id}")
def api_delete_automation(auto_id: int):
    if not delete_automation(auto_id):
        raise HTTPException(status_code=404, detail="Automation not found")
    return {"deleted": True}


@app.post("/api/mcp/{mcp_id}/toggle")
def api_toggle_mcp(mcp_id: str, enabled: bool):
    if not mcp_manager.set_enabled(mcp_id, enabled):
        raise HTTPException(status_code=404, detail="MCP not found")
    return {"mcp_id": mcp_id, "enabled": enabled}


@app.post("/api/mcp/{mcp_id}/test")
def api_test_mcp(mcp_id: str):
    res = mcp_manager.test_on_demand_cycle(mcp_id)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "MCP test failed"))
    return res


@app.post("/api/chat")
async def chat(req: ChatRequest):
    with get_db() as db:
        conv_id = req.conversation_id
        if conv_id is None:
            cur = db.execute(
                "INSERT INTO conversations (title, model) VALUES (?, ?)",
                (req.message[:40], req.model),
            )
            conv_id = cur.lastrowid
        db.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
            (conv_id, "user", req.message),
        )

    # Build system context from selected agent, personal memories, and local RAG
    agents_map = {a["id"]: a for a in list_agents()}
    agent = agents_map.get(req.agent_id, {"name": "메인 AI 비서", "role": "사용자 요청을 돕는 개인 로컬 AI"})
    memories = list_memories()[:5]
    rag_hits = search_knowledge(req.message, limit=3)

    sys_parts = [
        f"당신은 MY AI STUDIO의 '{agent['name']}'입니다. 역할: {agent['role']}.",
        "한국어로 명확하고 간결하게 답변하세요.",
    ]
    if memories:
        mem_text = "\n".join(f"- [{m['title']}] {m['content']}" for m in memories)
        sys_parts.append(f"참고할 개인 기억:\n{mem_text}")
    if rag_hits:
        rag_text = "\n".join(f"- ({h['filename']}) {h['excerpt']}" for h in rag_hits)
        sys_parts.append(f"참고할 개인 지식 문서:\n{rag_text}")

    messages = [{"role": "system", "content": "\n\n".join(sys_parts)}]
    messages.extend({"role": m.role, "content": m.content} for m in req.history[-10:])
    messages.append({"role": "user", "content": req.message})

    async def event_stream():
        full_reply: List[str] = []
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conv_id})}\n\n"
        try:
            if req.model == "gemini-api":
                full_prompt = "\n\n".join(sys_parts) + f"\n\n사용자 질문: {req.message}"
                reply_text = await call_external_llm(full_prompt, api_key=req.gemini_api_key)
                if not reply_text:
                    raise RuntimeError("Gemini API 키가 설정되지 않았습니다.")
                yield f"data: {json.dumps({'type': 'token', 'content': reply_text})}\n\n"
            else:
                async for chunk in stream_ollama_chat(req.model, messages):
                    full_reply.append(chunk)
                    yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"
                reply_text = "".join(full_reply)
            with get_db() as db:
                db.execute(
                    "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
                    (conv_id, "assistant", reply_text),
                )
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'type': 'error', 'message': f'Ollama 연결 오류: {exc}'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        index_file = FRONTEND_DIST / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend not built")
