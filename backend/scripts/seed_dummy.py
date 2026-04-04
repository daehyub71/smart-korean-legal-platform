"""Qdrant 더미 데이터 적재 스크립트.

법제처 API 키 없이 프론트-백엔드 통합 테스트용 더미 데이터를 적재한다.

실행:
    cd backend
    source venv/bin/activate
    python -m scripts.seed_dummy
"""

import asyncio
import uuid

from app.core.config import Settings
from app.core.embedding_client import EmbeddingClient
from app.core.qdrant_service import VECTOR_SIZE, QdrantService

# 더미 법령 데이터 (20건)
DUMMY_LAWS = [
    {"law_name": "주택임대차보호법", "article": "제3조", "title": "대항력", "content": "임차인이 주택의 인도와 주민등록을 마친 때에는 그 다음 날부터 제삼자에 대하여 효력이 생긴다. 임차주택의 양수인은 임대인의 지위를 승계한 것으로 본다."},
    {"law_name": "주택임대차보호법", "article": "제8조", "title": "보증금 중 일정액의 보호", "content": "임차인은 보증금 중 일정액을 다른 담보물권자보다 우선하여 변제받을 권리가 있다. 이 경우 임차인은 주택에 대한 경매신청의 등기 전에 대항요건을 갖추어야 한다."},
    {"law_name": "주택임대차보호법", "article": "제3조의2", "title": "보증금의 회수", "content": "임대차가 끝난 후에도 임차인이 보증금을 반환받을 때까지는 임대차관계가 존속하는 것으로 본다."},
    {"law_name": "민법", "article": "제750조", "title": "불법행위의 내용", "content": "고의 또는 과실로 인한 위법행위로 타인에게 손해를 가한 자는 그 손해를 배상할 책임이 있다."},
    {"law_name": "민법", "article": "제751조", "title": "재산 이외의 손해의 배상", "content": "타인의 신체, 자유 또는 명예를 해하거나 기타 정신상 고통을 가한 자는 재산 이외의 손해에 대하여도 배상할 책임이 있다."},
    {"law_name": "개인정보보호법", "article": "제15조", "title": "개인정보의 수집·이용", "content": "개인정보처리자는 정보주체의 동의를 받은 경우, 법률에 특별한 규정이 있는 경우 등에 개인정보를 수집할 수 있으며 그 수집 목적의 범위에서 이용할 수 있다."},
    {"law_name": "개인정보보호법", "article": "제17조", "title": "개인정보의 제공", "content": "개인정보처리자는 정보주체의 동의를 받은 경우 등에 개인정보를 제3자에게 제공할 수 있다."},
    {"law_name": "근로기준법", "article": "제26조", "title": "해고의 예고", "content": "사용자는 근로자를 해고하려면 적어도 30일 전에 예고를 하여야 하고, 30일 전에 예고를 하지 아니하였을 때에는 30일분 이상의 통상임금을 지급하여야 한다."},
    {"law_name": "근로기준법", "article": "제23조", "title": "해고 등의 제한", "content": "사용자는 근로자에게 정당한 이유 없이 해고, 휴직, 정직, 전직, 감봉, 그 밖의 징벌을 하지 못한다."},
    {"law_name": "전자상거래법", "article": "제17조", "title": "청약철회 등", "content": "소비자는 재화 등의 공급을 받은 날부터 7일 이내에 청약철회를 할 수 있다. 다만, 통신판매업자가 사실과 다르게 표시·광고한 경우에는 30일 이내에 철회할 수 있다."},
    {"law_name": "형법", "article": "제307조", "title": "명예훼손", "content": "공연히 사실을 적시하여 사람의 명예를 훼손한 자는 2년 이하의 징역이나 금고 또는 500만원 이하의 벌금에 처한다."},
    {"law_name": "형법", "article": "제347조", "title": "사기", "content": "사람을 기망하여 재물의 교부를 받거나 재산상의 이익을 취득한 자는 10년 이하의 징역 또는 2천만원 이하의 벌금에 처한다."},
    {"law_name": "도로교통법", "article": "제44조", "title": "술에 취한 상태에서의 운전 금지", "content": "누구든지 술에 취한 상태에서 자동차 등을 운전하여서는 아니 된다. 혈중알코올농도가 0.03% 이상인 경우 음주운전에 해당한다."},
    {"law_name": "저작권법", "article": "제2조", "title": "정의", "content": "저작물은 인간의 사상 또는 감정을 표현한 창작물을 말한다. 저작자는 저작물을 창작한 자를 말한다."},
    {"law_name": "위치정보법", "article": "제15조", "title": "위치정보의 수집 등의 금지", "content": "누구든지 개인 또는 소유자의 동의를 받지 아니하고 당해 개인 또는 이동성이 있는 물건의 위치정보를 수집·이용 또는 제공하여서는 아니 된다."},
    {"law_name": "정보통신망법", "article": "제44조의7", "title": "불법정보의 유통금지", "content": "누구든지 정보통신망을 통하여 음란한 부호·문언·음향·화상 또는 영상을 배포·판매·임대하거나 공공연하게 전시하여서는 아니 된다."},
    {"law_name": "소비자기본법", "article": "제4조", "title": "소비자의 기본적 권리", "content": "소비자는 물품 또는 용역으로 인한 생명·신체 또는 재산에 대한 위해로부터 보호받을 권리가 있다."},
    {"law_name": "전자금융거래법", "article": "제9조", "title": "금융회사의 책임", "content": "금융회사 또는 전자금융업자는 접근매체의 위조나 변조로 발생한 사고에 대하여 이용자에게 손해를 배상할 책임이 있다."},
    {"law_name": "민사소송법", "article": "제56조", "title": "소송능력", "content": "소송능력이란 소송에서 유효한 소송행위를 할 수 있는 능력을 말한다."},
    {"law_name": "상법", "article": "제57조", "title": "상인의 의무", "content": "상인은 영업에 관한 중요한 서류를 10년간 보존하여야 한다."},
]

