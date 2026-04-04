# TASK.md — Smart Korean Legal Platform

> 최종 수정: 2026-04-04
> 참조: [SPEC.md](SPEC.md) | [PLAN.md](PLAN.md)

---

## Phase 0 — 프로젝트 초기화 + Core Layer

### 0-1. 모노레포 초기화
- [x] Git 저장소 초기화 + `.gitignore` 작성
- [x] CLAUDE.md 작성 (프로젝트별 가이드)
- [x] `.env.example` 작성 (모든 환경변수 템플릿)
- [x] 모노레포 디렉토리 구조 생성 (`backend/`, `frontend/`, `kordoc-service/`, `docs/`)

### 0-2. Backend 초기화
- [x] `backend/` Python 프로젝트 설정 (venv 3.11, requirements.txt, requirements-dev.txt)
- [x] FastAPI 앱 뼈대 (`main.py`, `dependencies.py`)
- [x] `app/core/__init__.py` 패키지 구조
- [x] `app/modules/` 5개 모듈 패키지 디렉토리 생성
- [x] `tests/` 디렉토리 구조 + `conftest.py`
- [x] `backend/Dockerfile` 작성
- [x] ruff + mypy 설정 (`pyproject.toml`)

### 0-3. Frontend 초기화
- [x] Next.js 15 프로젝트 생성 (App Router, TypeScript, Tailwind)
- [x] shadcn/ui 설치 + 초기 설정
- [x] 공통 레이아웃 (`layout.tsx` — lang="ko", 메타데이터)
- [x] `lib/api.ts` (백엔드 API 호출 래퍼 뼈대)
- [x] `lib/stream.ts` (SSE 스트리밍 유틸 뼈대)
- [x] `types/index.ts` (공통 타입 정의)
- [x] `frontend/Dockerfile` 작성
- [x] 5개 모듈 페이지 뼈대 (counsel, cases, docs, tracker, dev-check)

### 0-4. kordoc 마이크로서비스 초기화
- [x] `kordoc-service/` Node.js 프로젝트 생성 (Express.js, TypeScript)
- [x] kordoc 패키지 설치
- [x] `POST /parse` 엔드포인트 구현 (kordoc 실제 API 반영: `ParseResult.success` 기반)
- [x] `POST /convert` 엔드포인트 구현 (placeholder — kordoc에 markdownToHwpx 미제공)
- [x] `POST /compare` 엔드포인트 구현 (양쪽 파싱 후 Markdown 반환)
- [x] `GET /health` 엔드포인트 구현
- [x] `kordoc-service/Dockerfile` 작성
- [x] TypeScript 타입 체크 통과

### 0-5. Docker Compose (로컬 환경)
- [x] `docker-compose.yml` 작성 (backend, frontend, qdrant, kordoc-service)
- [x] 전체 스택 `docker-compose up` 동작 확인 (4개 서비스 전부 구동)
- [x] 각 서비스 헬스체크 확인 (backend:8000, frontend:3000, qdrant:6333, kordoc:4000)
- [x] `Dockerfile.dev` 분리 (frontend dev 모드용)
- [x] 헬스체크 수정 (Qdrant/kordoc — curl/wget 대신 bash TCP 체크)

### 0-6. Core Layer — Config
- [x] `core/config.py` — pydantic-settings 기반 환경변수 관리 (`extra="ignore"` 설정)
- [x] 테스트: `tests/core/test_config.py`

### 0-7. Core Layer — MCP Client
- [x] `core/mcp_client.py` — korean-law-mcp HTTP 클라이언트
- [x] `call_tool()` 범용 메서드 (JSON-RPC over HTTP)
- [x] `search_law()`, `search_precedents()` 래퍼
- [x] `get_law_text()`, `get_precedent_text()` 래퍼
- [x] `compare_old_new()`, `get_law_history()` 래퍼
- [x] `chain_action_basis()`, `chain_amendment_track()` 래퍼
- [x] `get_daily_to_legal()`, `search_ai_law()` 래퍼
- [x] 테스트: `tests/core/test_mcp_client.py` (mock 테스트)

### 0-8. Core Layer — LLM Client
- [x] `core/llm_client.py` — Claude API 래퍼 (MessageParam 타입, TextBlock 추출)
- [x] `generate()` 동기 응답 메서드
- [x] `stream()` SSE 스트리밍 메서드 (AsyncIterator)
- [x] 테스트: `tests/core/test_llm_client.py`
- [x] 실제 API 호출 검증 완료 (claude-sonnet-4-20250514)

