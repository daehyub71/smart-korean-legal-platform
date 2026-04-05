# PLAN.md — Smart Korean Legal Platform

> 최종 수정: 2026-04-05
> 상태: **확정 (v1.0)**
> 참조: [SPEC.md](SPEC.md)

---

## 1. 전체 Phase 구조

하네스 엔지니어링 방식에 따라, **공통 코어를 먼저 구축**한 후 **5개 모듈을 병렬 개발**한다.
모든 개발·테스트는 **로컬 Docker Compose 환경**에서 수행하며, 클라우드 배포는 로컬 테스트 완료 후 진행한다.

```
Phase 0: 프로젝트 초기화 + Core Layer
   ↓
Phase 1: 데이터 파이프라인 (Qdrant 사전 임베딩)
   ↓
Phase 2: Module A~E 병렬 개발 (하네스 엔지니어링)
   ↓
Phase 3: Frontend 통합 + E2E 테스트
   ↓
Phase 4: 클라우드 배포
```

---

## 2. Phase 상세

### Phase 0 — 프로젝트 초기화 + Core Layer

**목표**: 모노레포 구조 생성, 공통 인프라 구축, 로컬 Docker 환경 구성

#### 0-1. 모노레포 구조

```
smart-korean-legal-platform/
├── backend/                    # FastAPI 백엔드
│   ├── app/
│   │   ├── core/               # 공통 코어 레이어
│   │   │   ├── __init__.py
│   │   │   ├── config.py       # 환경변수 / 설정
│   │   │   ├── mcp_client.py   # korean-law-mcp HTTP 클라이언트
│   │   │   ├── llm_client.py   # Claude API 래퍼 (스트리밍 포함)
│   │   │   ├── qdrant_client.py # Qdrant 벡터 검색 서비스
│   │   │   └── session.py      # 세션 관리
│   │   ├── modules/
│   │   │   ├── counsel/        # Module A — 법률 상담
│   │   │   ├── case_analyzer/  # Module B — 판례 분석
│   │   │   ├── doc_generator/  # Module C — 문서 작성
│   │   │   ├── reg_tracker/    # Module D — 법령 추적
│   │   │   └── dev_checker/    # Module E — 개발 체크
│   │   ├── main.py
│   │   └── dependencies.py
│   ├── tests/
│   │   ├── core/
│   │   ├── modules/
│   │   └── conftest.py
│   ├── scripts/
│   │   └── seed_qdrant.py      # 벡터DB 초기 데이터 적재
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── Dockerfile
├── frontend/                   # Next.js 프론트엔드
│   ├── src/
│   │   ├── app/                # App Router 페이지
│   │   │   ├── page.tsx        # 랜딩
│   │   │   ├── counsel/        # Module A 페이지
│   │   │   ├── cases/          # Module B 페이지
│   │   │   ├── docs/           # Module C 페이지
│   │   │   ├── tracker/        # Module D 페이지
│   │   │   └── dev-check/      # Module E 페이지
│   │   ├── components/         # 공통 UI 컴포넌트
│   │   │   ├── layout/
│   │   │   ├── common/
│   │   │   └── modules/        # 모듈별 컴포넌트
│   │   ├── lib/
│   │   │   ├── api.ts          # 백엔드 API 호출 래퍼
│   │   │   └── stream.ts       # SSE 스트리밍 유틸
│   │   └── types/
│   │       └── index.ts        # 공통 타입 정의
│   ├── package.json
│   ├── next.config.ts
│   ├── tailwind.config.ts
│   └── Dockerfile
├── kordoc-service/             # kordoc Node.js 마이크로서비스
│   ├── src/
│   │   ├── index.ts            # Express.js 서버
│   │   ├── routes/
│   │   │   ├── parse.ts        # POST /parse
│   │   │   ├── convert.ts      # POST /convert
│   │   │   └── compare.ts      # POST /compare
│   │   └── utils/
│   ├── package.json
│   ├── tsconfig.json
│   └── Dockerfile
├── docker-compose.yml          # 로컬 개발 환경
├── docker-compose.prod.yml     # 프로덕션 참고용
├── docs/
│   ├── SPEC.md
│   ├── PLAN.md
│   └── TASK.md
├── .env.example
├── .gitignore
└── CLAUDE.md
```

#### 0-2. Core Layer 구현

