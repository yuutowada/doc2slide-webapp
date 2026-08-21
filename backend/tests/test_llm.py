"""LLM 連携モジュールのテスト（API キー不要）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.document import Document, Section
from app.schemas.presentation import LayoutEnum, Presentation
from app.services.llm.client import LLMClient, LLMProvider
from app.services.llm.generator import _extract_json, _parse_response, generate_presentation


SAMPLES_DIR = Path(__file__).parent / "samples"


def _build_sample_document() -> Document:
    """テスト用のサンプル Document を作成する。"""
    return Document(
        title="AI 導入による業務効率化提案",
        sections=[
            Section(
                heading="1. はじめに",
                level=1,
                paragraphs=[
                    "本提案書では、生成 AI を活用した業務効率化について説明します。",
                    "御社の業務プロセスを見直し、コスト削減と品質向上を目指します。",
                ],
            ),
            Section(
                heading="2. 現状の課題",
                level=1,
                paragraphs=[
                    "大量の文書処理に時間がかかっており、人的リソースが逼迫しています。",
                    "属人化したナレッジがあり、新規メンバーの育成にも課題があります。",
                ],
            ),
            Section(
                heading="3. 提案内容",
                level=1,
                paragraphs=[
                    "文書要約、FAQ 自動生成、議事録作成の 3 つのユースケースを導入します。",
                    "これにより、作業時間を 30% 削減できる見込みです。",
                ],
            ),
        ],
    )


def _sample_presentation_json() -> str:
    return json.dumps(
        {
            "title": "AI 導入による業務効率化提案",
            "slides": [
                {
                    "slide_number": 1,
                    "layout": "title",
                    "title": "AI 導入による業務効率化提案",
                    "bullets": [],
                    "notes": "本日は AI 導入による業務効率化についてご説明します。",
                    "estimated_seconds": 60,
                },
                {
                    "slide_number": 2,
                    "layout": "content",
                    "title": "現状の課題",
                    "bullets": [
                        "文書処理に時間がかかっている",
                        "人的リソースが逼迫している",
                        "ナレッジの属人化",
                    ],
                    "notes": "まず、御社が抱える 3 つの課題を整理しました。",
                    "estimated_seconds": 120,
                },
                {
                    "slide_number": 3,
                    "layout": "content",
                    "title": "提案内容",
                    "bullets": [
                        "文書要約",
                        "FAQ 自動生成",
                        "議事録作成",
                    ],
                    "notes": "これらのユースケースにより、作業時間を 30% 削減できます。",
                    "estimated_seconds": 120,
                },
            ],
        },
        ensure_ascii=False,
    )


class FakeLLMClient:
    """LLMClient の generate を模倣するテスト用クライアント。"""

    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, str, dict[str, object]]] = []
        self.provider = LLMProvider.OPENAI
        self.model = "gpt-4o-mock"

    @property
    def available(self) -> bool:
        return True

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        self.calls.append((system_prompt, user_prompt, {
            "temperature": temperature,
            "max_tokens": max_tokens,
        }))
        if not self.responses:
            raise RuntimeError("No more fake responses")
        return self.responses.pop(0)


def test_extract_json_from_markdown() -> None:
    raw = (
        "以下が JSON です。\n\n"
        "```json\n"
        '{"title": "T", "slides": []}\n'
        "```\n"
        "以上です。"
    )
    extracted = _extract_json(raw)
    assert extracted == '{"title": "T", "slides": []}'


def test_extract_json_without_code_block() -> None:
    raw = '余分な文字{"title": "T", "slides": []}余分な文字'
    extracted = _extract_json(raw)
    assert extracted == '{"title": "T", "slides": []}'


def test_parse_response_creates_presentation() -> None:
    presentation = _parse_response(_sample_presentation_json())
    assert isinstance(presentation, Presentation)
    assert presentation.title == "AI 導入による業務効率化提案"
    assert len(presentation.slides) == 3
    assert presentation.slides[0].layout == LayoutEnum.TITLE


def test_generate_presentation_with_mock() -> None:
    document = _build_sample_document()
    client = FakeLLMClient([_sample_presentation_json()])

    presentation = generate_presentation(
        document,
        options={"slide_count": 5, "audience": "経営層", "duration_minutes": 10},
        client=client,
    )

    assert isinstance(presentation, Presentation)
    assert presentation.title == document.title
    assert len(presentation.slides) == 3
    assert all(isinstance(slide.estimated_seconds, int) for slide in presentation.slides)
    assert client.calls


def test_generate_presentation_fixes_invalid_json() -> None:
    document = _build_sample_document()
    invalid_response = 'すみません、JSON は {"title": "broken", "slides": [} です。'
    valid_response = _sample_presentation_json()
    client = FakeLLMClient([invalid_response, valid_response])

    presentation = generate_presentation(document, client=client)

    assert isinstance(presentation, Presentation)
    assert len(presentation.slides) == 3
    assert len(client.calls) == 2  # 初回生成 + 修正生成


def test_generate_presentation_map_reduce() -> None:
    """長大な文書の場合、セクションごとの要約と Reduce が行われることを確認する。"""
    # トークン閾値を超える長さのセクションを 5 つ作成
    long_paragraph = "業務効率化が重要です。" * 1200  # 約 24,000 文字
    sections = [
        Section(heading=f"{i + 1}. 章", level=1, paragraphs=[long_paragraph])
        for i in range(5)
    ]
    document = Document(
        title="巨大文書のプレゼンテーション",
        sections=sections,
    )

    # Map 用の要約を 5 つ、Reduce 用のプレゼンテーションを 1 つ返す
    summary_responses = [f"要約 {i + 1}" for i in range(5)]
    presentation_response = json.dumps(
        {
            "title": "巨大文書のプレゼンテーション",
            "slides": [
                {
                    "slide_number": 1,
                    "layout": "title",
                    "title": "巨大文書のプレゼンテーション",
                    "bullets": [],
                    "notes": "まとめ",
                    "estimated_seconds": 60,
                }
            ],
        },
        ensure_ascii=False,
    )
    client = FakeLLMClient(summary_responses + [presentation_response])

    presentation = generate_presentation(document, client=client)

    assert isinstance(presentation, Presentation)
    assert len(client.calls) == 6  # 5 セクション要約 + 1 回の Reduce


def test_client_environment_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_MODEL", "claude-3-opus-mock")

    client = LLMClient()
    assert client.provider == LLMProvider.ANTHROPIC
    assert client.model == "claude-3-opus-mock"
    assert not client.available


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
