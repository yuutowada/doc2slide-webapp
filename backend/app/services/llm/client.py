"""OpenAI / Anthropic LLMクライアント。"""

from __future__ import annotations

import os
from enum import Enum
from typing import Any

import anthropic
import openai
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)


class LLMProvider(str, Enum):
    """サポートするLLMプロバイダー。"""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"


_RETRYABLE_EXCEPTIONS = (
    openai.RateLimitError,
    openai.APIError,
    openai.APIConnectionError,
    openai.InternalServerError,
    anthropic.RateLimitError,
    anthropic.APIError,
    anthropic.APIConnectionError,
    anthropic.InternalServerError,
)


class LLMClient:
    """OpenAI または Anthropic API を利用する同期クライアント。

    環境変数 ``OPENAI_API_KEY`` / ``ANTHROPIC_API_KEY`` から API キーを、
    ``LLM_PROVIDER`` / ``OPENAI_MODEL`` / ``ANTHROPIC_MODEL`` からモデルを読み込む。
    """

    def __init__(
        self,
        provider: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self.provider = LLMProvider(provider or os.getenv("LLM_PROVIDER", "openai"))

        if self.provider == LLMProvider.OPENAI:
            self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o")
            self._api_key = api_key or os.getenv("OPENAI_API_KEY")
            self._client: openai.OpenAI | anthropic.Anthropic | None = (
                openai.OpenAI(api_key=self._api_key) if self._api_key else None
            )
        else:
            self.model = model or os.getenv(
                "ANTHROPIC_MODEL",
                "claude-3-5-sonnet-20241022",
            )
            self._api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
            self._client = (
                anthropic.Anthropic(api_key=self._api_key) if self._api_key else None
            )

    @property
    def available(self) -> bool:
        """API キーが設定され、実際に呼び出し可能かを返す。"""
        return self._client is not None

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type(_RETRYABLE_EXCEPTIONS),
        reraise=True,
    )
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """プロンプトを送信し、生成されたテキストを返す。"""
        if not self._client:
            raise RuntimeError(
                f"{self.provider.value} client is not initialized: missing API key"
            )

        if self.provider == LLMProvider.OPENAI:
            return self._generate_openai(
                system_prompt,
                user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        return self._generate_anthropic(
            system_prompt,
            user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def _generate_openai(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        params: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        # ``response_format`` は JSON 出力を期待するモデルでのみ指定する
        if "gpt-4" in self.model or "gpt-3.5" in self.model:
            params["response_format"] = {"type": "json_object"}

        response = self._client.chat.completions.create(**params)
        content = response.choices[0].message.content
        return content or ""

    def _generate_anthropic(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        response = self._client.messages.create(
            model=self.model,
            system=system_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[{"role": "user", "content": user_prompt}],
        )
        if not response.content:
            return ""
        return response.content[0].text