| 모듈 | 파일 | 역할 | 의존성 |
|------|------|------|--------|
| **Config** | `core/config.py` | pydantic-settings 기반 환경변수 관리 | — |
| **MCP Client** | `core/mcp_client.py` | korean-law-mcp 원격 엔드포인트 HTTP 호출, 도구별 메서드 | httpx |
| **LLM Client** | `core/llm_client.py` | Claude API 래퍼, 스트리밍 응답, 프롬프트 템플릿 | anthropic |
| **Qdrant Client** | `core/qdrant_client.py` | 벡터 upsert/search/delete, 컬렉션 관리 | qdrant-client |
| **Session** | `core/session.py` | UUID 기반 세션 생성/조회, SQLite 저장 | — |

**Core Layer 인터페이스 (각 모듈이 사용할 API)**:

```python
# mcp_client.py
class MCPClient:
    async def call_tool(self, tool_name: str, params: dict) -> dict: ...
    async def search_law(self, query: str) -> list[LawResult]: ...
    async def search_precedents(self, query: str) -> list[PrecedentResult]: ...
    async def get_law_text(self, law_id: str) -> LawText: ...
    async def get_precedent_text(self, case_id: str) -> PrecedentText: ...
    async def compare_old_new(self, law_id: str) -> CompareResult: ...
    async def get_law_history(self, law_id: str) -> list[HistoryEntry]: ...
    async def chain_action_basis(self, query: str) -> ActionBasisResult: ...
    # ... 기타 도구 래퍼

# llm_client.py
class LLMClient:
    async def generate(self, prompt: str, context: list[dict]) -> str: ...
    async def stream(self, prompt: str, context: list[dict]) -> AsyncIterator[str]: ...

# qdrant_client.py
class QdrantService:
    async def search(self, query: str, collection: str, limit: int = 10) -> list[SearchResult]: ...
    async def upsert(self, collection: str, documents: list[Document]) -> None: ...
    async def create_collection(self, name: str, vector_size: int) -> None: ...
```

#### 0-3. Docker Compose (로컬 환경)

```yaml
# docker-compose.yml 구성
services:
  backend:     # FastAPI (port 8000)
  frontend:    # Next.js (port 3000)
  qdrant:      # Qdrant (port 6333)
  kordoc:      # kordoc Express.js (port 4000)
```

#### 0-4. kordoc 마이크로서비스

| 엔드포인트 | 메서드 | 입력 | 출력 |
|-----------|--------|------|------|
| `/parse` | POST | multipart/form-data (HWP/HWPX/PDF 파일) | `{ markdown, fileType, isImageBased, pageCount }` |
| `/convert` | POST | `{ markdown: string }` | Markdown 파일 (향후 HWPX 지원 예정) |
| `/compare` | POST | multipart/form-data (파일 2개) | `{ fileA, fileB, markdownA, markdownB }` |
| `/health` | GET | — | `{ status: "ok" }` |

---

### Phase 1 — 데이터 파이프라인 (Qdrant 사전 임베딩)

**목표**: 전체 법령 + 판례를 Qdrant에 사전 임베딩

#### 1-1. 임베딩 전략

| 컬렉션 | 데이터 소스 | 단위 | 예상 건수 |
|--------|-----------|------|----------|
| `laws` | korean-law-mcp `search_all` → `get_law_text` | 조문 단위 (제N조) | ~500,000+ |
| `precedents` | korean-law-mcp `search_precedents` → `get_precedent_text` | 판례 전문 (chunk 분할) | ~200,000+ |

#### 1-2. 임베딩 파이프라인

```
MCP search_all (법령 목록)
  → 법령별 get_law_text (전문 조회)
  → 조문 단위 분할
  → Claude API 임베딩 (voyage-3 또는 대안)
  → Qdrant upsert

MCP search_precedents (판례 목록)
  → 판례별 get_precedent_text (전문 조회)
  → 청크 분할 (1000토큰 단위, 200토큰 오버랩)
  → 임베딩
  → Qdrant upsert
```

#### 1-3. 임베딩 모델 (확정, 검증 완료)

**Upstage Solar Embedding** 사용

| 항목 | 값 |
|------|-----|
| 저장용 모델 | `embedding-passage` |
| 검색용 모델 | `embedding-query` |
| API 엔드포인트 | `https://api.upstage.ai/v1/embeddings` |
| 차원 | 4096 |
| 비용 | 무료 티어 (초과 시 유료) |
| 한국어 성능 | 최상 (한국어 특화) |

> **참고**: 문서를 Qdrant에 저장할 때는 `embedding-passage`, 사용자 질문으로 검색할 때는 `embedding-query`를 사용한다.

