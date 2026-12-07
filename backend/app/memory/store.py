"""Personal memory store (short-term, long-term, project memory)."""
from typing import List, Optional

from app.database import get_db


def init_memory_tables() -> None:
    with get_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                memory_type TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def add_memory(memory_type: str, title: str, content: str) -> dict:
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO memories (memory_type, title, content) VALUES (?, ?, ?)",
            (memory_type, title, content),
        )
        row = db.execute("SELECT * FROM memories WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


def list_memories(memory_type: Optional[str] = None) -> List[dict]:
    with get_db() as db:
        if memory_type:
            rows = db.execute(
                "SELECT * FROM memories WHERE memory_type = ? ORDER BY id DESC",
                (memory_type,),
            ).fetchall()
        else:
            rows = db.execute("SELECT * FROM memories ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


def delete_memory(memory_id: int) -> bool:
    with get_db() as db:
        cur = db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return cur.rowcount > 0