### 0-9. Core Layer — Qdrant Client
- [x] `core/qdrant_service.py` — Qdrant 벡터 서비스
- [x] `create_collection()` 컬렉션 생성 (4096차원)
- [x] `upsert()` 벡터 삽입
- [x] `search()` 유사도 검색
- [x] `delete_collection()` 컬렉션 삭제
- [x] 테스트: `tests/core/test_qdrant_service.py`

### 0-10. Core Layer — Embedding Client
- [x] `core/embedding_client.py` — Upstage Solar Embedding 래퍼
- [x] `embed()` 단일 텍스트 임베딩 (query/passage 모드 분리)
- [x] `embed_batch()` 배치 임베딩
- [x] 테스트: `tests/core/test_embedding_client.py`
- [x] 실제 API 호출 검증 완료 (embedding-query/embedding-passage, 4096차원)

> **참고**: Upstage 모델명이 변경됨
> - ~~solar-embedding-1-large~~ → `embedding-query` (검색용) / `embedding-passage` (저장용)
> - API URL: `https://api.upstage.ai/v1/embeddings`

### 0-11. Core Layer — Session
- [x] `core/session.py` — UUID 기반 세션 관리
- [x] SQLite 세션 저장/조회/만료
- [x] 테스트: `tests/core/test_session.py`

### 0-12. Core Layer 통합 검증
- [x] 모든 Core 테스트 통과: `pytest tests/core/ -v` (15/15)
- [x] ruff check 통과
- [x] mypy 통과

> **Phase 0 완료 기준**: Docker Compose 구동, 4개 서비스 헬스체크 OK, Core Layer 테스트 전체 통과
> **Phase 0 완료 일시**: 2026-04-04

---

## Phase 1 — 데이터 파이프라인 (Qdrant 사전 임베딩)

### 1-1. 임베딩 파이프라인 — 코드 구현
- [x] `scripts/seed_qdrant.py` 스크립트 뼈대 (체크포인트, 청크 분할 포함)
- [x] MCP 클라이언트 세션 프로토콜 반영 (initialize → session-id 기반 호출)
- [x] Qdrant 컬렉션 생성/적재/검색 E2E 테스트 (더미 데이터, 5건)
- [x] 검색 품질 확인: "보증금 돌려받기" → 임대차보호법 1위, "해고" → 근로기준법 1위

### 1-2. 데이터 적재 실행 (법제처 API 키 승인 대기)
- [ ] 법제처 API 키 승인 확인
- [ ] `.env`에 `LAW_API_KEY` 입력
- [ ] `laws` 컬렉션 전체 적재 실행
- [ ] `precedents` 컬렉션 전체 적재 실행
- [ ] 적재 완료 통계 기록 (건수, 소요 시간)
- [ ] 실제 데이터 검색 품질 검증

> **Phase 1 완료 기준**: 전체 법령/판례 Qdrant 적재 완료, 검색 테스트 통과
> **Phase 1 상태**: 코드 준비 완료, 법제처 API 키 승인 대기 중 (2026-04-04 신청)

---

## Phase 2 — Module A~E 병렬 개발 (하네스 엔지니어링)

> 아래 5개 모듈은 **병렬 개발** — Core Layer 인터페이스만 사용, 모듈 간 의존 없음

### Module A — 법률 상담 (counsel/)

#### A-1. 백엔드
- [x] `modules/counsel/schemas.py` — CounselRequest, CounselResponse, SourceItem, HistoryItem
- [x] `modules/counsel/prompts.py` — 시스템 프롬프트 + build_counsel_prompt
- [x] `modules/counsel/service.py` — Qdrant 검색 → MCP 검색 → Claude 스트리밍 (SSE 4종 이벤트)
- [x] `modules/counsel/router.py` — `POST /api/counsel` (SSE StreamingResponse)
- [x] 테스트: `tests/modules/test_counsel.py` — 16건 통과 (스키마, 프롬프트, 서비스 mock)

#### A-2. 프론트엔드
- [ ] `/counsel` 페이지 레이아웃
- [ ] 채팅 입력 컴포넌트 (질문 폼)
- [ ] StreamChat 컴포넌트 (SSE 응답 실시간 렌더링)
- [ ] 출처 사이드패널 (법령/판례 카드 리스트)
- [ ] 면책 조항 배너
- [ ] 상담 이력 리스트 (세션 기반)