#### 1-4. 적재 스크립트

`backend/scripts/seed_qdrant.py` — 배치 실행, 재시작 가능(checkpoint), 진행률 표시

---

### Phase 2 — Module A~E 병렬 개발 (하네스 엔지니어링)

**목표**: Core Layer 인터페이스를 사용하여 5개 모듈을 병렬 구현

> 각 모듈은 **독립된 Agent**가 담당하며, Core Layer 인터페이스만 사용한다.
> 모듈 간 직접 의존성 없음 — 병렬 개발 가능.

#### Module A — 법률 상담 (counsel/)

| 구성 | 파일 | 설명 |
|------|------|------|
| Router | `router.py` | `POST /api/counsel` (스트리밍), `GET /api/counsel/history` |
| Service | `service.py` | 질문 → 법률용어 변환 → MCP 검색 → Qdrant 유사도 → LLM 답변 |
| Schema | `schemas.py` | 요청/응답 Pydantic 모델 |
| Prompt | `prompts.py` | 법률 상담 전용 프롬프트 템플릿 |
| Test | `tests/modules/test_counsel.py` | 단위 + 통합 테스트 |

**API 흐름**:
```
POST /api/counsel  (SSE 스트리밍)
  ← { question: "집주인이 보증금을 안 돌려줘요" }
  → SSE: { type: "searching", message: "관련 법령 검색 중..." }
  → SSE: { type: "sources", laws: [...], precedents: [...] }
  → SSE: { type: "answer_chunk", text: "..." }  (반복)
  → SSE: { type: "done", disclaimer: "본 답변은 법률 자문이 아닌 참고용입니다." }
```

#### Module B — 판례 분석 (case_analyzer/)

| 구성 | 파일 | 설명 |
|------|------|------|
| Router | `router.py` | `GET /api/cases/search`, `GET /api/cases/{id}`, `GET /api/cases/{id}/similar` |
| Service | `service.py` | 판례 검색/요약/유사추천/키워드추출/트렌드 |
| Schema | `schemas.py` | 판례 카드, 트렌드 데이터 모델 |
| Test | `tests/modules/test_case_analyzer.py` | |

**API 흐름**:
```
GET /api/cases/search?q=임대차+보증금&type=all
  → { results: [판례카드...], total: N }

GET /api/cases/{id}
  → { full_text, summary, keywords, related_laws }

GET /api/cases/{id}/similar
  → { similar: [판례카드...] }

GET /api/cases/trends?keyword=임대차
  → { yearly_counts: [...], keyword_cloud: [...] }
```

#### Module C — 문서 작성 (doc_generator/)

| 구성 | 파일 | 설명 |
|------|------|------|
| Router | `router.py` | `GET /api/docs/types`, `POST /api/docs/generate`, `GET /api/docs/download/{id}` |
| Service | `service.py` | 문서 유형별 법령 조회 → LLM 초안 생성 → kordoc 변환 |
| Templates | `templates.py` | 문서 유형별 프롬프트 + 구조 템플릿 |
| Schema | `schemas.py` | |
| Test | `tests/modules/test_doc_generator.py` | |

**API 흐름**:
```
GET /api/docs/types
  → { types: ["내용증명", "고소장", "이의신청서", ...] }

POST /api/docs/generate  (SSE 스트리밍)
  ← { type: "내용증명", situation: "..." }
  → SSE: { type: "researching", laws: [...] }
  → SSE: { type: "draft_chunk", text: "..." }  (반복)
  → SSE: { type: "done", doc_id: "uuid", preview_markdown: "..." }

GET /api/docs/download/{id}?format=hwp
  → HWPX 파일 (binary)
GET /api/docs/download/{id}?format=pdf
  → PDF 파일 (binary)
```

#### Module D — 법령 추적 (reg_tracker/)

| 구성 | 파일 | 설명 |
|------|------|------|
| Router | `router.py` | `POST /api/tracker/watch`, `GET /api/tracker/list`, `DELETE /api/tracker/{id}`, `GET /api/tracker/{id}/history` |
| Service | `service.py` | 법령 등록, 변경 감지, 신구대비, AI 영향 분석 |
| Scheduler | `scheduler.py` | 주기적 법령 변경 체크 (로컬: APScheduler / 클라우드: Cloud Scheduler) |
| Notifier | `notifier.py` | Gmail API + Slack Webhook 알림 발송 |
| Schema | `schemas.py` | |
| Test | `tests/modules/test_reg_tracker.py` | |

