"""パイプラインの統合テスト。"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.services.pipeline import UnsupportedExtensionError, process_file


SAMPLES_DIR = Path(__file__).parent / "samples"


def test_process_file_creates_outputs(monkeypatch: pytest.MonkeyPatch) -> None:
    """ファイルを処理し、.pptx / 原稿 / preview.json が生成されることを確認する。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    docx_path = SAMPLES_DIR / "sample_proposal.docx"
    result = process_file(
        docx_path,
        options={"theme": "business", "total_minutes": 5, "slide_count": 4},
    )

    assert result["status"] == "completed"
    assert "job_id" in result
    assert Path(result["pptx_path"]).exists()
    assert Path(result["script_md_path"]).exists()
    assert Path(result["script_txt_path"]).exists()

    preview = result["preview"]
    assert preview["title"]
    assert len(preview["slides"]) >= 1
    for slide in preview["slides"]:
        assert slide["slide_number"] >= 1
        assert slide["title"]
        assert isinstance(slide["bullets"], list)


def test_process_file_pdf_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """PDF ファイルでもフォールバック生成が完了することを確認する。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    pdf_path = SAMPLES_DIR / "sample_paper.pdf"
    result = process_file(pdf_path, options={"theme": "academic"})

    assert result["status"] == "completed"
    assert Path(result["pptx_path"]).exists()
    assert Path(result["script_md_path"]).exists()
    assert len(result["preview"]["slides"]) >= 1


def test_process_file_rejects_unsupported_extension() -> None:
    """未対応の拡張子を拒否することを確認する。"""
    with pytest.raises(UnsupportedExtensionError, match="未対応"):
        process_file("sample.txt")
