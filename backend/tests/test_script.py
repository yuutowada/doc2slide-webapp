"""発表原稿生成モジュールのテスト。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.presentation import LayoutEnum, Presentation, Slide
from app.schemas.script import Script
from app.services.script.generator import (
    generate_script,
    script_to_markdown,
    script_to_text,
)


@pytest.fixture
def sample_presentation() -> Presentation:
    """テスト用のサンプルPresentationスキーマ。"""
    return Presentation(
        title="Doc2Slide 概要説明",
        slides=[
            Slide(
                slide_number=1,
                layout=LayoutEnum.TITLE,
                title="Doc2Slide システムについて",
                bullets=["文書からスライドを自動生成"],
            ),
            Slide(
                slide_number=2,
                layout=LayoutEnum.SECTION,
                title="背景と課題",
                bullets=["資料作成工数の削減", "品質のばらつき"],
            ),
            Slide(
                slide_number=3,
                layout=LayoutEnum.CONTENT,
                title="提案手法",
                bullets=["ドキュメント解析", "LLMによる要約", "PPT生成"],
            ),
            Slide(
                slide_number=4,
                layout=LayoutEnum.CONTENT,
                title="評価結果",
                bullets=["精度0.92", "工数半減"],
            ),
            Slide(
                slide_number=5,
                layout=LayoutEnum.CLOSING,
                title="まとめ",
                bullets=["文書からの自動生成", "発表原稿の自動生成"],
            ),
        ],
    )


def test_generate_script_returns_script(sample_presentation: Presentation) -> None:
    """原稿生成がScriptスキーマを返すこと。"""
    script = generate_script(sample_presentation)
    assert isinstance(script, Script)
    assert script.title == sample_presentation.title
    assert len(script.slides) == len(sample_presentation.slides)
    for script_slide, source_slide in zip(script.slides, sample_presentation.slides, strict=True):
        assert script_slide.slide_number == source_slide.slide_number
        assert script_slide.title == source_slide.title
        assert script_slide.content
        assert script_slide.estimated_seconds > 0


def test_generate_script_total_time_within_tolerance(sample_presentation: Presentation) -> None:
    """指定時間の±10%以内に収まること。"""
    total_minutes = 5
    script = generate_script(sample_presentation, total_minutes=total_minutes)
    expected_seconds = total_minutes * 60
    assert script.total_seconds == expected_seconds
    lower_bound = expected_seconds * 0.9
    upper_bound = expected_seconds * 1.1
    assert lower_bound <= script.total_seconds <= upper_bound


def test_generate_script_default_time(sample_presentation: Presentation) -> None:
    """total_minutes未指定時は1枚60秒がデフォルトであること。"""
    script = generate_script(sample_presentation)
    expected_seconds = len(sample_presentation.slides) * 60
    assert script.total_seconds == expected_seconds
    assert script.total_minutes == expected_seconds / 60


def test_generate_script_empty_presentation() -> None:
    """空のPresentationの場合、空のScriptが返ること。"""
    presentation = Presentation(title="Empty", slides=[])
    script = generate_script(presentation)
    assert script.slides == []
    assert script.total_seconds == 0
    assert script.total_minutes == 0.0


def test_script_to_markdown(sample_presentation: Presentation) -> None:
    """Markdown出力に必要な要素が含まれること。"""
    script = generate_script(sample_presentation, total_minutes=3)
    md = script_to_markdown(script)
    assert f"# {script.title}" in md
    assert f"総発表時間: {script.total_minutes}分" in md
    for s in script.slides:
        assert f"## スライド {s.slide_number}: {s.title}" in md
        assert f"目安時間: {s.estimated_seconds}秒" in md
        assert s.content in md


def test_script_to_text(sample_presentation: Presentation) -> None:
    """テキスト出力に必要な要素が含まれること。"""
    script = generate_script(sample_presentation, total_minutes=3)
    text = script_to_text(script)
    assert script.title in text
    assert f"総発表時間: {script.total_minutes}分" in text
    for s in script.slides:
        assert f"[スライド {s.slide_number}] {s.title}" in text
        assert s.content in text


def test_health_endpoint_still_ok() -> None:
    """/healthエンドポイントが200を返すこと。"""
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
