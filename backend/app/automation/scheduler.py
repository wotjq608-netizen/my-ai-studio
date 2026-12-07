"""Local automation task manager (Asia/Seoul)."""
from typing import List

from app.database import get_db


def init_automation_tables() -> None:
    with get_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS automations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                schedule TEXT NOT NULL,
                action_prompt TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 0,
                last_run_at TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def list_automations() -> List[dict]:
    with get_db() as db:
        rows = db.execute("SELECT * FROM automations ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


def create_automation(name: str, schedule: str, action_prompt: str) -> dict:
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO automations (name, schedule, action_prompt, enabled) VALUES (?, ?, ?, 0)",
            (name, schedule, action_prompt),
        )
        row = db.execute("SELECT * FROM automations WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


def toggle_automation(auto_id: int, enabled: bool) -> bool:
    with get_db() as db:
        cur = db.execute("UPDATE automations SET enabled = ? WHERE id = ?", (1 if enabled else 0, auto_id))
        return cur.rowcount > 0


def delete_automation(auto_id: int) -> bool:
    with get_db() as db:
        cur = db.execute("DELETE FROM automations WHERE id = ?", (auto_id,))
        return cur.rowcount > 0
