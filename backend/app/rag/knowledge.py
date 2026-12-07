"""Local knowledge base and lightweight RAG search."""
import hashlib
from typing import List

from app.database import get_db


def init_knowledge_tables() -> None:
    with get_db() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                content_hash TEXT NOT NULL UNIQUE,
                char_count INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
            );
            """
        )


def ingest_text_document(filename: str, text: str, chunk_size: int = 500) -> dict:
    """Split text into chunks and store locally without duplicate ingestion."""
    content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    with get_db() as db:
        existing = db.execute("SELECT * FROM documents WHERE content_hash = ?", (content_hash,)).fetchone()
        if existing:
            return {**dict(existing), "duplicate": True}

        cur = db.execute(
            "INSERT INTO documents (filename, content_hash, char_count) VALUES (?, ?, ?)",
            (filename, content_hash, len(text)),
        )
        doc_id = cur.lastrowid
        chunks = [text[i : i + chunk_size] for i in range(0, len(text), chunk_size) if text[i : i + chunk_size].strip()]
        db.executemany(
            "INSERT INTO document_chunks (document_id, chunk_index, content) VALUES (?, ?, ?)",
            [(doc_id, idx, chunk) for idx, chunk in enumerate(chunks)],
        )
        row = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return {**dict(row), "duplicate": False, "chunks": len(chunks)}


def search_knowledge(query: str, limit: int = 5) -> List[dict]:
    """Search local document chunks by keyword match and return citations."""
    terms = [t.strip().lower() for t in query.split() if t.strip()]
    if not terms:
        return []
    with get_db() as db:
        rows = db.execute(
            """
            SELECT c.id, c.chunk_index, c.content, d.filename
            FROM document_chunks c
            JOIN documents d ON d.id = c.document_id
            """
        ).fetchall()
    scored = []
    for row in rows:
        lower = row["content"].lower()
        score = sum(lower.count(term) for term in terms)
        if score > 0:
            scored.append({
                "filename": row["filename"],
                "chunk_index": row["chunk_index"],
                "score": score,
                "excerpt": row["content"][:240],
            })
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:limit]


def list_documents() -> List[dict]:
    with get_db() as db:
        rows = db.execute("SELECT * FROM documents ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


def delete_document(doc_id: int) -> bool:
    with get_db() as db:
        cur = db.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        return cur.rowcount > 0
