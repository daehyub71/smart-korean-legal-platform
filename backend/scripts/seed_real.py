"""Qdrant 실제 데이터 적재 스크립트.

법제처 API를 통해 주요 법령과 판례를 Qdrant에 적재한다.

실행:
    cd backend
    source venv/bin/activate
    python -m scripts.seed_real
"""

import asyncio
import hashlib
import json
import re
import uuid
from pathlib import Path

from app.core.config import Settings
from app.core.embedding_client import EmbeddingClient
from app.core.mcp_client import MCPClient
from app.core.qdrant_service import VECTOR_SIZE, QdrantService

# 체크포인트 파일
CHECKPOINT_DIR = Path("scripts/.checkpoints")

# 주요 법령 검색 키워드 (범위를 넓혀서 다양한 법령 수집)
LAW_KEYWORDS = [
    "민법", "형법", "상법", "헌법", "행정",
    "근로기준법", "노동", "임대차", "개인정보", "전자상거래",
    "저작권", "특허", "도로교통", "환경", "교육",
    "건축", "의료", "금융", "통신", "소비자",
    "세법", "관세", "식품", "주택", "보험",
    "전자금융", "위치정보", "청소년", "아동",
]

# 주요 판례 검색 키워드
PRECEDENT_KEYWORDS = [
    "손해배상", "임대차", "해고", "사기", "명예훼손",
    "이혼", "상속", "교통사고", "의료과실", "계약해제",
    "보증금", "퇴직금", "저작권", "개인정보", "전자상거래",
    "부당해고", "채무불이행", "불법행위", "근로계약", "부동산",
]


def load_checkpoint(name: str) -> dict:
    """체크포인트를 로드한다."""
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    path = CHECKPOINT_DIR / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text())
    return {"processed_ids": [], "stats": {"total": 0, "success": 0, "error": 0}}


def save_checkpoint(name: str, data: dict) -> None:
    """체크포인트를 저장한다."""
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    path = CHECKPOINT_DIR / f"{name}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def parse_law_ids(text: str) -> list[dict[str, str]]:
    """검색 결과 텍스트에서 법령ID와 MST를 추출한다."""
    laws = []
    # 패턴: 법령명, 법령ID, MST 추출
    blocks = re.split(r'\n\d+\.\s+', text)
    for block in blocks:
        name_match = re.match(r'(.+?)(?:\n|$)', block.strip())
        id_match = re.search(r'법령ID:\s*(\d+)', block)
        mst_match = re.search(r'MST:\s*(\d+)', block)
        type_match = re.search(r'구분:\s*(\S+)', block)

        if name_match and id_match:
            laws.append({
                "name": name_match.group(1).strip(),
                "law_id": id_match.group(1),
                "mst": mst_match.group(1) if mst_match else "",
                "type": type_match.group(1) if type_match else "",
            })
    return laws


def split_articles(text: str, law_name: str) -> list[dict[str, str]]:
    """법령 전문 텍스트를 조문 단위로 분할한다."""
    articles = []
    # "제N조" 패턴으로 분할
    parts = re.split(r'(제\d+조(?:의\d+)?)\s*', text)

    i = 1
    while i < len(parts) - 1:
        article_no = parts[i]
        content = parts[i + 1].strip()
        if content and len(content) > 10:
            # 첫 줄을 제목으로 추출
            lines = content.split('\n')
            title = lines[0].strip() if lines else ""
            full_content = '\n'.join(lines).strip()

            articles.append({
                "law_name": law_name,
                "article": article_no,
                "title": title,
                "content": full_content[:2000],  # 최대 2000자
            })
        i += 2

    return articles


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 200) -> list[str]:
    """텍스트를 청크로 분할한다."""
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap
    return chunks


