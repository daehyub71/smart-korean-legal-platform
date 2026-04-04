"""문서 유형 템플릿 및 프롬프트 관리."""

from dataclasses import dataclass


@dataclass
class DocTemplate:
    """문서 유형 템플릿."""

    id: str
    name: str
    description: str
    prompt_template: str
    structure_guide: str


# 지원 문서 유형 목록
DOC_TYPES: list[DocTemplate] = [
    DocTemplate(
        id="content_cert",
        name="내용증명",
        description="상대방에게 특정 사실이나 의사를 통지하는 공식 문서",
        prompt_template="""\
다음 상황에 맞는 내용증명을 작성해 주세요.

## 상황
{situation}

## 관련 법령
{law_context}

위 법령을 근거로 법적 효력이 있는 내용증명을 마크다운 형식으로 작성해 주세요.\
""",
        structure_guide="""\
# 내용증명 구조
1. 발신인 정보 (성명, 주소, 연락처)
2. 수신인 정보 (성명, 주소)
3. 제목
4. 본문 (사실관계, 법적 근거, 요구사항)
5. 발신일자
6. 발신인 서명\
""",
    ),
    DocTemplate(
        id="complaint",
        name="고소장",
        description="범죄 사실을 수사기관에 신고하여 처벌을 구하는 문서",
        prompt_template="""\
다음 상황에 맞는 고소장을 작성해 주세요.

## 상황
{situation}

## 관련 법령
{law_context}

위 법령을 근거로 적법한 고소장을 마크다운 형식으로 작성해 주세요.\
""",
        structure_guide="""\
# 고소장 구조
1. 고소인 정보 (성명, 주민등록번호, 주소, 연락처)
2. 피고소인 정보 (성명, 주소, 연락처)
3. 고소 취지
4. 범죄 사실 (일시, 장소, 행위)
5. 관련 법조항
6. 증거 자료 목록
7. 결론 (처벌 요청)
8. 날짜 및 고소인 서명\
""",
    ),
    DocTemplate(
        id="objection",
        name="이의신청서",
        description="행정처분이나 결정에 대해 이의를 제기하는 문서",
        prompt_template="""\
다음 상황에 맞는 이의신청서를 작성해 주세요.

## 상황
{situation}

## 관련 법령
{law_context}

위 법령을 근거로 법적으로 유효한 이의신청서를 마크다운 형식으로 작성해 주세요.\
""",
        structure_guide="""\
# 이의신청서 구조
1. 신청인 정보 (성명, 주소, 연락처)
2. 처분청 정보
3. 원처분 내용 (처분일자, 처분번호, 처분내용)
4. 이의신청 취지
5. 이의신청 이유 (사실관계, 법적 근거)
6. 첨부 서류 목록
7. 날짜 및 신청인 서명\
""",
    ),
    DocTemplate(
        id="petition",
        name="진정서",
        description="부당한 처우나 권리 침해에 대해 관계 기관에 호소하는 문서",
        prompt_template="""\
다음 상황에 맞는 진정서를 작성해 주세요.

## 상황
{situation}

## 관련 법령
{law_context}

위 법령을 근거로 적절한 진정서를 마크다운 형식으로 작성해 주세요.\
""",
        structure_guide="""\
# 진정서 구조
1. 진정인 정보 (성명, 주소, 연락처)
2. 피진정인 정보
3. 진정 제목
4. 진정 취지
5. 진정 원인 사실 (일시, 장소, 경위)
6. 관련 법적 근거
7. 요구 사항
8. 첨부 서류 목록
9. 날짜 및 진정인 서명\
""",
    ),
    DocTemplate(
        id="appeal",
        name="탄원서",
        description="재판 등에서 선처를 구하거나 사정을 호소하는 문서",
        prompt_template="""\
다음 상황에 맞는 탄원서를 작성해 주세요.

## 상황
{situation}

## 관련 법령
{law_context}

위 법령을 참고하여 진심이 담긴 탄원서를 마크다운 형식으로 작성해 주세요.\
""",
        structure_guide="""\
# 탄원서 구조
1. 탄원인 정보 (성명, 피고인과의 관계)
2. 사건번호 및 피고인 정보
3. 탄원 제목
4. 탄원 취지 (선처 요청)
5. 탄원 이유 (구체적 사유, 피고인의 반성, 피해 회복 등)
6. 결론
7. 날짜 및 탄원인 서명\
""",
    ),
    DocTemplate(
        id="contract_review",
        name="계약서 검토 의견서",
        description="계약서의 법적 쟁점과 위험 요소를 분석하는 의견서",
        prompt_template="""\
다음 상황/계약 내용에 대한 법적 검토 의견서를 작성해 주세요.

## 상황/계약 내용
{situation}

## 관련 법령
{law_context}

위 법령을 근거로 계약서의 법적 쟁점과 위험 요소를 분석한 검토 의견서를 마크다운 형식으로 작성해 주세요.\
""",
        structure_guide="""\
# 계약서 검토 의견서 구조
1. 계약 개요 (계약 유형, 당사자, 주요 조건)
2. 검토 범위
3. 주요 조항별 검토 의견
4. 법적 위험 요소 분석
5. 관련 법령 및 판례
6. 수정 권고사항
7. 종합 의견
8. 날짜 및 검토자 정보\
""",
    ),
]

# 빠른 조회를 위한 딕셔너리
_DOC_TYPE_MAP: dict[str, DocTemplate] = {t.id: t for t in DOC_TYPES}


def get_doc_template(doc_type_id: str) -> DocTemplate | None:
    """문서 유형 ID로 템플릿을 조회한다.

    Args:
        doc_type_id: 문서 유형 ID

    Returns:
        해당 템플릿, 없으면 None
    """
    return _DOC_TYPE_MAP.get(doc_type_id)


def get_doc_prompt(doc_type: str, situation: str, law_context: str) -> str:
    """문서 생성용 프롬프트를 구성한다.

    Args:
        doc_type: 문서 유형 ID
        situation: 사용자 상황 설명
        law_context: 관련 법령 컨텍스트

    Returns:
        완성된 프롬프트 문자열

    Raises:
        ValueError: 지원하지 않는 문서 유형인 경우
    """
    template = _DOC_TYPE_MAP.get(doc_type)
    if not template:
        raise ValueError(f"지원하지 않는 문서 유형입니다: {doc_type}")

    return template.prompt_template.format(
        situation=situation,
        law_context=law_context or "관련 법령 정보 없음",
    )
