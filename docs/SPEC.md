# SPEC.md — Smart Korean Legal Platform

> 최종 수정: 2026-04-05
> 상태: **확정 (v1.0)**

---

## 1. 프로젝트 개요

### 1.1 목표
한국 법령 MCP(korean-law-mcp, kordoc)를 활용하여, 일반 시민부터 기업·개발자까지 사용할 수 있는 **통합 법률 AI 플랫폼**을 구축한다.

### 1.2 핵심 가치
- **접근성**: 법률 전문 지식 없이도 자연어로 법률 정보에 접근
- **정확성**: MCP를 통한 실시간 법령 데이터 기반 (환각 최소화)
- **실용성**: 단순 조회를 넘어 문서 작성, 분석, 알림까지 제공

### 1.3 프로젝트명
`smart-korean-legal-platform` (약칭: SKLP)

### 1.4 개발 방식: 하네스 엔지니어링 (Harness Engineering)

본 프로젝트는 **하네스 엔지니어링** 방식으로 구현한다.

**하네스 엔지니어링이란:**
AI 에이전트(Claude Code)를 활용하여 여러 모듈을 **병렬로 동시 개발**하는 방식이다.
각 모듈(A~E)은 공통 코어(Core Layer)에 대한 인터페이스만 합의하면,
독립적으로 병렬 구현이 가능하다.

**적용 원칙:**
1. **공통 코어 먼저**: MCP Client, Claude API Wrapper, Qdrant Service 등 공통 레이어를 먼저 구축
2. **인터페이스 합의**: 각 모듈이 사용할 Core Layer API 인터페이스를 사전 정의
3. **병렬 구현**: 인터페이스 확정 후 Module A~E를 동시에 개발 (각 모듈은 Agent 단위로 병렬 실행)
4. **통합 테스트**: 개별 모듈 완료 후 통합 테스트로 전체 시스템 검증

```
Phase 0: Core Layer (공통 인프라)
   ↓ 인터페이스 확정
Phase 1: ┌── Module A (법률상담) ──┐
          ├── Module B (판례분석) ──┤
          ├── Module C (문서작성) ──┤  ← 병렬 개발
          ├── Module D (법령추적) ──┤
          └── Module E (개발체크) ──┘
   ↓ 개별 테스트 완료
Phase 2: 통합 테스트 + UI 통합
   ↓ 로컬 테스트 완료
Phase 3: 클라우드 배포
```

---

## 2. 기능 요구사항

### 2.1 Module A — RAG 기반 법률 상담 (Legal Counsel)

| 항목 | 내용 |
|------|------|
| **설명** | 자연어 질문 → 관련 법령/판례 검색 → AI 답변 생성 |
| **핵심 흐름** | 사용자 질문 → 일상어→법률용어 변환(`get_daily_to_legal`) → 법령 검색(`search_ai_law`) → 판례 검색(`search_precedents`) → 벡터DB 유사도 검색 → Claude API로 답변 생성 (출처 포함) |
| **MCP 도구** | `search_ai_law`, `get_daily_to_legal`, `get_legal_to_daily`, `search_precedents`, `get_law_text`, `get_precedent_text`, `summarize_precedent` |
| **입력** | 자연어 질문 (한국어) |
| **출력** | AI 답변 + 관련 법령 조문 + 판례 요약 + 출처 링크 |
| **벡터DB** | Qdrant — 법령 조문/판례 임베딩 저장 |

### 2.2 Module B — 판례 분석 플랫폼 (Case Analyzer)

| 항목 | 내용 |
|------|------|
| **설명** | 판례 검색, 요약, 유사 판례 추천, 판례 트렌드 분석 |
| **핵심 흐름** | 키워드/사건번호 검색 → 판례 전문 조회 → AI 요약 → 유사 판례 추천 → 통계/트렌드 시각화 |
| **MCP 도구** | `search_precedents`, `get_precedent_text`, `summarize_precedent`, `extract_precedent_keywords`, `find_similar_precedents` |
| **특수 기능** | 조세심판원(`search_tax_tribunal_decisions`), 헌재(`search_constitutional_decisions`), 행정심판(`search_admin_appeals`) 통합 검색 |
| **출력** | 판례 요약 카드, 유사 판례 리스트, 키워드 클라우드, 연도별 트렌드 차트 |