# 더미 판례 데이터 (10건)
DUMMY_PRECEDENTS = [
    {"case_id": "2020다12345", "court": "대법원", "date": "2020-06-15", "case_type": "민사", "case_name": "임대차보증금반환 청구", "summary": "임대차 계약이 종료된 후 임차인이 보증금 반환을 청구한 사건. 대법원은 임차인의 대항력이 인정되어 보증금 전액을 반환하라고 판결하였다."},
    {"case_id": "2019다56789", "court": "대법원", "date": "2019-03-22", "case_type": "민사", "case_name": "손해배상(기) 청구", "summary": "교통사고로 인한 손해배상 청구 사건. 과실비율 70:30으로 인정하여 가해자에게 7천만원의 배상을 명하였다."},
    {"case_id": "2021나34567", "court": "서울고등법원", "date": "2021-09-10", "case_type": "민사", "case_name": "부당해고 구제 재심판정 취소", "summary": "정당한 이유 없이 해고된 근로자가 부당해고 구제를 신청한 사건. 법원은 해고의 정당성이 인정되지 않는다고 판단하여 근로자 복직을 명하였다."},
    {"case_id": "2022고단1234", "court": "서울중앙지방법원", "date": "2022-01-20", "case_type": "형사", "case_name": "사기 피고사건", "summary": "인터넷 쇼핑몰에서 물건을 판매하겠다고 속여 대금을 편취한 사건. 피고인에게 징역 1년 6월을 선고하였다."},
    {"case_id": "2021가합5678", "court": "서울중앙지방법원", "date": "2021-05-30", "case_type": "민사", "case_name": "개인정보 유출 손해배상", "summary": "대규모 개인정보 유출 사고에 대한 집단 손해배상 청구. 1인당 10만원의 위자료를 인정하였다."},
    {"case_id": "2020나78901", "court": "서울고등법원", "date": "2020-11-05", "case_type": "민사", "case_name": "전자상거래 청약철회", "summary": "온라인 구매 후 7일 이내 청약철회를 거부한 판매자에 대한 소송. 소비자의 철회권을 인정하여 대금 환불을 명하였다."},
    {"case_id": "2023고합234", "court": "수원지방법원", "date": "2023-02-14", "case_type": "형사", "case_name": "명예훼손 피고사건", "summary": "SNS에서 허위 사실을 유포하여 타인의 명예를 훼손한 사건. 벌금 300만원을 선고하였다."},
    {"case_id": "2022나45678", "court": "대전고등법원", "date": "2022-07-20", "case_type": "민사", "case_name": "저작권 침해 금지 및 손해배상", "summary": "무단으로 저작물을 복제·배포한 사건. 침해 금지 및 5천만원의 손해배상을 명하였다."},
    {"case_id": "2021가단9012", "court": "인천지방법원", "date": "2021-12-01", "case_type": "민사", "case_name": "계약금 반환 청구", "summary": "매매계약 해제 후 계약금 반환을 청구한 사건. 매도인의 채무불이행을 인정하여 계약금 배액 반환을 명하였다."},
    {"case_id": "2023나56789", "court": "부산고등법원", "date": "2023-04-18", "case_type": "민사", "case_name": "임금 체불 청구", "summary": "2년간 임금이 체불된 근로자의 청구. 미지급 임금 전액과 지연이자를 지급하라고 판결하였다."},
]


