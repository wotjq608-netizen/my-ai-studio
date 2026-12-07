# 개발 환경 분석 보고서 (ENVIRONMENT.md)

작성일: 2026-12-07

## 1. 실측 시스템 환경
- **OS**: Windows (WSL2 Ubuntu 설치됨, 기본 버전 2)
- **Python**: `3.11.18` (Windows PATH)
- **Node.js**: `v26.13.1`
- **npm**: `11.20.0`
- **Git**: `2.56.1.windows.1`
- **Ollama**: Windows PATH 미등록 및 `http://localhost:11434` 미응답 (WSL2 또는 별도 실행 필요, 미연결 시 graceful fallback 및 상태 표시 지원)
- **디스크 여유 공간 (C:)**: 약 299.9 GB (299,923,439,616 bytes)

## 2. 기술 스택 확정
- **백엔드**: Python 3.11+, FastAPI, Uvicorn, SQLite, httpx, Pydantic
- **프론트엔드**: React + TypeScript + Vite (라이트 블루 Apple 스타일 디자인 시스템)
- **로컬 AI**: Ollama (`http://localhost:11434`, 기본 모델 `qwen2.5:7b` 설정 가능)
- **테스트**: Pytest (백엔드 API 및 MCP 정책 검증)
