"""Qdrant 벡터DB 초기 데이터 적재 스크립트.

법제처 API 키 승인 후 실행:
    cd backend
    source venv/bin/activate
    python -m scripts.seed_qdrant --collection laws --limit 100
    python -m scripts.seed_qdrant --collection precedents --limit 100
    python -m scripts.seed_qdrant --collection all
"""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from app.core.config import Settings
from app.core.embedding_client import EmbeddingClient
from app.core.mcp_client import MCPClient
from app.core.qdrant_service import VECTOR_SIZE, QdrantService

# 체크포인트 파일 경로
CHECKPOINT_DIR = Path("scripts/.checkpoints")


def get_checkpoint_path(collection: str) -> Path:
    """체크포인트 파일 경로 반환."""
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    return CHECKPOINT_DIR / f"{collection}_checkpoint.json"


def load_checkpoint(collection: str) -> set[str]:
    """이미 처리된 ID 목록을 로드한다."""
    path = get_checkpoint_path(collection)
    if path.exists():
        data = json.loads(path.read_text())
        return set(data.get("processed_ids", []))
    return set()


def save_checkpoint(collection: str, processed_ids: set[str]) -> None:
    """처리된 ID 목록을 저장한다."""
    path = get_checkpoint_path(collection)
    path.write_text(json.dumps({"processed_ids": list(processed_ids)}, ensure_ascii=False))


def text_to_id(text: str) -> str:
    """텍스트를 해시 기반 ID로 변환한다."""
    return hashlib.md5(text.encode()).hexdigest()


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """텍스트를 청크로 분할한다.

    Args:
        text: 분할할 텍스트
        chunk_size: 청크 크기 (문자 수)
        overlap: 오버랩 크기

    Returns:
        청크 리스트
    """
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap

    return chunks


async def seed_laws(
    mcp: MCPClient,
    embedding: EmbeddingClient,
    qdrant: QdrantService,
    limit: int = 0,
) -> None:
    """법령 데이터를 Qdrant에 적재한다.

    Args:
        mcp: MCP 클라이언트
        embedding: 임베딩 클라이언트
        qdrant: Qdrant 서비스
        limit: 최대 법령 수 (0=전체)
    """
    collection = "laws"
    await qdrant.create_collection(collection, VECTOR_SIZE)
    processed = load_checkpoint(collection)
    print(f"[laws] 체크포인트: {len(processed)}건 이미 처리됨")

    # 주요 법률 키워드로 검색하여 법령 목록 수집
    keywords = [
        "민법", "형법", "상법", "헌법", "행정", "노동", "세법", "환경",
        "교육", "건축", "의료", "금융", "통신", "개인정보", "소비자",
        "임대차", "저작권", "특허", "도로교통", "식품위생",
    ]

    law_ids: list[dict[str, str]] = []
    for kw in keywords:
        try:
            results = await mcp.search_law(kw, display=20)
            for r in results:
                if isinstance(r, dict) and "text" in r:
                    # 텍스트에서 법령 ID 추출 (MCP 응답 파싱)
                    text = r["text"]
                    # 법령 ID가 포함된 라인 파싱
                    for line in text.split("\n"):
                        if "lawId" in line or "MST" in line:
                            law_ids.append({"keyword": kw, "raw": line})
            print(f"  [{kw}] 검색 완료")
        except Exception as e:
            print(f"  [{kw}] 검색 실패: {e}")

        if limit and len(law_ids) >= limit:
            break

    print(f"[laws] 총 {len(law_ids)}건 법령 발견")

    # TODO: 법제처 API 키 승인 후 구현 완성
    # 각 법령에 대해:
    # 1. get_law_text로 전문 조회
    # 2. 조문 단위 분할
    # 3. embedding-passage로 임베딩
    # 4. Qdrant upsert
    # 5. 체크포인트 저장

    print("[laws] ⚠️ 법제처 API 키 승인 후 실제 적재가 진행됩니다")
    save_checkpoint(collection, processed)


async def seed_precedents(
    mcp: MCPClient,
    embedding: EmbeddingClient,
    qdrant: QdrantService,
    limit: int = 0,
) -> None:
    """판례 데이터를 Qdrant에 적재한다."""
    collection = "precedents"
    await qdrant.create_collection(collection, VECTOR_SIZE)
    processed = load_checkpoint(collection)
    print(f"[precedents] 체크포인트: {len(processed)}건 이미 처리됨")

    # 주요 키워드로 판례 검색
    keywords = [
        "손해배상", "임대차", "해고", "사기", "명예훼손",
        "이혼", "상속", "교통사고", "의료과실", "계약해제",
    ]

    precedent_ids: list[dict[str, str]] = []
    for kw in keywords:
        try:
            results = await mcp.search_precedents(kw, display=20)
            for r in results:
                if isinstance(r, dict) and "text" in r:
                    precedent_ids.append({"keyword": kw, "raw": r["text"][:200]})
            print(f"  [{kw}] 검색 완료")
        except Exception as e:
            print(f"  [{kw}] 검색 실패: {e}")

        if limit and len(precedent_ids) >= limit:
            break

    print(f"[precedents] 총 {len(precedent_ids)}건 판례 발견")

    # TODO: 법제처 API 키 승인 후 구현 완성
    # 각 판례에 대해:
    # 1. get_precedent_text로 전문 조회
    # 2. 1000토큰 단위 청크 분할 (200토큰 오버랩)
    # 3. embedding-passage로 임베딩
    # 4. Qdrant upsert
    # 5. 체크포인트 저장

    print("[precedents] ⚠️ 법제처 API 키 승인 후 실제 적재가 진행됩니다")
    save_checkpoint(collection, processed)


async def main(collection: str, limit: int) -> None:
    """메인 실행 함수."""
    settings = Settings(_env_file="../.env")
    mcp = MCPClient(settings)
    embedding_client = EmbeddingClient(settings)
    qdrant = QdrantService(settings)

    try:
        if collection in ("laws", "all"):
            await seed_laws(mcp, embedding_client, qdrant, limit)
        if collection in ("precedents", "all"):
            await seed_precedents(mcp, embedding_client, qdrant, limit)
    finally:
        await mcp.close()
        await embedding_client.close()
        await qdrant.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Qdrant 벡터DB 초기 데이터 적재")
    parser.add_argument("--collection", choices=["laws", "precedents", "all"], default="all")
    parser.add_argument("--limit", type=int, default=0, help="최대 건수 (0=전체)")
    args = parser.parse_args()

    print(f"=== Qdrant Seed: collection={args.collection}, limit={args.limit} ===")
    asyncio.run(main(args.collection, args.limit))
    print("=== 완료 ===")
