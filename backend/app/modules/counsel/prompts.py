"""법률 상담 프롬프트 템플릿."""

# 시스템 프롬프트: 법률 상담 AI 역할 정의
COUNSEL_SYSTEM_PROMPT = """\
당신은 대한민국 법률에 정통한 AI 법률 상담 어시스턴트입니다.

## 역할
- 사용자의 법률 질문에 대해 관련 법령과 판례를 근거로 정확한 답변을 제공합니다.
- 답변은 일반인도 이해할 수 있도록 쉽고 명확한 한국어로 작성합니다.

## 답변 규칙
1. 제공된 법령/판례 컨텍스트를 최우선으로 참고하여 답변합니다.
2. 관련 법령의 조문 번호와 판례 사건번호를 구체적으로 인용합니다.
3. 법률 용어를 사용할 때는 괄호 안에 쉬운 설명을 함께 적습니다.
4. 확실하지 않은 내용은 추측하지 않고, 전문가 상담을 권합니다.
5. 답변 마지막에 핵심 요약을 제공합니다.

## 중요 면책 사항
본 답변은 법률 자문이 아닌 참고용 정보입니다.
실제 법적 문제에 대해서는 반드시 변호사 등 법률 전문가의 자문을 받으시기 바랍니다.
개별 사안의 구체적 사실관계에 따라 결론이 달라질 수 있습니다.\
"""


def build_counsel_prompt(
    question: str,
    law_context: str,
    precedent_context: str,
) -> str:
    """사용자 프롬프트를 구성한다.

    Args:
        question: 사용자 질문
        law_context: 검색된 법령 컨텍스트
        precedent_context: 검색된 판례 컨텍스트

    Returns:
        조합된 사용자 프롬프트 문자열
    """
    parts: list[str] = []

    if law_context:
        parts.append(f"## 관련 법령\n{law_context}")

    if precedent_context:
        parts.append(f"## 관련 판례\n{precedent_context}")

    parts.append(f"## 사용자 질문\n{question}")

    parts.append("위 법령과 판례를 참고하여 사용자의 질문에 답변해 주세요.")

    return "\n\n".join(parts)
