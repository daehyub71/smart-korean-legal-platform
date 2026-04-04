# TASK.md — Smart Korean Legal Platform

> 최종 수정: 2026-04-01
> 참조: [SPEC.md](SPEC.md) | [PLAN.md](PLAN.md)

---

## Phase 0 — 프로젝트 초기화 + Core Layer

### 0-1. 모노레포 초기화
- [ ] Git 저장소 초기화 + `.gitignore` 작성
- [ ] CLAUDE.md 작성 (프로젝트별 가이드)
- [ ] `.env.example` 작성 (모든 환경변수 템플릿)
- [ ] 모노레포 디렉토리 구조 생성 (`backend/`, `frontend/`, `kordoc-service/`, `docs/`)

### 0-2. Backend 초기화
- [ ] `backend/` Python 프로젝트 설정 (venv, requirements.txt, requirements-dev.txt)
- [ ] FastAPI 앱 뼈대 (`main.py`, `dependencies.py`)
- [ ] `app/core/__init__.py` 패키지 구조
- [ ] `app/modules/` 5개 모듈 패키지 디렉토리 생성
- [ ] `tests/` 디렉토리 구조 + `conftest.py`
- [ ] `backend/Dockerfile` 작성
- [ ] ruff + mypy 설정 (`pyproject.toml`)

### 0-3. Frontend 초기화
- [ ] Next.js 15 프로젝트 생성 (App Router, TypeScript, Tailwind)
- [ ] shadcn/ui 설치 + 초기 설정
- [ ] 공통 레이아웃 (`layout.tsx` — 네비게이션, 푸터)
- [ ] `lib/api.ts` (백엔드 API 호출 래퍼 뼈대)
- [ ] `lib/stream.ts` (SSE 스트리밍 유틸 뼈대)
- [ ] `types/index.ts` (공통 타입 정의)
- [ ] `frontend/Dockerfile` 작성

### 0-4. kordoc 마이크로서비스 초기화
- [ ] `kordoc-service/` Node.js 프로젝트 생성 (Express.js, TypeScript)
- [ ] kordoc 패키지 설치
- [ ] `POST /parse` 엔드포인트 구현
- [ ] `POST /convert` 엔드포인트 구현
- [ ] `POST /compare` 엔드포인트 구현
- [ ] `GET /health` 엔드포인트 구현
- [ ] `kordoc-service/Dockerfile` 작성

### 0-5. Docker Compose (로컬 환경)
- [ ] `docker-compose.yml` 작성 (backend, frontend, qdrant, kordoc-service)
- [ ] 전체 스택 `docker-compose up` 동작 확인
- [ ] 각 서비스 헬스체크 확인 (backend:8000, frontend:3000, qdrant:6333, kordoc:4000)

### 0-6. Core Layer — Config
- [ ] `core/config.py` — pydantic-settings 기반 환경변수 관리
- [ ] 테스트: `tests/core/test_config.py`

### 0-7. Core Layer — MCP Client
- [ ] `core/mcp_client.py` — korean-law-mcp HTTP 클라이언트
- [ ] `call_tool()` 범용 메서드 (JSON-RPC over HTTP)
- [ ] `search_law()`, `search_precedents()` 래퍼
- [ ] `get_law_text()`, `get_precedent_text()` 래퍼
- [ ] `compare_old_new()`, `get_law_history()` 래퍼
- [ ] `chain_action_basis()`, `chain_amendment_track()` 래퍼
- [ ] `get_daily_to_legal()`, `search_ai_law()` 래퍼
- [ ] 테스트: `tests/core/test_mcp_client.py` (mock + 실제 엔드포인트 통합 테스트)

### 0-8. Core Layer — LLM Client
- [ ] `core/llm_client.py` — Claude API 래퍼
- [ ] `generate()` 동기 응답 메서드
- [ ] `stream()` SSE 스트리밍 메서드 (AsyncIterator)
- [ ] 프롬프트 템플릿 유틸
- [ ] 테스트: `tests/core/test_llm_client.py`

### 0-9. Core Layer — Qdrant Client
- [ ] `core/qdrant_client.py` — Qdrant 벡터 서비스
- [ ] `create_collection()` 컬렉션 생성 (4096차원, Solar Embedding)
- [ ] `upsert()` 벡터 삽입
- [ ] `search()` 유사도 검색
- [ ] `delete_collection()` 컬렉션 삭제
- [ ] 테스트: `tests/core/test_qdrant_client.py` (로컬 Qdrant Docker 필요)