### 2.3 Module C — 법률 문서 자동 작성기 (Doc Generator)

| 항목 | 내용 |
|------|------|
| **설명** | 사용자 상황 입력 → 관련 법령 조회 → 문서 초안 자동 생성 → HWP/PDF 출력 |
| **문서 유형** | 내용증명, 고소장, 이의신청서, 진정서, 탄원서, 계약서 검토 의견서 |
| **핵심 흐름** | 문서 유형 선택 → 상황 입력(폼) → 관련 법령 조회(`chain_action_basis`) → Claude API로 초안 생성 → kordoc(`markdownToHwpx`)으로 HWP 변환 |
| **MCP 도구** | `chain_action_basis`, `get_law_text`, `get_annexes`(별표/서식), kordoc의 `markdownToHwpx` |
| **입력** | 문서 유형 + 상황 설명(자연어/폼) |
| **출력** | Markdown 미리보기 + HWP/PDF 다운로드 |

### 2.4 Module D — 법령 변경 영향 분석기 (Regulation Tracker)

| 항목 | 내용 |
|------|------|
| **설명** | 관심 법령 등록 → 개정 모니터링 → 영향 분석 → 알림 |
| **핵심 흐름** | 관심 법령 등록 → 주기적 `get_law_history` 호출 → 변경 감지 시 `compare_old_new` → `chain_amendment_track` → AI 영향 분석 → 이메일/웹 알림 |
| **MCP 도구** | `get_law_history`, `compare_old_new`, `chain_amendment_track`, `get_three_tier`, `get_law_tree` |
| **특수 기능** | 위임구조 트리 시각화, 신구대비표 자동 생성, 관련 하위법령 연쇄 변경 추적 |
| **출력** | 변경 알림 + 신구대비표 + AI 영향 분석 리포트 |

### 2.5 Module E — 개발자용 법률 체크 도구 (Dev Law Checker)

| 항목 | 내용 |
|------|------|
| **설명** | 서비스/기능 설명 입력 → 관련 법률 자동 매핑 → 체크리스트 생성 |
| **대상 법률** | 개인정보보호법, 정보통신망법, 전자상거래법, 저작권법, 위치정보법 등 |
| **핵심 흐름** | 서비스 설명 입력 → 키워드 추출 → 관련 법령 검색(`search_ai_law`) → 조문별 적용 여부 분석 → 체크리스트 생성 |
| **MCP 도구** | `search_ai_law`, `get_law_text`, `get_article_with_precedents`, `get_three_tier` |
| **출력** | 법률별 적용 여부 + 핵심 조문 요약 + 위반 시 제재 정보 + 체크리스트(Markdown/PDF) |

---

## 3. 비기능 요구사항

### 3.1 성능
| 항목 | 목표 |
|------|------|
| 법률 상담 응답 시간 | < 10초 (스트리밍) |
| 판례 검색 결과 | < 3초 |
| 문서 생성 | < 15초 |
| 동시 사용자 | 50명 (초기) |

### 3.2 보안
- API 키(MCP, Claude)는 환경변수로 관리 (.env)
- 사용자 입력 XSS/인젝션 방지
- 법률 상담 결과에 면책 조항 표시 ("법률 자문이 아닌 참고용 정보")

### 3.3 배포

**배포 전략: 로컬 우선 (Local-First)**
- 모든 기능은 **로컬 Docker Compose 환경에서 먼저 개발·테스트**한다
- 클라우드 배포는 **로컬 테스트 완료 후** 진행한다
- 로컬 환경은 클라우드와 동일한 구조를 유지하여 환경 차이를 최소화한다