---

### Module B — 판례 분석 (case_analyzer/)

#### B-1. 백엔드
- [x] `modules/case_analyzer/schemas.py` — 7개 모델 (CaseCard, CaseDetail, SimilarCase, TrendData 등)
- [x] `modules/case_analyzer/service.py` — 검색/상세/유사/트렌드 + 헬퍼 메서드
- [x] `modules/case_analyzer/router.py` — 4개 GET 엔드포인트
- [x] 테스트: `tests/modules/test_case_analyzer.py` — 30건 통과

#### B-2. 프론트엔드
- [ ] `/cases` 페이지 레이아웃
- [ ] 검색 바 (키워드 + 기관 필터)
- [ ] 판례 카드 리스트 (PrecedentCard 컴포넌트)
- [ ] 판례 상세 모달 (전문 + 요약 + 키워드)
- [ ] 유사 판례 섹션
- [ ] 트렌드 차트 (Recharts — 연도별 건수, 키워드 클라우드)

---

### Module C — 문서 작성 (doc_generator/)

#### C-1. 백엔드
- [x] `modules/doc_generator/schemas.py` — DocType, DocGenerateRequest/Response, DocDownloadResponse
- [x] `modules/doc_generator/templates.py` — 6개 문서 유형 템플릿 (내용증명~계약서 검토)
- [x] `modules/doc_generator/service.py` — MCP 법령 조회 → Claude 스트리밍 → kordoc 변환 + 24h 만료
- [x] `modules/doc_generator/router.py` — 3개 엔드포인트 (types, generate SSE, download)
- [x] 테스트: `tests/modules/test_doc_generator.py` — 16건 통과

#### C-2. 프론트엔드
- [ ] `/docs` 페이지 레이아웃
- [ ] 문서 유형 선택 카드 그리드
- [ ] 상황 입력 폼 (문서 유형별 동적 필드)
- [ ] Markdown 미리보기 (실시간 스트리밍)
- [ ] 다운로드 버튼 (HWP / PDF)
- [ ] 생성 이력 리스트

---

### Module D — 법령 추적 (reg_tracker/)

#### D-1. 백엔드
- [x] `modules/reg_tracker/schemas.py` — 5개 모델 (WatchRequest, WatchedLaw, LawChange 등)
- [x] `modules/reg_tracker/service.py` — watch/unwatch/list/history/suggest/check_changes
- [x] `modules/reg_tracker/notifier.py` — Gmail API (OAuth2 refresh) + Slack Webhook
- [x] `modules/reg_tracker/scheduler.py` — check_all_watched_laws 배치 함수
- [x] `modules/reg_tracker/router.py` — 5개 엔드포인트 (CRUD + suggest)
- [x] 테스트: `tests/modules/test_reg_tracker.py` — 22건 통과 (서비스, 알림, 라우터)

#### D-2. 프론트엔드
- [ ] `/tracker` 페이지 레이아웃
- [ ] 법령 등록 폼 (자동완성 + 이메일/Slack 설정)
- [ ] 관심 법령 리스트 (카드 형태, 삭제 기능)
- [ ] 변경 타임라인 (DiffViewer — 신구대비표)
- [ ] 위임구조 트리 시각화 (TreeViewer)
- [ ] AI 영향 분석 리포트 뷰

---

### Module E — 개발 체크 (dev_checker/)

#### E-1. 백엔드
- [x] `modules/dev_checker/schemas.py` — DevCheckRequest, ChecklistItem, DevCheckResponse
- [x] `modules/dev_checker/law_map.py` — 8개 법률 매핑 (개인정보보호법~청소년보호법, 키워드 15~25개씩)
- [x] `modules/dev_checker/service.py` — 키워드 추출 → 법률 매핑 → MCP 검색 → Claude 분석 (SSE)
- [x] `modules/dev_checker/router.py` — `POST /api/dev-check/analyze` (SSE)
- [x] 테스트: `tests/modules/test_dev_checker.py` — 13건 통과

#### E-2. 프론트엔드
- [ ] `/dev-check` 페이지 레이아웃
- [ ] 서비스 설명 입력 (textarea + 예시 버튼)
- [ ] 분석 진행 표시 (SSE 스트리밍 — 발견된 법률 실시간 표시)
- [ ] 체크리스트 결과 뷰 (법률별 카드 + 체크박스)
- [ ] 결과 다운로드 (Markdown / PDF)