### 0-10. Core Layer — Embedding Client
- [ ] `core/embedding_client.py` — Upstage Solar Embedding 래퍼
- [ ] `embed()` 단일 텍스트 임베딩
- [ ] `embed_batch()` 배치 임베딩
- [ ] 테스트: `tests/core/test_embedding_client.py`

### 0-11. Core Layer — Session
- [ ] `core/session.py` — UUID 기반 세션 관리
- [ ] SQLite 세션 저장/조회/만료
- [ ] FastAPI 미들웨어 연동
- [ ] 테스트: `tests/core/test_session.py`

### 0-12. Core Layer 통합 검증
- [ ] 모든 Core 테스트 통과: `pytest tests/core/ -v`
- [ ] ruff check 통과
- [ ] mypy 통과

> **Phase 0 완료 기준**: Docker Compose 구동, 4개 서비스 헬스체크 OK, Core Layer 테스트 전체 통과
> **Phase 0 완료 일시**: ____

---

## Phase 1 — 데이터 파이프라인 (Qdrant 사전 임베딩)

### 1-1. 임베딩 파이프라인 — 법령
- [ ] `scripts/seed_qdrant.py` 스크립트 뼈대
- [ ] MCP `search_all`로 전체 법령 목록 수집
- [ ] 법령별 `get_law_text`로 전문 조회
- [ ] 조문 단위 분할 (제N조 기준)
- [ ] Solar Embedding으로 임베딩
- [ ] Qdrant `laws` 컬렉션에 upsert
- [ ] checkpoint 기능 (중단 후 재시작 가능)
- [ ] 진행률 표시 (tqdm)
- [ ] 테스트: `tests/test_seed_laws.py` (소규모 법령으로 검증)

### 1-2. 임베딩 파이프라인 — 판례
- [ ] MCP `search_precedents`로 전체 판례 목록 수집
- [ ] 판례별 `get_precedent_text`로 전문 조회
- [ ] 청크 분할 (1000토큰, 200토큰 오버랩)
- [ ] Solar Embedding으로 임베딩
- [ ] Qdrant `precedents` 컬렉션에 upsert
- [ ] checkpoint 기능
- [ ] 테스트: `tests/test_seed_precedents.py`

### 1-3. 검색 품질 검증
- [ ] 법령 검색 테스트 (예: "임대차 보증금" → 주택임대차보호법 조문 반환 확인)
- [ ] 판례 검색 테스트 (예: "보증금 반환" → 관련 판례 반환 확인)
- [ ] 검색 정확도 수동 검증 (상위 10건 관련성 확인)

### 1-4. 데이터 적재 실행
- [ ] `laws` 컬렉션 전체 적재 실행
- [ ] `precedents` 컬렉션 전체 적재 실행
- [ ] 적재 완료 통계 기록 (건수, 소요 시간)

> **Phase 1 완료 기준**: 전체 법령/판례 Qdrant 적재 완료, 검색 테스트 통과
> **Phase 1 완료 일시**: ____

---

## Phase 2 — Module A~E 병렬 개발 (하네스 엔지니어링)

> 아래 5개 모듈은 **병렬 개발** — Core Layer 인터페이스만 사용, 모듈 간 의존 없음

### Module A — 법률 상담 (counsel/)

#### A-1. 백엔드
- [ ] `modules/counsel/schemas.py` — 요청/응답 Pydantic 모델
- [ ] `modules/counsel/prompts.py` — 법률 상담 전용 프롬프트 템플릿
- [ ] `modules/counsel/service.py` — 핵심 로직
  - [ ] 질문 → `get_daily_to_legal` 법률용어 변환
  - [ ] `search_ai_law` + `search_precedents` MCP 검색
  - [ ] Qdrant 유사도 검색 (법령 + 판례)
  - [ ] 검색 결과 컨텍스트로 Claude API 스트리밍 답변 생성
  - [ ] 출처 정보 구조화
- [ ] `modules/counsel/router.py` — API 라우터
  - [ ] `POST /api/counsel` (SSE 스트리밍)
  - [ ] `GET /api/counsel/history` (세션 기반)
- [ ] 테스트: `tests/modules/test_counsel.py`
  - [ ] 서비스 단위 테스트 (MCP/LLM mock)
  - [ ] API 통합 테스트 (SSE 스트리밍 검증)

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
- [ ] `modules/case_analyzer/schemas.py` — 판례 카드, 트렌드 모델
- [ ] `modules/case_analyzer/service.py` — 핵심 로직
  - [ ] 키워드/사건번호 검색 (`search_precedents`)
  - [ ] 판례 전문 조회 (`get_precedent_text`)
  - [ ] AI 요약 (`summarize_precedent`)
  - [ ] 키워드 추출 (`extract_precedent_keywords`)
  - [ ] 유사 판례 추천 (`find_similar_precedents` + Qdrant)
  - [ ] 조세심판원/헌재/행정심판 통합 검색
  - [ ] 연도별 트렌드 집계