async def seed_laws(mcp: MCPClient, emb: EmbeddingClient, qdrant: QdrantService) -> None:
    """법령 데이터를 적재한다."""
    print("=" * 60)
    print("법령 데이터 적재 시작")
    print("=" * 60)

    cp = load_checkpoint("laws_real")
    processed_ids = set(cp["processed_ids"])
    stats = cp["stats"]

    await qdrant.create_collection("laws", VECTOR_SIZE)

    # 1. 법령 목록 수집
    all_laws: dict[str, dict] = {}  # law_id -> info (중복 제거)
    for kw in LAW_KEYWORDS:
        try:
            result = await mcp.search_law(kw, display=20)
            for r in result:
                text = r.get("text", "") if isinstance(r, dict) else str(r)
                parsed = parse_law_ids(text)
                for law in parsed:
                    if law["law_id"] not in all_laws:
                        all_laws[law["law_id"]] = law
            print(f"  [{kw}] 검색 완료 → 누적 {len(all_laws)}건")
            await asyncio.sleep(1.0)  # MCP rate limit 방지
        except Exception as e:
            print(f"  [{kw}] 검색 실패: {e}")

    print(f"\n총 {len(all_laws)}개 법령 발견, {len(processed_ids)}건 이미 처리됨")

    # 2. 각 법령 전문 조회 → 조문 분할 → 임베딩 → 적재
    batch_texts: list[str] = []
    batch_payloads: list[dict] = []
    batch_size = 10  # 임베딩 배치 크기

    for law_id, law_info in all_laws.items():
        if law_id in processed_ids:
            continue

        try:
            # rate limit 방지
            await asyncio.sleep(1.5)

            # 법령 전문 조회 (429 시 재시도)
            for retry in range(3):
                try:
                    result = await mcp.call_tool("get_law_text", {"lawId": law_id})
                    break
                except Exception as retry_err:
                    err_str = str(type(retry_err).__name__) + str(retry_err)
                    retryable = any(k in err_str for k in ["429", "Timeout", "Connect", "Read"])
                    if retryable and retry < 2:
                        print(f"      재시도 {retry+1}/3 ({(retry+1)*10}초 대기)...")
                        await asyncio.sleep((retry + 1) * 10)
                    else:
                        raise retry_err
            content = result.get("content", [])
            if not content:
                continue

            full_text = content[0].get("text", "") if isinstance(content[0], dict) else str(content[0])
            if not full_text or "찾을 수 없습니다" in full_text:
                continue

            # 조문 분할
            articles = split_articles(full_text, law_info["name"])
            items: list[tuple[str, dict]] = []
            if not articles:
                # 조문 분할 실패 시 청크 분할
                chunks = chunk_text(full_text, 800, 200)
                for i, chunk in enumerate(chunks):
                    t = f"{law_info['name']}. {chunk}"
                    items.append((t, {
                        "law_name": law_info["name"],
                        "law_id": law_id,
                        "article": f"chunk_{i}",
                        "title": "",
                        "content": chunk,
                        "text": t,
                    }))
            else:
                for art in articles:
                    t = f"{art['law_name']} {art['article']} {art['title']}. {art['content']}"
                    items.append((t, {
                        "law_name": art["law_name"],
                        "law_id": law_id,
                        "article": art["article"],
                        "title": art["title"],
                        "content": art["content"],
                        "text": t,
                    }))

            # 5건씩 배치 임베딩 + 적재 (대형 법령 대응)
            law_count = 0
            for i in range(0, len(items), 5):
                mini_batch = items[i:i + 5]
                mini_texts = [t for t, _ in mini_batch]
                mini_payloads = [p for _, p in mini_batch]
                try:
                    vectors = await emb.embed_batch(mini_texts, query=False)
                    points = [
                        {"id": str(uuid.uuid4()), "vector": v, "payload": p}
                        for v, p in zip(vectors, mini_payloads)
                    ]
                    await qdrant.upsert("laws", points)
                    law_count += len(points)
                    stats["success"] += len(points)
                except Exception as emb_err:
                    print(f"      임베딩 실패 (batch {i//5}): {emb_err}")
                    stats["error"] += len(mini_texts)

            if law_count > 0:
                print(f"    {law_info['name']}: {law_count}건 적재 (누적 {stats['success']}건)")

            processed_ids.add(law_id)
            stats["total"] += 1
            await asyncio.sleep(0.3)

        except Exception as e:
            import traceback
            err_msg = str(e)[:200] if str(e) else type(e).__name__
            print(f"    {law_info['name']} 실패: {err_msg}")
            traceback.print_exc()
            stats["error"] += 1

        # 주기적 체크포인트 저장
        if stats["total"] % 10 == 0:
            cp["processed_ids"] = list(processed_ids)
            cp["stats"] = stats
            save_checkpoint("laws_real", cp)

    # 최종 체크포인트
    cp["processed_ids"] = list(processed_ids)
    cp["stats"] = stats
    save_checkpoint("laws_real", cp)

    print(f"\n법령 적재 완료: {stats['total']}개 법령, {stats['success']}건 조문, {stats['error']}건 오류")