**API 흐름**:
```
POST /api/tracker/watch
  ← { law_name: "주택임대차보호법", email: "user@gmail.com", slack_webhook: "https://..." }
  → { id: "uuid", law_id: "MST...", status: "watching" }

GET /api/tracker/{id}/history
  → { changes: [{ date, old_new_compare, impact_analysis }] }

# 스케줄러 (내부)
check_all_watched_laws()
  → 변경 감지 시 → compare_old_new → chain_amendment_track → AI 분석 → 알림 발송
```

#### Module E — 개발 체크 (dev_checker/)

| 구성 | 파일 | 설명 |
|------|------|------|
| Router | `router.py` | `POST /api/dev-check/analyze` |
| Service | `service.py` | 서비스 설명 → 키워드 추출 → 법령 매핑 → 체크리스트 생성 |
| LawMap | `law_map.py` | 개발자 관련 주요 법률 매핑 (개인정보보호법, 정보통신망법 등) |
| Schema | `schemas.py` | |
| Test | `tests/modules/test_dev_checker.py` | |

**API 흐름**:
```
POST /api/dev-check/analyze  (SSE 스트리밍)
  ← { service_description: "위치 기반 음식 배달 앱, 결제 포함" }
  → SSE: { type: "analyzing", message: "키워드 추출 중..." }
  → SSE: { type: "law_found", law: { name: "위치정보법", relevance: "high", ... } }
  → SSE: { type: "law_found", law: { name: "전자상거래법", ... } }
  → SSE: { type: "done", checklist: [...], summary: "..." }
```

---

### Phase 3 — Frontend 통합 + E2E 테스트

**목표**: Next.js 프론트엔드에서 5개 모듈 UI 통합, 전체 E2E 테스트

#### 3-1. 페이지 구성

| 경로 | 모듈 | 핵심 UI |
|------|------|---------|
| `/` | 랜딩 | 기능 소개 + 모듈 네비게이션 |
| `/counsel` | Module A | 채팅 인터페이스, 출처 사이드패널 |
| `/cases` | Module B | 검색 + 결과 카드 리스트, 상세 모달, 트렌드 차트 |
| `/docs` | Module C | 문서 유형 선택 → 폼 → Markdown 미리보기 → 다운로드 |
| `/tracker` | Module D | 관심 법령 리스트, 변경 타임라인, 알림 설정 |
| `/dev-check` | Module E | 서비스 설명 입력 → 체크리스트 결과 |

#### 3-2. 공통 컴포넌트

| 컴포넌트 | 용도 |
|----------|------|
| `StreamChat` | SSE 스트리밍 채팅 UI (Module A, C, E 공용) |
| `LawCard` | 법령 정보 카드 (전 모듈 공용) |
| `PrecedentCard` | 판례 요약 카드 (Module A, B 공용) |
| `DiffViewer` | 신구대비 뷰어 (Module D) |
| `TreeViewer` | 위임구조 트리 시각화 (Module D) |
| `Disclaimer` | 면책 조항 배너 (전 모듈 공용) |

#### 3-3. E2E 테스트

- 각 모듈별 핵심 시나리오 1~2개 E2E 테스트
- Docker Compose 환경에서 전체 스택 구동 후 테스트
- 도구: Playwright

---

### Phase 4 — 클라우드 배포

> **전제 조건**: Phase 3 E2E 테스트 전체 통과

#### 4-1. 배포 대상

| 서비스 | 플랫폼 | 설정 |
|--------|--------|------|
| Frontend | Vercel | Next.js auto-deploy (GitHub 연동) |
| Backend (FastAPI) | Google Cloud Run | Dockerfile, 환경변수 Secret Manager |
| kordoc Service | Google Cloud Run | 별도 서비스, 내부 통신 |
| Qdrant | Qdrant Cloud | Free tier → Scale up |
| Scheduler | Google Cloud Scheduler | 법령 변경 체크 cron (1일 1회) |
| DB | Cloud SQL (PostgreSQL) | SQLite → PostgreSQL 마이그레이션 |

#### 4-2. CI/CD

```
GitHub Push → GitHub Actions
  → lint (ruff) + type check (mypy) + test (pytest)
  → build Docker image → push to Artifact Registry
  → deploy to Cloud Run
  → Vercel auto-deploy (frontend)
```

#### 4-3. 환경변수 (Secret Manager)

