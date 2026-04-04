"""LLM Client 테스트."""

from app.core.config import Settings
from app.core.llm_client import LLMClient


def test_llm_client_init() -> None:
    """LLM 클라이언트가 올바르게 초기화되는지 확인."""
    settings = Settings()
    client = LLMClient(settings)
    assert client._model == "claude-sonnet-4-20250514"


def test_build_messages() -> None:
    """메시지 빌더가 올바르게 동작하는지 확인."""
    settings = Settings()
    client = LLMClient(settings)

    # 컨텍스트 없이
    messages = client._build_messages("테스트 질문")
    assert len(messages) == 1
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "테스트 질문"

    # 컨텍스트 포함
    context = [
        {"role": "user", "content": "이전 질문"},
        {"role": "assistant", "content": "이전 답변"},
    ]
    messages = client._build_messages("새 질문", context)
    assert len(messages) == 3
    assert messages[0]["content"] == "이전 질문"
    assert messages[2]["content"] == "새 질문"