---

### Phase 2 공통
- [x] 모든 모듈 단위 테스트 통과: `pytest tests/ -v` (139/139)
- [x] ruff check 통과
- [x] mypy 통과 (36 files)
- [x] 하네스 엔지니어링: 5개 Agent 병렬 개발 → 통합 검증 완료

> **Phase 2 완료 기준**: 5개 모듈 개별 단위/통합 테스트 전체 통과
> **Phase 2 완료 일시**: 2026-04-04 (백엔드만, 프론트엔드는 Phase 3)

---

## Phase 3 — Frontend 통합 + E2E 테스트

### 3-1. 공통 컴포넌트 (하네스 엔지니어링 — 3 Agent 병렬)
- [x] `NavBar` — 반응형 네비게이션 (햄버거 메뉴, 활성 라우트 하이라이트)
- [x] `StreamChat` — SSE 스트리밍 채팅 UI
- [x] `LawCard` — 법령 정보 카드 (더보기/접기 토글)
- [x] `Disclaimer` — 면책 조항 배너 (닫기 가능)
- [x] `layout.tsx` — NavBar 통합, lang="ko"

### 3-2. 랜딩 + 모듈 페이지
- [x] `/` 랜딩 — 히어로 + 5개 기능 카드 + 면책 배너
- [x] `/counsel` — 채팅 UI + 소스 사이드바 + SSE 스트리밍 (4종 이벤트)
- [x] `/cases` — 검색 + 카드 그리드 + 상세 Dialog
- [x] `/docs` — 3단계 플로우 (유형 선택 → 입력 → 미리보기 + HWP/PDF/MD 다운로드)
- [x] `/tracker` — 법령 등록 (자동완성) + 카드 리스트 + 변경 이력 diff 뷰
- [x] `/dev-check` — 서비스 설명 + 예시 버튼 + SSE 분석 + 체크리스트 카드

### 3-3. 빌드 검증
- [x] Next.js production build 성공 (7/7 라우트)
- [x] TypeScript 컴파일 성공
- [ ] 모바일 반응형 수동 확인
- [ ] 다크모드 수동 확인

### 3-4. 프론트-백엔드 통합 테스트
- [ ] 로컬 Docker Compose 전체 구동
- [ ] Module A: 법률 상담 질문 → 답변 수신 확인
- [ ] Module B: 판례 검색 → 결과 표시 확인
- [ ] Module C: 문서 생성 → 다운로드 확인
- [ ] Module D: 법령 등록 → 이력 조회 확인
- [ ] Module E: 서비스 분석 → 체크리스트 확인

### 3-5. Playwright E2E 테스트
- [x] Playwright + Chromium 설치
- [x] playwright.config.ts 설정
- [x] E2E: 랜딩 페이지 렌더링 확인
- [x] E2E: 5개 모듈 페이지 네비게이션
- [x] E2E: 법률 상담 — 입력 영역/버튼 렌더링, 빈 입력 비활성화
- [x] E2E: 판례 분석 — 검색 바 렌더링
- [x] E2E: 문서 작성 — 유형 카드 렌더링
- [x] E2E: 법령 추적 — 등록 폼 렌더링
- [x] E2E: 개발 체크 — 입력/예시 버튼 렌더링, 예시 클릭 동작
- [x] **10/10 E2E 테스트 통과** (4.5s)

> 참고: 백엔드 연동 E2E (스트리밍 응답 등)는 법제처 API 키 승인 후 추가 예정

### 3-6. 프론트-백엔드 통합 테스트 (더미 데이터)
- [x] Qdrant 더미 데이터 적재 (법령 20건 + 판례 10건, `scripts/seed_dummy.py`)
- [x] 로컬 Docker Compose 전체 구동 (4개 서비스)
- [x] Module A: "보증금 돌려받고 싶어요" → SSE 스트리밍 답변 수신 확인 (Qdrant + Claude)
- [x] Module B: Swagger 15개 API 엔드포인트 확인
- [x] Module C: 6개 문서 유형 목록 반환 확인
- [x] Module D: 추적 목록 빈 배열 반환 확인
- [x] Frontend: HTTP 200 정상 응답
- [ ] Module E: 서비스 분석 → 체크리스트 확인 (수동 테스트 필요)