```
ANTHROPIC_API_KEY=
MCP_ENDPOINT=https://korean-law-mcp.fly.dev/mcp
QDRANT_URL=
QDRANT_API_KEY=
KORDOC_SERVICE_URL=
GMAIL_CLIENT_ID=
GMAIL_CLIENT_SECRET=
GMAIL_REFRESH_TOKEN=
DATABASE_URL=
```

---

## 3. 모듈 의존관계

```
                    ┌──────────┐
                    │  Config  │
                    └────┬─────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
   ┌─────▼─────┐  ┌─────▼─────┐  ┌──────▼──────┐
   │ MCP Client│  │ LLM Client│  │Qdrant Client│
   └─────┬─────┘  └─────┬─────┘  └──────┬──────┘
         │               │               │
         └───────────────┼───────────────┘
                         │
    ┌────────┬───────┬───┴───┬────────┬─────────┐
    │        │       │       │        │         │
 ┌──▼──┐ ┌──▼──┐ ┌──▼──┐ ┌──▼──┐ ┌───▼───┐ ┌──▼───┐
 │ Mod │ │ Mod │ │ Mod │ │ Mod │ │ Mod   │ │kordoc│
 │  A  │ │  B  │ │  C  │ │  D  │ │  E    │ │ svc  │
 └─────┘ └─────┘ └──┬──┘ └──┬──┘ └───────┘ └──────┘
                     │       │
                     │  ┌────▼────┐
                     └──► kordoc  │  (Module C만 kordoc 사용)
                        │ service │
                        └────┬────┘
                             │
                        ┌────▼────┐
                        │Notifier │  (Module D만 알림 사용)
                        │Gmail+   │
                        │Slack    │
                        └─────────┘
```

모듈 간 직접 의존 없음 → **병렬 개발 가능** 확인

---

## 4. 마일스톤

| 마일스톤 | Phase | 완료 기준 |
|----------|-------|----------|
| **M0: 인프라 Ready** | Phase 0 | Docker Compose 구동, Core Layer 테스트 통과, kordoc 서비스 헬스체크 OK |
| **M1: 데이터 Ready** | Phase 1 | 전체 법령/판례 Qdrant 적재 완료, 검색 테스트 통과 |
| **M2: 모듈 Complete** | Phase 2 | 5개 모듈 개별 단위/통합 테스트 전체 통과 |
| **M3: UI Complete** | Phase 3 | 프론트엔드 5개 페이지 완성, E2E 테스트 통과 |
| **M4: 배포 Complete** | Phase 4 | 클라우드 전체 서비스 가동, 헬스체크 OK |

---

## 5. 리스크 및 대응

| 리스크 | 영향 | 대응 |
|--------|------|------|
| **MCP 원격 서버 장애** | 전체 기능 마비 | 로컬 MCP 서버 fallback 옵션, 캐시 레이어 추가 |
| **MCP Rate Limit** | 대량 적재 시 429 에러 | 클라이언트 자동 백오프 (2초 간격 + 지수 재시도) 구현 완료 |
| **법령/판례 전체 임베딩 시간** | Phase 1 지연 | 배치 처리 + checkpoint, 우선 주요 법령만 먼저 적재 |
| **Upstage 임베딩 길이 제한** | 긴 조문 임베딩 실패 (400) | 텍스트 2000자 자동 truncate + 배치 5건씩 분할 |
| **임베딩 비용** | 50만건+ 임베딩 비용 | Upstage Solar 무료 티어 활용, 초과 시 유료 전환 |
| **Claude API 비용 폭증** | 운영비 초과 | 응답 캐싱, rate limiting, 일일 한도 설정 |
| **kordoc HWP 변환 품질** | 문서 깨짐 | kordoc 이슈 트래커 모니터링, 대안(LibreOffice) 준비 |
| **Gmail API 할당량** | 알림 발송 실패 | 일일 발송 한도 모니터링, 큐 기반 재시도 |
| **Qdrant Cloud 무료 티어 한계** | 데이터 용량 초과 | 로컬 Qdrant Docker로 fallback, 또는 유료 전환 |

---

## 6. 결정 사항 (확정)

| 항목 | 결정 | 이유 |
|------|------|------|
| **6.1 임베딩 모델** | Upstage Solar Embedding | 한국어 법률 데이터에 최적, 무료 티어 |
| **6.2 UI 프레임워크** | shadcn/ui + TanStack Table + Recharts | Tailwind+Next.js+Vercel 궁합 최적 |
| **6.3 E2E 테스트** | Playwright | SSE 스트리밍 네이티브 지원, Vercel 추천 |
