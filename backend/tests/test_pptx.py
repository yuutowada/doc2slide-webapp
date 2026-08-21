"""PPTX 生成モジュールのテスト。"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pptx import Presentation as PptxPresentation

from app.main import app
from app.schemas.presentation import LayoutEnum, Presentation, Slide
from app.services.pptx.generator import generate_pptx


SAMPLES_DIR = Path(__file__).parent / "samples"
OUTPUT_DIR = Path(__file__).parent / "output" / "pptx"


def _build_sample_presentation() -> Presentation:
    """テスト用のサンプル Presentation を作成する。"""
    image_path = SAMPLES_DIR / "sample_image.png"
    return Presentation(
        title="AI 導入による業務効率化提案",
        slides=[
            Slide(
                slide_number=1,
                layout=LayoutEnum.TITLE,
                title="AI 導入による業務効率化提案",
                bullets=["2026 年度 デジタル変革推進部"],
                notes="本日は AI 導入による業務効率化についてご説明します。",
            ),
            Slide(
                slide_number=2,
                layout=LayoutEnum.CONTENT,
                title="現状の課題",
                bullets=[
                    "文書処理に時間がかかっている",
                    "人的リソースが逼迫している",
                    "ナレッジの属人化",
                ],
                notes="まず、御社が抱える 3 つの課題を整理しました。",
            ),
            Slide(
                slide_number=3,
                layout=LayoutEnum.SECTION,
                title="提案内容",
                notes="次に、具体的な提案内容をご説明します。",
            ),
            Slide(
                slide_number=4,
                layout=LayoutEnum.TWO_COLUMN,
                title="導入効果",
                bullets=[
                    "作業時間 30% 削減",
                    "品質のばらつき低減",
                ],
                notes="左側に効果、右側にイメージ図を配置します。",
                image_path=image_path,
            ),
            Slide(
                slide_number=5,
                layout=LayoutEnum.IMAGE_FOCUS,
                title="業務フロー改善イメージ",
                bullets=["従来の手作業を AI が支援し、担当者は判断業務に集中できます。"],
                notes="業務フローの改善イメージをご覧ください。",
                image_path=image_path,
            ),
            Slide(
                slide_number=6,
                layout=LayoutEnum.CLOSING,
                title="ご清聴ありがとうございました",
                bullets=["ご質問・ご相談はお気軽にどうぞ"],
                notes="最後までご清聴いただきありがとうございました。",
            ),
        ],
    )


def _slide_texts(slide) -> list[str]:
    """スライド上のすべてのテキストを収集する。"""
    texts = []
    for shape in slide.shapes:
        if hasattr(shape, "text") and shape.text:
            texts.append(shape.text)
    return texts


@pytest.mark.parametrize("theme", ["business", "academic", "simple"])
def test_generate_pptx_creates_file_and_slides(theme: str) -> None:
    """各テーマで .pptx が生成され、スライド枚数が一致することを確認する。"""
    presentation = _build_sample_presentation()
    output_path = OUTPUT_DIR / f"sample_{theme}.pptx"

    result_path = generate_pptx(presentation, theme, output_path)

    assert result_path.exists()
    assert result_path.stat().st_size > 0

    prs = PptxPresentation(str(result_path))
    assert len(prs.slides) == len(presentation.slides)


@pytest.mark.parametrize("theme", ["business", "academic", "simple"])
def test_generate_pptx_preserves_content(theme: str) -> None:
    """生成された .pptx に日本語テキストが含まれることを確認する。"""
    presentation = _build_sample_presentation()
    output_path = OUTPUT_DIR / f"content_{theme}.pptx"

    generate_pptx(presentation, theme, output_path)

    prs = PptxPresentation(str(output_path))
    all_text = "\n".join(
        text for slide in prs.slides for text in _slide_texts(slide)
    )

    assert presentation.title in all_text
    assert "現状の課題" in all_text
    assert "文書処理に時間がかかっている" in all_text
    assert "提案内容" in all_text
    assert "ご清聴ありがとうございました" in all_text


def test_generate_pptx_notes() -> None:
    """発表原稿（ノート）がスライドに付与されていることを確認する。"""
    presentation = _build_sample_presentation()
    output_path = OUTPUT_DIR / "notes_check.pptx"

    generate_pptx(presentation, "business", output_path)

    prs = PptxPresentation(str(output_path))
    notes_texts = []
    for slide in prs.slides:
        if slide.has_notes_slide:
            notes_texts.append(slide.notes_slide.notes_text_frame.text)

    assert len(notes_texts) == len(presentation.slides)
    assert "本日は AI 導入" in "\n".join(notes_texts)


def test_image_focus_fallback_without_image() -> None:
    """画像が存在しない image_focus レイアウトがテキストにフォールバックすることを確認する。"""
    presentation = Presentation(
        title="画像なしテスト",
        slides=[
            Slide(
                slide_number=1,
                layout=LayoutEnum.IMAGE_FOCUS,
                title="画像なしスライド",
                bullets=["画像がない場合はテキストのみ表示"],
                notes="フォールバック動作の確認。",
                image_path=Path("/nonexistent/path.png"),
            ),
        ],
    )
    output_path = OUTPUT_DIR / "image_fallback.pptx"

    generate_pptx(presentation, "simple", output_path)

    prs = PptxPresentation(str(output_path))
    assert len(prs.slides) == 1
    all_text = "\n".join(_slide_texts(prs.slides[0]))
    assert "画像なしスライド" in all_text
    assert "画像がない場合はテキストのみ表示" in all_text


def test_generate_pptx_invalid_theme_uses_simple() -> None:
    """存在しないテーマ名を指定した場合、simple テーマで生成されることを確認する。"""
    presentation = Presentation(
        title="テーマフォールバック",
        slides=[
            Slide(
                slide_number=1,
                layout=LayoutEnum.TITLE,
                title="タイトル",
            ),
        ],
    )
    output_path = OUTPUT_DIR / "fallback_theme.pptx"

    generate_pptx(presentation, "unknown_theme", output_path)

    assert output_path.exists()
    prs = PptxPresentation(str(output_path))
    assert len(prs.slides) == 1


def test_health_endpoint_still_returns_200() -> None:
    """/health エンドポイントが引き続き 200 を返すことを確認する。"""
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


if __name__ == "__main__":
    for theme_name in ["business", "academic", "simple"]:
        test_generate_pptx_creates_file_and_slides(theme_name)
        test_generate_pptx_preserves_content(theme_name)
    test_generate_pptx_notes()
    test_image_focus_fallback_without_image()
    test_generate_pptx_invalid_theme_uses_simple()
    test_health_endpoint_still_returns_200()
    print("すべての PPTX テストが完了しました。")
