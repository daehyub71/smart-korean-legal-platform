# CLAUDE.md — Smart Korean Legal Platform (SKLP)

## 프로젝트 개요

한국 법령 MCP(korean-law-mcp, kordoc)를 활용한 통합 법률 AI 플랫폼.
5개 모듈: 법률상담(A), 판례분석(B), 문서작성(C), 법령추적(D), 개발체크(E)

## 모노레포 구조

```
backend/       → FastAPI (Python 3.11+)
frontend/      → Next.js 15 (TypeScript, Tailwind, shadcn/ui)
kordoc-service/ → kordoc Express.js 마이크로서비스 (TypeScript)
docs/          → SPEC.md, PLAN.md, TASK.md
```

## 개발 방법론

- **SDD**: SPEC → PLAN → TASK → 실행
- **TDD**: Red → Green → Refactor
- **하네스 엔지니어링**: Core Layer 먼저 → Module A~E 병렬 개발

## 실행 방법

```bash
# 로컬 전체 스택
docker-compose up

# 백엔드만
cd backend && source venv/bin/activate && uvicorn app.main:app --reload

# 프론트엔드만
cd frontend && npm run dev

# kordoc 서비스만
cd kordoc-service && npm run dev
```

## 검증

```bash
# 백엔드
cd backend
ruff check .
mypy app/
pytest tests/ -v

# 프론트엔드
cd frontend
npm run lint
npm run build

# E2E
cd frontend
npx playwright test
```

## 기술 스택

| 계층 | 기술 |
|------|------|
| 백엔드 | FastAPI, Python 3.11+ |
| 프론트엔드 | Next.js 15, React, TypeScript, Tailwind, shadcn/ui |
| LLM | Claude API |
| 임베딩 | Upstage Solar Embedding |
| 벡터DB | Qdrant |
| 문서 변환 | kordoc (Node.js 마이크로서비스) |
| 알림 | Gmail API + Slack Webhook |
| 로컬 DB | SQLite |
| 배포 | Vercel (프론트) + Google Cloud Run (백엔드) |

## 코드 스타일

- Python: PEP 8 (ruff), 타입 힌트 필수, Google style docstring (한국어)
- TypeScript: ESLint + Prettier
- 주석: 한국어
- 커밋: Conventional Commits (영어)

## 언어 규칙

| 대상 | 언어 |
|------|------|
| 대화 | 한국어 |
| 코드 변수명 | 영어 |
| 코드 주석 | 한국어 |
| 커밋 메시지 | 영어 |
| docs/ 문서 | 한국어 |
