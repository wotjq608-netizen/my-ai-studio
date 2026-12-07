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

from app.database import get_db, init_db
from app.llm.ollama_client import DEFAULT_MODEL, get_ollama_status, stream_ollama_chat
from app.mcp.lifecycle import mcp_manager

ROOT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="MY AI STUDIO v1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000", "http://127.0.0.1:8000"],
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

    messages = [{"role": m.role, "content": m.content} for m in req.history[-10:]]
    messages.append({"role": "user", "content": req.message})

    async def event_stream():
        full_reply: List[str] = []
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conv_id})}\n\n"
        try:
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