| 환경 | 구성 | 시점 |
|------|------|------|
| **로컬** | Docker Compose (FastAPI + Next.js + Qdrant + kordoc) | 개발 즉시 |
| **클라우드 (프론트)** | Vercel (Next.js) | 로컬 테스트 완료 후 |
| **클라우드 (백엔드)** | Google Cloud Run (FastAPI + kordoc 사이드카) | 로컬 테스트 완료 후 |
| **클라우드 (벡터DB)** | Qdrant Cloud | 로컬 테스트 완료 후 |

### 3.4 데이터
- 사용자 데이터: SQLite (로컬) / PostgreSQL (클라우드)
- 벡터 데이터: Qdrant (로컬 Docker / 클라우드 Qdrant Cloud)
- 캐싱: MCP 자체 캐시(1h/24h) + Redis (선택)

---

## 4. 기술 스택

| 계층 | 기술 |
|------|------|
| **언어** | Python 3.11+ (백엔드), TypeScript (프론트엔드) |
| **백엔드** | FastAPI |
| **프론트엔드** | Next.js 15 (App Router) + React + TypeScript + Tailwind CSS + shadcn/ui |
| **LLM** | Claude API (claude-sonnet-4-6 기본, opus 선택) |
| **임베딩** | Upstage Solar Embedding (4096차원, 한국어 특화) — `embedding-passage`(저장용) / `embedding-query`(검색용) |
| **벡터DB** | Qdrant (로컬: Docker / 클라우드: Qdrant Cloud) |
| **DB** | SQLite (로컬) / PostgreSQL (클라우드) |
| **MCP 클라이언트** | HTTP 호출 (korean-law-mcp 원격 엔드포인트) |
| **문서 변환** | kordoc (Node.js 마이크로서비스) |
| **알림** | 이메일 (Gmail API) + Slack Webhook |
| **프론트 배포** | Vercel |
| **백엔드 배포** | Docker Compose (로컬), Google Cloud Run (클라우드) |
| **테스트** | pytest, ruff, mypy (백엔드) / Playwright (E2E) |

---

## 5. 데이터 모델 (주요 엔티티)

> v1.0은 비회원 모드 — User 테이블 없이 session_id 기반으로 동작.
> 인증/회원 시스템은 v2.0에서 추가 예정.

```
Session
├── id: UUID (브라우저 세션)
├── created_at: datetime
└── expires_at: datetime

WatchedLaw (Module D)
├── id: UUID
├── session_id: UUID (v1.0) / user_id: FK (v2.0)
├── law_name: str
├── law_id: str (법제처 MST)
├── notification_email: str (선택)
├── notification_slack_webhook: str (선택)
├── last_checked_at: datetime
└── last_revision: str

ConsultationHistory (Module A)
├── id: UUID
├── session_id: UUID
├── question: str
├── answer: str
├── sources: JSON (법령/판례 출처)
├── created_at: datetime
└── rating: int (1-5, 선택)

GeneratedDocument (Module C)
├── id: UUID
├── session_id: UUID
├── doc_type: str
├── input_data: JSON
├── output_markdown: str
├── output_file_url: str (임시 다운로드 URL, 24h 만료)
└── created_at: datetime

LawCheckResult (Module E)
├── id: UUID
├── session_id: UUID
├── service_description: str
├── checklist: JSON
└── created_at: datetime
```

---

## 6. 아키텍처 개요

```
┌──────────────────────────────────────────────────────────────┐
│              Next.js Frontend (Vercel)                        │
│  ┌─────────┬──────────┬──────────┬──────────┬──────────────┐ │
│  │Module A │Module B  │Module C  │Module D  │  Module E    │ │
│  │ 법률상담 │ 판례분석  │ 문서작성  │ 법령추적  │  개발체크    │ │
│  └────┬────┴────┬─────┴────┬─────┴────┬─────┴──────┬──────┘ │
└───────┼─────────┼──────────┼──────────┼────────────┼─────────┘
        │      REST / SSE (스트리밍)     │            │
┌───────▼─────────▼──────────▼──────────▼────────────▼─────────┐
│             FastAPI Backend (Google Cloud Run)                 │
│  ┌───────────────────────────────────────────────────────┐    │
│  │                Core Layer (공통)                        │    │
│  │  ┌──────────┐ ┌──────────┐ ┌────────────────┐         │    │
│  │  │MCP Client│ │Claude API│ │Qdrant Client   │         │    │
│  │  └──────────┘ └──────────┘ └────────────────┘         │    │
│  └───────────────────────────────────────────────────────┘    │
└───────┬──────────────┬───────────────┬────────────────────────┘
        │              │               │
 ┌──────▼──────┐ ┌─────▼─────┐ ┌──────▼──────────────────┐
 │korean-law-  │ │  Qdrant   │ │  kordoc Microservice    │
 │mcp (remote) │ │  Cloud    │ │  (Node.js, Cloud Run)   │
 └─────────────┘ └───────────┘ └─────────────────────────┘
                                       │
                               ┌───────▼───────┐
                               │  알림 서비스    │
                               │ Email + Slack  │
                               └───────────────┘
```