- [ ] `modules/case_analyzer/router.py` — API 라우터
  - [ ] `GET /api/cases/search`
  - [ ] `GET /api/cases/{id}`
  - [ ] `GET /api/cases/{id}/similar`
  - [ ] `GET /api/cases/trends`
- [ ] 테스트: `tests/modules/test_case_analyzer.py`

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
- [ ] `modules/doc_generator/schemas.py` — 문서 유형, 요청/응답 모델
- [ ] `modules/doc_generator/templates.py` — 문서 유형별 프롬프트 + 구조 템플릿
  - [ ] 내용증명 템플릿
  - [ ] 고소장 템플릿
  - [ ] 이의신청서 템플릿
  - [ ] 진정서 템플릿
  - [ ] 탄원서 템플릿
  - [ ] 계약서 검토 의견서 템플릿
- [ ] `modules/doc_generator/service.py` — 핵심 로직
  - [ ] 문서 유형별 관련 법령 조회 (`chain_action_basis`)
  - [ ] 별표/서식 조회 (`get_annexes`)
  - [ ] Claude API로 초안 생성 (스트리밍)
  - [ ] kordoc 마이크로서비스 호출 (Markdown → HWPX 변환)
  - [ ] PDF 변환
  - [ ] 임시 파일 관리 (24h 만료)
- [ ] `modules/doc_generator/router.py` — API 라우터
  - [ ] `GET /api/docs/types`
  - [ ] `POST /api/docs/generate` (SSE 스트리밍)
  - [ ] `GET /api/docs/download/{id}` (format=hwp|pdf)
- [ ] 테스트: `tests/modules/test_doc_generator.py`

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
- [ ] `modules/reg_tracker/schemas.py` — 관심 법령, 변경 이력 모델
- [ ] `modules/reg_tracker/service.py` — 핵심 로직
  - [ ] 법령 등록 (법령명 → `suggest_law_names` 자동완성 → 법령 ID 매핑)
  - [ ] 변경 감지 (`get_law_history` 호출 → 마지막 체크 이후 변경 확인)
  - [ ] 신구대비 (`compare_old_new`)
  - [ ] 개정 추적 (`chain_amendment_track`)
  - [ ] AI 영향 분석 (Claude API)
  - [ ] 위임구조 트리 (`get_law_tree`)
  - [ ] 3단 비교 (`get_three_tier`)
- [ ] `modules/reg_tracker/scheduler.py` — 주기적 체크
  - [ ] APScheduler 설정 (로컬: 1일 1회)
  - [ ] `check_all_watched_laws()` 배치 함수
- [ ] `modules/reg_tracker/notifier.py` — 알림 발송
  - [ ] Gmail API 이메일 발송
  - [ ] Slack Webhook 발송
- [ ] `modules/reg_tracker/router.py` — API 라우터
  - [ ] `POST /api/tracker/watch`
  - [ ] `GET /api/tracker/list`
  - [ ] `DELETE /api/tracker/{id}`
  - [ ] `GET /api/tracker/{id}/history`
  - [ ] `GET /api/tracker/suggest?q=` (법령명 자동완성)
- [ ] 테스트: `tests/modules/test_reg_tracker.py`
  - [ ] 서비스 테스트 (변경 감지 로직)
  - [ ] 알림 테스트 (Gmail/Slack mock)
  - [ ] 스케줄러 테스트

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
- [ ] `modules/dev_checker/schemas.py` — 체크리스트, 법률 매핑 모델
- [ ] `modules/dev_checker/law_map.py` — 개발자 관련 주요 법률 매핑
  - [ ] 개인정보보호법
  - [ ] 정보통신망법
  - [ ] 전자상거래법
  - [ ] 저작권법
  - [ ] 위치정보법
  - [ ] 전자금융거래법
  - [ ] 기타 (키워드 → 법률 매핑 테이블)
- [ ] `modules/dev_checker/service.py` — 핵심 로직
  - [ ] 서비스 설명 → 키워드 추출 (Claude API)
  - [ ] 키워드 → 법률 매핑 (`law_map` + `search_ai_law`)
  - [ ] 법률별 핵심 조문 조회 (`get_law_text`)
  - [ ] 조문별 적용 여부 분석 (Claude API)
  - [ ] 위반 시 제재 정보 추출
  - [ ] 체크리스트 생성
- [ ] `modules/dev_checker/router.py` — API 라우터
  - [ ] `POST /api/dev-check/analyze` (SSE 스트리밍)