### 3-7. 성능 확인 (통합 테스트 완료 후)
- [ ] 법률 상담 응답 시간 < 10초 (스트리밍 첫 바이트)
- [ ] 판례 검색 결과 < 3초
- [ ] 문서 생성 < 15초

> **Phase 3 완료 기준**: 프론트엔드 5개 페이지 완성, E2E 테스트 전체 통과
> **Phase 3 상태**: UI 완성 + E2E 10/10 통과 (2026-04-04), 통합 테스트는 법제처 API 키 대기

---

## Phase 4 — 클라우드 배포

> **전제 조건**: Phase 3 로컬 E2E 테스트 전체 통과

### 4-1. Google Cloud 준비
- [x] GCP 프로젝트 생성 (`smart-korean-legal-platform`)
- [x] Gmail API 사용 설정 + OAuth2 클라이언트 생성 + Refresh Token 발급
- [ ] Artifact Registry 저장소 생성
- [ ] Secret Manager에 환경변수 등록
- [ ] Cloud Scheduler 설정 (법령 변경 체크 cron)

### 4-2. Qdrant Cloud
- [ ] Qdrant Cloud 클러스터 생성
- [ ] 로컬 Qdrant → Qdrant Cloud 데이터 마이그레이션
- [ ] 연결 테스트

### 4-3. Backend 배포 (Cloud Run)
- [ ] FastAPI Docker 이미지 빌드 + Artifact Registry 푸시
- [ ] Cloud Run 서비스 배포 (환경변수 Secret Manager 연결)
- [ ] 헬스체크 확인
- [ ] API 테스트 (curl)

### 4-4. kordoc Service 배포 (Cloud Run)
- [ ] kordoc Docker 이미지 빌드 + 푸시
- [ ] Cloud Run 서비스 배포
- [ ] 헬스체크 확인
- [ ] FastAPI ↔ kordoc 내부 통신 테스트

### 4-5. Frontend 배포 (Vercel)
- [ ] GitHub 저장소 Vercel 연동
- [ ] 환경변수 설정 (NEXT_PUBLIC_API_URL 등)
- [ ] 배포 + 도메인 확인
- [ ] 프론트 ↔ 백엔드 CORS 설정 확인

### 4-6. DB 마이그레이션
- [ ] Cloud SQL (PostgreSQL) 인스턴스 생성
- [ ] SQLite → PostgreSQL 마이그레이션 스크립트
- [ ] 연결 테스트

### 4-7. CI/CD
- [x] GitHub Actions 워크플로우 작성 (`.github/workflows/ci.yml`)
  - [x] backend-ci: ruff + mypy + pytest
  - [x] frontend-ci: lint + build
  - [x] e2e-ci: Playwright chromium
  - [x] kordoc-ci: TypeScript check
- [ ] Docker build + push to Artifact Registry (배포 시 추가)
- [ ] Cloud Run 배포 step (배포 시 추가)
- [ ] Vercel auto-deploy 확인 (GitHub 연동 시)

### 4-8. 클라우드 E2E 검증
- [ ] 전체 서비스 헬스체크
- [ ] Module A~E 핵심 시나리오 수동 테스트
- [ ] Cloud Scheduler 법령 변경 체크 동작 확인
- [ ] Gmail 알림 발송 테스트
- [ ] Slack 알림 발송 테스트

> **Phase 4 완료 기준**: 클라우드 전체 서비스 가동, 헬스체크 OK, E2E 수동 테스트 통과
> **Phase 4 완료 일시**: ____

---

## 추가 완료 항목 (Phase 횡단)

- [x] DB 스키마 모듈 (`app/core/database.py`) — 5개 테이블, async CRUD, 10 tests
- [x] Dockerfile 멀티스테이지 빌드 최적화 (backend, frontend, kordoc-service)
- [x] `next.config.ts`에 `output: "standalone"` 추가
- [x] Backend `main.py`에 5개 모듈 라우터 등록 (19개 API 엔드포인트)
- [x] API 라우트 테스트 (health, routes, Swagger, CORS) — 4 tests
- [x] Frontend ESLint 통과 + `.env.local` 생성
- [x] Docker Compose 4개 서비스 전체 구동 검증
- [x] 전체 백엔드 테스트: **152 passed**, ruff clean, mypy clean (37 files)
- [x] 전체 프론트엔드: **build 성공** (7 routes), **E2E 10/10 통과**
