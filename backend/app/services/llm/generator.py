"""LLM を使って Document から Presentation スキーマを生成するサービス。"""

from __future__ import annotations

import json
import re
from typing import Any

import anthropic
import openai

from app.schemas.document import Document
from app.schemas.presentation import Presentation
from app.services.llm.client import LLMClient
from app.services.llm.prompts import (
    SYSTEM_PROMPT,
    build_fix_json_prompt,
    build_reduce_prompt,
    build_summary_prompt,
    build_user_prompt,
    document_to_text,
)

# おおむね 4 文字で 1 トークンと見積もる
_CHARS_PER_TOKEN = 4
# 安全マージンを持ったトークン閾値。これを超える場合は Map-Reduce で要約する
_TOKEN_THRESHOLD = 6000

_JSON_BLOCK_RE = re.compile(
    r"```(?:json)?\s*(.*?)\s*```",
    re.DOTALL | re.IGNORECASE,
)


def _estimate_tokens(text: str) -> int:
    """簡易的にトークン数を推定する。"""
    return max(1, len(text) // _CHARS_PER_TOKEN)


def _extract_json(text: str) -> str | None:
    """応答テキストから JSON らしき部分を抽出する。"""
    text = text.strip()

    # マークダウンの JSON コードブロックを優先
    match = _JSON_BLOCK_RE.search(text)
    if match:
        return match.group(1).strip()

    # 最初の `{` から最後の `}` を抽出
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]

    # 配列の場合
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]

    return None


def _parse_response(text: str, client: LLMClient | None = None) -> Presentation:
    """LLM の応答を JSON としてパースし、Presentation スキーマに変換する。

    JSON パースに失敗した場合は、正規表現による抽出を試み、さらに失敗すれば
    LLM に JSON 修正を依頼して再試行する。
    """
    raw_json = _extract_json(text)
    if raw_json is None:
        raise ValueError("Response does not contain a JSON object")

    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as decode_error:
        if client is None:
            raise ValueError(f"Invalid JSON: {decode_error}") from decode_error

        # JSON 修正プロンプトを送信して再試行
        fixed_text = client.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=build_fix_json_prompt(raw_json, str(decode_error)),
            temperature=0.0,
            max_tokens=4096,
        )
        fixed_json = _extract_json(fixed_text)
        if fixed_json is None:
            raise ValueError("Could not extract fixed JSON") from decode_error
        data = json.loads(fixed_json)

    return Presentation(**data)


def _generate_presentation_from_text(
    client: LLMClient,
    text: str,
    options: dict[str, Any],
) -> Presentation:
    """与えられた文書テキストから直接プレゼンテーションを生成する。"""
    # Document 風のテキストを User Prompt に埋め込む簡易形式を使用
    slide_count = options.get("slide_count", "未指定（適切に決定）")
    audience = options.get("audience", "未指定")
    duration_minutes = options.get("duration_minutes", "未指定")

    user_prompt = f"""\
以下の文書を読み込み、プレゼンテーション構成を JSON で出力してください。

【生成条件】
- スライド枚数: {slide_count}
- 対象聴衆: {audience}
- 発表時間: {duration_minutes} 分

【文書内容】
{text}
"""
    response_text = client.generate(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.3,
        max_tokens=4096,
    )
    return _parse_response(response_text, client=client)


def _summarize_section(client: LLMClient, section_document: Document) -> str:
    """1 セクション分の文書を要約する（Map ステップ）。"""
    section_text = document_to_text(section_document)
    summary = client.generate(
        system_prompt=(
            "あなたは文書の一部を要約する専門家です。"
            "重要なトピック、主張、数字、キーワードを簡潔に要約してください。"
        ),
        user_prompt=build_summary_prompt(section_text),
        temperature=0.2,
        max_tokens=1024,
    )
    return summary.strip()


def _map_reduce_generate(
    client: LLMClient,
    document: Document,
    options: dict[str, Any],
) -> Presentation:
    """文書をセクションごとに要約してからプレゼンテーションを生成する。"""
    summaries: list[str] = []
    for section in document.sections:
        section_doc = Document(
            title=document.title,
            sections=[section],
            tables=[],
            images=[],
        )
        summary = _summarize_section(client, section_doc)
        if summary:
            summaries.append(summary)

    if not summaries:
        # セクションがない場合は全文をそのまま渡す
        return _generate_presentation_from_text(
            client,
            document_to_text(document),
            options,
        )

    reduce_prompt = build_reduce_prompt(summaries, options)
    response_text = client.generate(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=reduce_prompt,
        temperature=0.3,
        max_tokens=4096,
    )
    return _parse_response(response_text, client=client)


def generate_presentation(
    document: Document,
    options: dict[str, Any] | None = None,
    client: LLMClient | None = None,
) -> Presentation:
    """Document からプレゼンテーション構成を生成する。

    文書が長い場合は自動的にセクションごとの要約（Map-Reduce）に切り替える。
    API エラーや JSON パースエラーは適切にハンドリングする。
    """
    options = options or {}
    client = client or LLMClient()

    if not client.available:
        raise RuntimeError(
            "LLM client is not available. Set OPENAI_API_KEY or ANTHROPIC_API_KEY."
        )

    full_text = document_to_text(document)

    # トークン数が閾値を超える場合は Map-Reduce を先行して適用
    if _estimate_tokens(full_text) > _TOKEN_THRESHOLD:
        return _map_reduce_generate(client, document, options)

    try:
        return _generate_presentation_from_text(client, full_text, options)
    except (
        openai.BadRequestError,
        anthropic.BadRequestError,
        openai.APITimeoutError,
        anthropic.APITimeoutError,
    ) as exc:
        error_message = str(exc).lower()
        if "token" in error_message or "context" in error_message:
            return _map_reduce_generate(client, document, options)
        raise