- [ ] 테스트: `tests/modules/test_dev_checker.py`

#### E-2. 프론트엔드
- [ ] `/dev-check` 페이지 레이아웃
- [ ] 서비스 설명 입력 (textarea + 예시 버튼)
- [ ] 분석 진행 표시 (SSE 스트리밍 — 발견된 법률 실시간 표시)
- [ ] 체크리스트 결과 뷰 (법률별 카드 + 체크박스)
- [ ] 결과 다운로드 (Markdown / PDF)

---

### Phase 2 공통
- [ ] 모든 모듈 단위 테스트 통과: `pytest tests/modules/ -v`
- [ ] ruff check 통과
- [ ] mypy 통과

> **Phase 2 완료 기준**: 5개 모듈 개별 단위/통합 테스트 전체 통과
> **Phase 2 완료 일시**: ____

---

## Phase 3 — Frontend 통합 + E2E 테스트

### 3-1. 공통 컴포넌트
- [ ] `StreamChat` — SSE 스트리밍 채팅 UI (Module A, C, E 공용)
- [ ] `LawCard` — 법령 정보 카드 (전 모듈 공용)
- [ ] `PrecedentCard` — 판례 요약 카드 (Module A, B 공용)
- [ ] `DiffViewer` — 신구대비 뷰어 (Module D)
- [ ] `TreeViewer` — 위임구조 트리 시각화 (Module D)
- [ ] `Disclaimer` — 면책 조항 배너 (전 모듈 공용)
- [ ] `SearchBar` — 공통 검색 바

### 3-2. 랜딩 페이지
- [ ] `/` 랜딩 페이지 — 기능 소개 + 5개 모듈 네비게이션 카드

### 3-3. 반응형 + 다크모드
- [ ] 모바일 반응형 레이아웃 확인
- [ ] 다크모드 지원 (shadcn/ui 테마)

### 3-4. 프론트-백엔드 통합 테스트
- [ ] 로컬 Docker Compose 전체 구동
- [ ] Module A: 법률 상담 질문 → 답변 수신 확인
- [ ] Module B: 판례 검색 → 결과 표시 확인
- [ ] Module C: 문서 생성 → 다운로드 확인
- [ ] Module D: 법령 등록 → 이력 조회 확인
- [ ] Module E: 서비스 분석 → 체크리스트 확인

### 3-5. Playwright E2E 테스트
- [ ] Playwright 설치 + 설정
- [ ] E2E: 법률 상담 시나리오 (질문 입력 → 스트리밍 응답 → 출처 확인)
- [ ] E2E: 판례 검색 시나리오 (검색 → 카드 클릭 → 상세 확인)
- [ ] E2E: 문서 생성 시나리오 (유형 선택 → 입력 → 미리보기 → 다운로드)
- [ ] E2E: 법령 추적 시나리오 (등록 → 리스트 확인 → 삭제)
- [ ] E2E: 개발 체크 시나리오 (입력 → 분석 → 체크리스트 확인)
- [ ] 모든 E2E 테스트 통과 확인

### 3-6. 성능 확인
- [ ] 법률 상담 응답 시간 < 10초 (스트리밍 첫 바이트)
- [ ] 판례 검색 결과 < 3초
- [ ] 문서 생성 < 15초

> **Phase 3 완료 기준**: 프론트엔드 5개 페이지 완성, E2E 테스트 전체 통과, 성능 목표 달성
> **Phase 3 완료 일시**: ____

---

## Phase 4 — 클라우드 배포

> **전제 조건**: Phase 3 로컬 E2E 테스트 전체 통과

### 4-1. Google Cloud 준비
- [ ] GCP 프로젝트 생성
- [ ] Artifact Registry 저장소 생성
- [ ] Secret Manager에 환경변수 등록
- [ ] Gmail API 사용 설정 + OAuth2 인증 토큰 발급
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
- [ ] GitHub Actions 워크플로우 작성
  - [ ] lint (ruff) + type check (mypy) + test (pytest)
  - [ ] Docker build + push to Artifact Registry
  - [ ] Cloud Run 배포
- [ ] Vercel auto-deploy 확인 (프론트엔드)

### 4-8. 클라우드 E2E 검증
- [ ] 전체 서비스 헬스체크
- [ ] Module A~E 핵심 시나리오 수동 테스트
- [ ] Cloud Scheduler 법령 변경 체크 동작 확인
- [ ] Gmail 알림 발송 테스트
- [ ] Slack 알림 발송 테스트

> **Phase 4 완료 기준**: 클라우드 전체 서비스 가동, 헬스체크 OK, E2E 수동 테스트 통과
> **Phase 4 완료 일시**: ____
