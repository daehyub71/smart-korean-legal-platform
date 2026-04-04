"""Claude API 래퍼 (동기 응답 + 스트리밍)."""

from collections.abc import AsyncIterator

import anthropic
from anthropic.types import MessageParam, TextBlock

from app.core.config import Settings


class LLMClient:
    """Claude API 래퍼.

    동기 응답과 SSE 스트리밍을 지원한다.
    """

    def __init__(self, settings: Settings) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self._model = "claude-sonnet-4-20250514"

    async def generate(
        self,
        prompt: str,
        context: list[dict[str, str]] | None = None,
        system: str = "",
        max_tokens: int = 4096,
    ) -> str:
        """동기 응답 생성.

        Args:
            prompt: 사용자 프롬프트
            context: 추가 컨텍스트 메시지 목록
            system: 시스템 프롬프트
            max_tokens: 최대 토큰 수

        Returns:
            생성된 텍스트
        """
        messages = self._build_messages(prompt, context)

        response = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
        )

        # 첫 번째 TextBlock에서 텍스트 추출
        for block in response.content:
            if isinstance(block, TextBlock):
                return block.text
        return ""

    async def stream(
        self,
        prompt: str,
        context: list[dict[str, str]] | None = None,
        system: str = "",
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """SSE 스트리밍 응답 생성.

        Args:
            prompt: 사용자 프롬프트
            context: 추가 컨텍스트 메시지 목록
            system: 시스템 프롬프트
            max_tokens: 최대 토큰 수

        Yields:
            텍스트 청크
        """
        messages = self._build_messages(prompt, context)

        async with self._client.messages.stream(
            model=self._model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text

    def _build_messages(
        self,
        prompt: str,
        context: list[dict[str, str]] | None = None,
    ) -> list[MessageParam]:
        """메시지 목록을 구성한다."""
        messages: list[MessageParam] = []

        if context:
            for msg in context:
                role = msg.get("role", "user")
                if role == "assistant":
                    messages.append({"role": "assistant", "content": msg["content"]})
                else:
                    messages.append({"role": "user", "content": msg["content"]})

        messages.append({"role": "user", "content": prompt})
        return messages
