# 스마트 한국 법률 플랫폼 (SKLP)

[English](README.md)

> [korean-law-mcp](https://github.com/chrisryugj/korean-law-mcp)와 [kordoc](https://github.com/chrisryugj/kordoc)를 활용한 AI 기반 한국 법률 정보 플랫폼

## 개요

SKLP는 한국의 방대한 법령 체계 — 1,600개 이상의 법률, 10,000개 이상의 행정규칙, 판례 — 를 AI로 접근 가능하게 만드는 통합 법률 플랫폼입니다. 64개 구조화된 도구를 제공하는 한국 법령 MCP 서버에 연결하여 5개 모듈을 제공합니다.

## 기능

### Module A — 법률 상담
RAG 기반 법률 상담 챗봇. 자연어로 질문하면 관련 법령 조문과 판례를 인용한 AI 답변을 생성합니다.
- 벡터 검색 (Qdrant, 13,677건 법령 조문 벡터)
- 실시간 MCP 법령/판례 검색
- Claude API 스트리밍 답변 + 출처 표시

### Module B — 판례 분석
판례 검색, 요약, 유사 판례 추천, 트렌드 분석.
- 대법원, 헌법재판소, 조세심판원 통합 검색
- AI 판례 요약 및 키워드 추출
- 벡터 임베딩 기반 유사도 검색

### Module C — 법률 문서 작성
상황 설명을 입력하면 법률 문서 초안을 자동 생성합니다.
- 6종 문서: 내용증명, 고소장, 이의신청서, 진정서, 탄원서, 계약서 검토 의견서
- 관련 법령 조회 후 Claude AI가 초안 작성
- kordoc 마이크로서비스를 통한 HWP/PDF 변환

### Module D — 법령 추적
관심 법령을 등록하면 개정 시 알림을 받습니다.
- 법령명 자동완성 + 감시 리스트 관리
- 신구대비표 자동 생성
- 이메일 (Gmail API) 및 Slack 웹훅 알림

### Module E — 개발자 법률 체크
서비스 설명을 입력하면 관련 법률 체크리스트를 생성합니다.
- 8개 법률 매핑: 개인정보보호법, 정보통신망법, 전자상거래법, 저작권법, 위치정보법, 전자금융거래법, 통신비밀보호법, 청소년보호법
- 법률별 관련 조문, 적용 여부, 위반 시 제재 정보 분석
- SSE 스트리밍으로 실시간 법률 발견 표시

## 기술 스택

| 계층 | 기술 |
|------|------|
| **백엔드** | Python 3.11+, FastAPI (15개 API 엔드포인트) |
| **프론트엔드** | Next.js 15, React, TypeScript, Tailwind CSS, shadcn/ui |
| **LLM** | Claude API (claude-sonnet-4-20250514) |
| **임베딩** | Upstage Solar Embedding (4096차원, query/passage 분리) |
| **벡터DB** | Qdrant (법령 13,677건 + 판례 27건) |
| **MCP** | korean-law-mcp (64개 도구, 세션 기반 Streamable HTTP) |
| **문서 변환** | kordoc (Node.js 마이크로서비스, HWP/PDF 변환) |
| **알림** | Gmail API (OAuth2) + Slack Webhook |
| **CI/CD** | GitHub Actions (4개 job: backend, frontend, e2e, kordoc) |
| **테스트** | pytest (152개), Playwright (10개 E2E), ruff, mypy |

## 아키텍처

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
  │mcp (원격)  │  │  (Docker) │  │ (Node.js)  │
  └────────────┘  └───────────┘  └────────────┘
```

## 빠른 시작

### 사전 준비
- Python 3.11+
- Node.js 20+
- Docker Desktop

### 1. 클론 & 설정

```bash
git clone https://github.com/daehyub71/smart-korean-legal-platform.git
cd smart-korean-legal-platform
cp .env.example .env
# .env 파일에 API 키 입력 (아래 표 참조)
```

### 2. 필요한 API 키

| 키 | 발급처 | 필수 여부 |
|----|--------|:---------:|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com) | 필수 |
| `UPSTAGE_API_KEY` | [console.upstage.ai](https://console.upstage.ai) | 필수 |
| `LAW_API_KEY` | [open.law.go.kr](https://open.law.go.kr) | 필수 |
| `GMAIL_CLIENT_ID/SECRET/TOKEN` | [Google Cloud Console](https://console.cloud.google.com) | Module D만 |

### 3. 서비스 실행

```bash
# Qdrant 시작
docker run -d --name qdrant -p 6333:6333 -v qdrant_storage:/qdrant/storage qdrant/qdrant

# 백엔드
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --reload

# 프론트엔드 (새 터미널)
cd frontend
npm install && npm run dev

# 벡터DB 데이터 적재 (최초 1회)
cd backend
python -m scripts.seed_real
```

### 4. 접속

- 프론트엔드: http://localhost:3000
- 백엔드 API: http://localhost:8000/docs (Swagger)

## 프로젝트 구조

```
smart-korean-legal-platform/
├── backend/                    # FastAPI 백엔드 (Python)
│   ├── app/
│   │   ├── core/               # 공통 서비스 (MCP, LLM, Qdrant, Embedding)
│   │   └── modules/            # 5개 기능 모듈
│   │       ├── counsel/        # Module A: 법률 상담
│   │       ├── case_analyzer/  # Module B: 판례 분석
│   │       ├── doc_generator/  # Module C: 문서 작성
│   │       ├── reg_tracker/    # Module D: 법령 추적
│   │       └── dev_checker/    # Module E: 개발자 법률 체크
│   ├── scripts/                # 데이터 적재 스크립트
│   └── tests/                  # 152개 테스트
├── frontend/                   # Next.js 프론트엔드 (TypeScript)
│   ├── src/app/                # 7개 라우트 (/, /counsel, /cases, /docs, /tracker, /dev-check)
│   ├── src/components/         # 공통 UI 컴포넌트
│   └── e2e/                    # 10개 Playwright E2E 테스트
├── kordoc-service/             # HWP/PDF 변환 마이크로서비스 (Node.js)
├── docs/                       # SPEC.md, PLAN.md, TASK.md
├── .github/workflows/          # CI/CD
└── docker-compose.yml          # 로컬 개발 환경
```

## 개발 방법론

- **SDD (명세주도개발)**: SPEC → PLAN → TASK → 실행
- **TDD (테스트주도개발)**: Red → Green → Refactor
- **하네스 엔지니어링**: 5개 AI Agent가 모듈을 병렬 개발

## 검증

```bash
# 백엔드
cd backend && source venv/bin/activate
ruff check .          # 린트
mypy app/             # 타입 체크
pytest tests/ -v      # 152개 테스트

# 프론트엔드
cd frontend
npm run lint          # ESLint
npm run build         # TypeScript + 빌드
npx playwright test   # 10개 E2E 테스트
```

## 배포

| 서비스 | 플랫폼 |
|--------|--------|
| 프론트엔드 | Vercel |
| 백엔드 | Google Cloud Run |
| 벡터DB | Qdrant Cloud |
| kordoc | Google Cloud Run |
| 스케줄러 | Google Cloud Scheduler |

## 라이선스

MIT

## 감사의 글

- [korean-law-mcp](https://github.com/chrisryugj/korean-law-mcp) — 한국 법령 MCP 서버 (64개 도구)
- [kordoc](https://github.com/chrisryugj/kordoc) — 한국 문서 파서 (HWP/HWPX/PDF)
- [국가법령정보 공동활용](https://open.law.go.kr) — Open API
- [Claude Code](https://claude.ai/code)로 하네스 엔지니어링 방식으로 개발
