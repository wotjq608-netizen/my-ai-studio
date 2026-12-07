# MY AI STUDIO v1.0 아키텍처 (ARCHITECTURE.md)

## 계층 구조
1. **사용자 인터페이스 계층 (`frontend/`)**: React + TypeScript + Vite, 라이트 블루(`#5277E8`, `#F3F6FC`) Apple 스타일 대시보드, SSE 스트리밍 채팅, 에이전트/Skills/MCP 관리 화면
2. **API 및 서비스 계층 (`backend/app/api/`)**: FastAPI, 상태 확인(`/api/health`), 채팅(`/api/chat`), Ollama 모델 조회(`/api/models`), MCP 관리(`/api/mcp`)
3. **AI 제어 계층 (`backend/app/orchestrator/`)**: 의도 분석, Skill Router, Tool Router, 권한 확인
4. **실행 계층 (`backend/app/llm/`, `backend/app/mcp/`)**: Ollama 클라이언트, MCP Lifecycle Manager (기본 OFF, On-Demand 실행)
5. **데이터 계층 (`data/`)**: SQLite 데이터베이스, 대화 기록, 개인 기억, 감사 로그