async def main() -> None:
    """더미 데이터를 Qdrant에 적재한다."""
    settings = Settings(_env_file="../.env")
    qdrant = QdrantService(settings)
    emb = EmbeddingClient(settings)

    # 1. 법령 컬렉션
    print("=== laws 컬렉션 생성 및 적재 ===")
    await qdrant.create_collection("laws", VECTOR_SIZE)

    law_texts = [
        f"{d['law_name']} {d['article']} {d['title']}. {d['content']}" for d in DUMMY_LAWS
    ]
    law_vectors = await emb.embed_batch(law_texts, query=False)
    law_points = [
        {
            "id": str(uuid.uuid4()),
            "vector": v,
            "payload": {
                "law_name": d["law_name"],
                "article": d["article"],
                "title": d["title"],
                "content": d["content"],
                "text": f"{d['law_name']} {d['article']} {d['title']}. {d['content']}",
            },
        }
        for d, v in zip(DUMMY_LAWS, law_vectors)
    ]
    await qdrant.upsert("laws", law_points)
    print(f"  법령 {len(law_points)}건 적재 완료")

    # 2. 판례 컬렉션
    print("=== precedents 컬렉션 생성 및 적재 ===")
    await qdrant.create_collection("precedents", VECTOR_SIZE)

    prec_texts = [
        f"{d['case_name']}. {d['summary']}" for d in DUMMY_PRECEDENTS
    ]
    prec_vectors = await emb.embed_batch(prec_texts, query=False)
    prec_points = [
        {
            "id": str(uuid.uuid4()),
            "vector": v,
            "payload": {
                "case_id": d["case_id"],
                "court": d["court"],
                "date": d["date"],
                "case_type": d["case_type"],
                "case_name": d["case_name"],
                "summary": d["summary"],
                "text": f"{d['case_name']}. {d['summary']}",
            },
        }
        for d, v in zip(DUMMY_PRECEDENTS, prec_vectors)
    ]
    await qdrant.upsert("precedents", prec_points)
    print(f"  판례 {len(prec_points)}건 적재 완료")

    # 3. 검색 테스트
    print("\n=== 검색 테스트 ===")
    for q in ["보증금 반환", "해고 당했어요", "개인정보 유출"]:
        qv = await emb.embed(q, query=True)
        law_results = await qdrant.search("laws", qv, limit=2)
        prec_results = await qdrant.search("precedents", qv, limit=2)
        print(f'\n"{q}":')
        for r in law_results:
            print(f"  [법령] {r.score:.3f} | {r.payload.get('law_name', '')} {r.payload.get('article', '')}")
        for r in prec_results:
            print(f"  [판례] {r.score:.3f} | {r.payload.get('case_name', '')}")

    await emb.close()
    await qdrant.close()
    print("\n=== 더미 데이터 적재 완료 ===")


if __name__ == "__main__":
    asyncio.run(main())
