# Smart Korean Legal Platform (SKLP)

[한국어](README_KO.md)

> AI-powered Korean legal information platform built on [korean-law-mcp](https://github.com/chrisryugj/korean-law-mcp) and [kordoc](https://github.com/chrisryugj/kordoc)

## Overview

SKLP is a comprehensive legal AI platform that transforms Korea's vast legal system — 1,600+ statutes, 10,000+ regulations, and court precedents — into an accessible, AI-powered service. It connects to the Korean law MCP (Model Context Protocol) server with 64 structured tools and provides 5 integrated modules.

## Features

### Module A — Legal Counsel (법률 상담)
RAG-based legal consultation chatbot. Ask questions in natural language, get AI-generated answers with cited law articles and precedents.
- Vector search (Qdrant, 13,677 law article vectors)
- Real-time MCP law/precedent search
- Claude API streaming responses with source citations

### Module B — Case Analyzer (판례 분석)
Search, summarize, and analyze court precedents. Find similar cases and track trends.
- Unified search across Supreme Court, Constitutional Court, Tax Tribunal
- AI-powered case summarization and keyword extraction
- Similarity search via vector embeddings

### Module C — Document Generator (문서 작성)
Auto-generate legal documents from situation descriptions.
- 6 document types: 내용증명, 고소장, 이의신청서, 진정서, 탄원서, 계약서 검토
- Claude AI drafting with relevant law context
- HWP/PDF export via kordoc microservice

### Module D — Regulation Tracker (법령 추적)
Monitor laws for amendments and get notified of changes.
- Watch list with auto-complete law name search
- Old/new comparison (신구대비) on amendments
- Email (Gmail API) and Slack webhook notifications

### Module E — Dev Law Checker (개발자 법률 체크)
Input your service description, get a legal compliance checklist.
- 8 mapped laws: 개인정보보호법, 정보통신망법, 전자상거래법, 저작권법, 위치정보법, 전자금융거래법, 통신비밀보호법, 청소년보호법
- AI analysis of applicable articles and penalties
- SSE streaming with real-time law discovery

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.11+, FastAPI (15 API endpoints) |
| **Frontend** | Next.js 15, React, TypeScript, Tailwind CSS, shadcn/ui |
| **LLM** | Claude API (claude-sonnet-4-20250514) |
| **Embedding** | Upstage Solar Embedding (4096-dim, query/passage split) |
| **Vector DB** | Qdrant (13,677 law vectors + 27 precedent vectors) |
| **MCP** | korean-law-mcp (64 tools, session-based Streamable HTTP) |
| **Document** | kordoc (Node.js microservice for HWP/PDF conversion) |
| **Notifications** | Gmail API (OAuth2) + Slack Webhook |
| **CI/CD** | GitHub Actions (4 jobs: backend, frontend, e2e, kordoc) |
| **Testing** | pytest (152 tests), Playwright (10 E2E tests), ruff, mypy |

## Architecture

```
┌──────────────────────────────────────────────────┐
│           Next.js Frontend (Vercel)               │
│  /counsel  /cases  /docs  /tracker  /dev-check   │
└──────────────────┬───────────────────────────────┘
                   │ REST / SSE
┌──────────────────▼───────────────────────────────┐
│           FastAPI Backend (Cloud Run)              │
│  ┌─────────────────────────────────────────────┐  │
│  │ Core: MCP Client │ Claude API │ Qdrant      │  │
│  └─────────────────────────────────────────────┘  │
└───────┬──────────────┬───────────────┬───────────┘
        │              │               │
  ┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼──────┐
  │korean-law- │  │  Qdrant   │  │  kordoc    │
  │mcp (remote)│  │  (Docker) │  │ (Node.js)  │
  └────────────┘  └───────────┘  └────────────┘
```

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- Docker Desktop

### 1. Clone & Setup

```bash
git clone https://github.com/daehyub71/smart-korean-legal-platform.git
cd smart-korean-legal-platform
cp .env.example .env
# Edit .env with your API keys (see below)
```

### 2. Required API Keys

| Key | Source | Required |
|-----|--------|:--------:|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com) | Yes |
| `UPSTAGE_API_KEY` | [console.upstage.ai](https://console.upstage.ai) | Yes |
| `LAW_API_KEY` | [open.law.go.kr](https://open.law.go.kr) | Yes |
| `GMAIL_CLIENT_ID/SECRET/TOKEN` | [Google Cloud Console](https://console.cloud.google.com) | Module D only |

### 3. Start Services

```bash
# Start Qdrant
docker run -d --name qdrant -p 6333:6333 -v qdrant_storage:/qdrant/storage qdrant/qdrant

# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --reload

# Frontend (new terminal)
cd frontend
npm install && npm run dev

# Seed vector DB (first time only)
cd backend
python -m scripts.seed_real
```

### 4. Open

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/docs (Swagger)

## Project Structure

```
smart-korean-legal-platform/
├── backend/                    # FastAPI backend (Python)
│   ├── app/
│   │   ├── core/               # Shared services (MCP, LLM, Qdrant, Embedding)
│   │   └── modules/            # 5 feature modules
│   │       ├── counsel/        # Module A: Legal counsel
│   │       ├── case_analyzer/  # Module B: Case analysis
│   │       ├── doc_generator/  # Module C: Document generation
│   │       ├── reg_tracker/    # Module D: Regulation tracking
│   │       └── dev_checker/    # Module E: Dev law checker
│   ├── scripts/                # Data seeding scripts
│   └── tests/                  # 152 tests
├── frontend/                   # Next.js frontend (TypeScript)
│   ├── src/app/                # 7 routes (/, /counsel, /cases, /docs, /tracker, /dev-check)
│   ├── src/components/         # Shared UI components
│   └── e2e/                    # 10 Playwright E2E tests
├── kordoc-service/             # HWP/PDF conversion microservice (Node.js)
├── docs/                       # SPEC.md, PLAN.md, TASK.md
├── .github/workflows/          # CI/CD
└── docker-compose.yml          # Local dev environment
```

## Development Methodology

- **SDD (Spec-Driven Development)**: SPEC → PLAN → TASK → Implementation
- **TDD (Test-Driven Development)**: Red → Green → Refactor
- **Harness Engineering**: 5 AI agents developing modules in parallel

## Testing

```bash
# Backend
cd backend && source venv/bin/activate
ruff check .          # Lint
mypy app/             # Type check
pytest tests/ -v      # 152 tests

# Frontend
cd frontend
npm run lint          # ESLint
npm run build         # TypeScript + build
npx playwright test   # 10 E2E tests
```

## Deployment

| Service | Platform |
|---------|----------|
| Frontend | Vercel |
| Backend | Google Cloud Run |
| Vector DB | Qdrant Cloud |
| kordoc | Google Cloud Run |
| Scheduler | Google Cloud Scheduler |

## License

MIT

## Acknowledgements

- [korean-law-mcp](https://github.com/chrisryugj/korean-law-mcp) — Korean law MCP server (64 tools)
- [kordoc](https://github.com/chrisryugj/kordoc) — Korean document parser (HWP/HWPX/PDF)
- [Korean National Law Information Center](https://open.law.go.kr) — Open API
- Built with [Claude Code](https://claude.ai/code) using Harness Engineering
