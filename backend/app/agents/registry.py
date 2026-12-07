"""Specialized AI Agents registry (main, study, work, dev, datacenter, automation)."""
from typing import List

from app.database import get_db

DEFAULT_AGENTS = [
    ("main-assistant", "메인 AI 비서", "사용자 요청 분석, 작업 계획, 에이전트 및 Skill 선택", "qwen2.5:7b"),
    ("study-assistant", "학습 에이전트", "강의 자료 분석, 시험 문제 생성, 오답노트 및 반복 암기", "qwen2.5:7b"),
    ("work-assistant", "업무 에이전트", "문서 작성, 제품 사양 비교, 견적 및 보고서 지원", "qwen2.5:7b"),
    ("dev-assistant", "개발 에이전트", "코드 분석, 신규 개발, 오류 진단, 테스트 및 Git 관리", "qwen2.5:7b"),
    ("datacenter-assistant", "데이터센터 에이전트", "Linux/네트워크 분석, 서버 상태 확인, 장애 대응", "qwen2.5:7b"),
    ("automation-assistant", "자동화 에이전트", "반복 작업, 예약 작업, 주기적 보고서 및 알림", "qwen2.5:7b"),
]


def init_agents_table() -> None:
    with get_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS agents (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT NOT NULL,
                model TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        count = db.execute("SELECT COUNT(*) FROM agents").fetchone()[0]
        if count == 0:
            db.executemany(
                "INSERT INTO agents (id, name, role, model, enabled) VALUES (?, ?, ?, ?, 1)",
                DEFAULT_AGENTS,
            )


def list_agents() -> List[dict]:
    with get_db() as db:
        rows = db.execute("SELECT * FROM agents ORDER BY rowid").fetchall()
        return [dict(r) for r in rows]


def create_agent(agent_id: str, name: str, role: str, model: str = "qwen2.5:7b") -> dict:
    with get_db() as db:
        db.execute(
            "INSERT INTO agents (id, name, role, model, enabled) VALUES (?, ?, ?, ?, 1)",
            (agent_id, name, role, model),
        )
        row = db.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
        return dict(row)


def toggle_agent(agent_id: str, enabled: bool) -> bool:
    with get_db() as db:
        cur = db.execute("UPDATE agents SET enabled = ? WHERE id = ?", (1 if enabled else 0, agent_id))
        return cur.rowcount > 0