async def seed_precedents(mcp: MCPClient, emb: EmbeddingClient, qdrant: QdrantService) -> None:
    """판례 데이터를 적재한다."""
    print("\n" + "=" * 60)
    print("판례 데이터 적재 시작")
    print("=" * 60)

    cp = load_checkpoint("precedents_real")
    processed_ids = set(cp["processed_ids"])
    stats = cp["stats"]

    await qdrant.create_collection("precedents", VECTOR_SIZE)

    # 1. 판례 목록 수집
    all_precedents: list[dict] = []
    for kw in PRECEDENT_KEYWORDS:
        try:
            result = await mcp.search_precedents(kw, display=20)
            for r in result:
                text = r.get("text", "") if isinstance(r, dict) else str(r)
                # 판례 정보 파싱
                case_id_match = re.search(r'\[(\d+)\]', text)
                case_no_match = re.search(r'사건번호:\s*(\S+)', text)
                court_match = re.search(r'법원:\s*(\S+)', text)
                date_match = re.search(r'선고일:\s*([\d.]+)', text)

                if case_id_match:
                    pid = case_id_match.group(1)
                    if pid not in processed_ids:
                        all_precedents.append({
                            "precedent_id": pid,
                            "case_no": case_no_match.group(1) if case_no_match else "",
                            "court": court_match.group(1) if court_match else "",
                            "date": date_match.group(1) if date_match else "",
                            "summary_text": text[:500],
                        })
            print(f"  [{kw}] 검색 완료 → 누적 {len(all_precedents)}건")
            await asyncio.sleep(0.3)
        except Exception as e:
            print(f"  [{kw}] 검색 실패: {e}")

    # 중복 제거
    seen = set()
    unique = []
    for p in all_precedents:
        if p["precedent_id"] not in seen:
            seen.add(p["precedent_id"])
            unique.append(p)
    all_precedents = unique

    print(f"\n총 {len(all_precedents)}건 판례 발견")

    # 2. 판례 임베딩 + 적재 (요약 텍스트 기반)
    batch_texts: list[str] = []
    batch_payloads: list[dict] = []
    batch_size = 10

    for prec in all_precedents:
        text = prec["summary_text"]
        batch_texts.append(text)
        batch_payloads.append({
            "case_id": prec["precedent_id"],
            "case_no": prec["case_no"],
            "court": prec["court"],
            "date": prec["date"],
            "case_type": "민사",  # 기본값
            "case_name": text.split(']')[1].split('\n')[0].strip() if ']' in text else "",
            "summary": text,
            "text": text,
        })

        if len(batch_texts) >= batch_size:
            try:
                vectors = await emb.embed_batch(batch_texts, query=False)
                points = [
                    {"id": str(uuid.uuid4()), "vector": v, "payload": p}
                    for v, p in zip(vectors, batch_payloads)
                ]
                await qdrant.upsert("precedents", points)
                stats["success"] += len(points)
                processed_ids.update(p["case_id"] for p in batch_payloads)
                print(f"    배치 적재: {len(points)}건 (누적 {stats['success']}건)")
            except Exception as e:
                print(f"    배치 적재 실패: {e}")
                stats["error"] += len(batch_texts)
            batch_texts = []
            batch_payloads = []
            await asyncio.sleep(0.5)

    # 남은 배치
    if batch_texts:
        try:
            vectors = await emb.embed_batch(batch_texts, query=False)
            points = [
                {"id": str(uuid.uuid4()), "vector": v, "payload": p}
                for v, p in zip(vectors, batch_payloads)
            ]
            await qdrant.upsert("precedents", points)
            stats["success"] += len(points)
        except Exception as e:
            print(f"    마지막 배치 실패: {e}")
            stats["error"] += len(batch_texts)

    stats["total"] = len(all_precedents)
    cp["processed_ids"] = list(processed_ids)
    cp["stats"] = stats
    save_checkpoint("precedents_real", cp)

    print(f"\n판례 적재 완료: {stats['success']}건 성공, {stats['error']}건 오류")


async def main() -> None:
    """메인 실행."""
    settings = Settings(_env_file="../.env")
    mcp = MCPClient(settings)
    emb = EmbeddingClient(settings)
    qdrant = QdrantService(settings)

    try:
        await seed_laws(mcp, emb, qdrant)
        await seed_precedents(mcp, emb, qdrant)

        # 검색 테스트
        print("\n" + "=" * 60)
        print("검색 품질 테스트")
        print("=" * 60)
        for q in ["보증금 돌려받기", "해고 당했어요", "개인정보 유출", "교통사고 합의금"]:
            qv = await emb.embed(q, query=True)
            law_results = await qdrant.search("laws", qv, limit=3)
            prec_results = await qdrant.search("precedents", qv, limit=2)
            print(f'\n"{q}":')
            for r in law_results:
                print(f"  [법령] {r.score:.3f} | {r.payload.get('law_name', '')} {r.payload.get('article', '')}")
            for r in prec_results:
                print(f"  [판례] {r.score:.3f} | {r.payload.get('case_name', '')[:50]}")
    finally:
        await mcp.close()
        await emb.close()
        await qdrant.close()

    print("\n=== 전체 적재 완료 ===")


if __name__ == "__main__":
    asyncio.run(main())
