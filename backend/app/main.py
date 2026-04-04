from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.modules.case_analyzer.router import router as case_router
from app.modules.counsel.router import router as counsel_router
from app.modules.dev_checker.router import router as dev_checker_router
from app.modules.doc_generator.router import router as doc_router
from app.modules.reg_tracker.router import router as tracker_router

app = FastAPI(
    title="Smart Korean Legal Platform",
    description="한국 법령 MCP 기반 통합 법률 AI 플랫폼",
    version="0.1.0",
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 모듈 라우터 등록
app.include_router(counsel_router)
app.include_router(case_router)
app.include_router(doc_router)
app.include_router(tracker_router)
app.include_router(dev_checker_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    """헬스체크 엔드포인트."""
    return {"status": "ok"}
