# 재사용 매트릭스 (REUSE_MATRIX.md)

| 기능 / 모듈 | 출처 | 분류 | 활용 사유 및 변경 내용 |
| :--- | :--- | :--- | :--- |
| FastAPI 라우팅 및 라이프사이클 패턴 | `정리에이전트/main.py` | REFERENCE | FastAPI 앱 구조 및 비동기 HTTP 클라이언트(`httpx`) 사용 패턴만 참고하여 신규 구축 |
| Open-Meteo 날씨 연동 로직 | `정리에이전트/main.py` | REFACTOR | 필요 시 대시보드 위젯용으로 깔끔하게 분리하여 재구현 |
| SQLite 연결 컨텍스트 | `정리에이전트/main.py` | REBUILD | 신규 플랫폼 스키마(대화, 기억, 에이전트, MCP 감사 로그)에 맞춰 SQLAlchemy/SQLite로 재구축 |
| Kakao OAuth 로그인 | `정리에이전트/kakao_login.py` | EXCLUDE | 초기 로컬 단독 운영 환경에서는 제외 (추후 필요 시 선택적 인증 모듈로 도입) |
| 기존 DB 및 `.env` | `정리에이전트/agent_server.db` | EXCLUDE | 보안 및 독립성 원칙에 따라 복사 및 참조 금지 |