---

## 7. MCP 연동 방식

### 7.1 korean-law-mcp
- **원격 엔드포인트**: `https://korean-law-mcp.fly.dev/mcp`
- **프로토콜**: MCP Streamable HTTP (세션 기반 JSON-RPC)
  - `initialize` → `mcp-session-id` 획득 → 이후 요청에 헤더 포함
- **인증**: 법제처 API 키 (`apiKey` 파라미터로 도구 호출 시 자동 주입)
- **Rate Limiting**: 클라이언트 측 자동 제어
  - 요청 간 최소 2초 간격
  - 429 발생 시 10초→20초→30초 지수 백오프 재시도 (최대 3회)
  - 세션 초기화도 429 재시도 지원 (최대 5회)
- **캐시**: 서버 측 1h/24h 캐시 내장

### 7.2 kordoc (Node.js 마이크로서비스)
- **구성**: Express.js 래퍼 → kordoc 라이브러리 호출
- **배포**: 별도 Cloud Run 서비스 (FastAPI와 독립)
- **API**: REST (POST /parse, POST /convert, POST /compare)
- **용도**: HWP/HWPX 파싱 및 Markdown→HWPX 변환

### 7.3 알림 서비스
- **이메일**: Gmail API (Google OAuth2)
- **Slack**: Incoming Webhook URL (사용자가 등록)
- **트리거**: Cloud Scheduler → Cloud Run (법령 변경 체크 주기적 실행)

---

## 8. 제약 조건

1. **면책 표시 필수**: 모든 AI 답변에 "법률 자문이 아닌 참고용" 면책 조항
2. **MCP 의존성**: korean-law-mcp 원격 서버 가용성에 의존 (무료 공유 서버 — rate limit 존재)
3. **MCP Rate Limit**: 무료 원격 서버의 분당/시간당 요청 제한 → 클라이언트 측 자동 백오프로 대응
4. **kordoc 마이크로서비스**: 별도 Cloud Run 인스턴스 운영 필요 (비용 추가)
5. **Claude API 비용**: 사용량에 따른 API 비용 발생
6. **법제처 API 키 필요**: 법령/판례 검색에 법제처 API 키 필수 (open.law.go.kr에서 발급, 승인 1~2일)
7. **Upstage 임베딩 길이 제한**: 텍스트 2000자 초과 시 자동 truncate

---

## 9. 결정 사항 (확정)

| 항목 | 결정 | 비고 |
|------|------|------|
| **9.1 인증/회원** | v1.0 비회원 (session 기반), v2.0에서 인증 추가 | 모든 기능 비회원 사용 가능 |
| **9.2 벡터DB 데이터** | 사전 임베딩 + 전체 (법령 + 판례) | 초기 데이터 적재 파이프라인 필요 |
| **9.3 kordoc 연동** | Node.js 마이크로서비스 (별도 Cloud Run) | Express.js REST API 래퍼 |
| **9.4 알림 채널** | 이메일 + Slack | Gmail API + Slack Webhook |
| **9.5 과금 모델** | v1.0 무료 공개 | 향후 프리미엄/API 고려 |
| **9.6 백엔드 배포** | Google Cloud Run | Cloud Scheduler로 법령 변경 체크 |
