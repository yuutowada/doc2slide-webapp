"""ファイルアップロードから生成物出力までの同期パイプライン。"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from app.core.config import ALLOWED_EXTENSIONS, OUTPUT_DIR, UPLOAD_DIR
from app.schemas.document import Document
from app.schemas.presentation import LayoutEnum, Presentation, Slide
from app.schemas.script import Script
from app.services.llm import LLMClient, generate_presentation
from app.services.parser import DocumentParseError, parse_document
from app.services.pptx import generate_pptx
from app.services.script import generate_script, script_to_markdown, script_to_text

BASE_DIR = Path(__file__).parent.parent.parent.resolve()


class UnsupportedExtensionError(ValueError):
    """未対応のファイル形式が指定された場合の例外。"""


class FileTooLargeError(ValueError):
    """ファイルサイズが上限を超えた場合の例外。"""


def _ensure_dirs() -> None:
    UPLOAD_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)


def _job_dirs(job_id: str) -> tuple[Path, Path]:
    upload_dir = UPLOAD_DIR / job_id
    output_dir = OUTPUT_DIR / job_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir, output_dir


def _build_mock_presentation(document: Document, options: dict[str, Any]) -> Presentation:
    """LLM が利用できない場合のフォールバック Presentation。"""
    requested_count = options.get("slide_count")
    slides: list[Slide] = []
    slides.append(
        Slide(
            slide_number=1,
            layout=LayoutEnum.TITLE,
            title=document.title,
            bullets=["AI による自動生成プレゼンテーション"],
            notes=f"{document.title}についてご説明します。",
        )
    )

    section_limit = requested_count - 2 if requested_count else None
    sections = document.sections[:section_limit] if section_limit else document.sections
    for idx, section in enumerate(sections, start=2):
        bullets = section.paragraphs[:4] if section.paragraphs else ["内容を要約しています"]
        layout = LayoutEnum.CONTENT if idx % 2 == 0 else LayoutEnum.SECTION
        slides.append(
            Slide(
                slide_number=idx,
                layout=layout,
                title=section.heading or f"セクション {idx}",
                bullets=bullets,
                notes=f"{section.heading or 'このセクション'}について説明します。",
            )
        )

    slides.append(
        Slide(
            slide_number=len(slides) + 1,
            layout=LayoutEnum.CLOSING,
            title="まとめ",
            bullets=["ご清聴ありがとうございました"],
            notes="以上で発表を終わります。ご清聴ありがとうございました。",
        )
    )
    return Presentation(title=document.title, slides=slides)


def process_file(
    file_path: str | Path,
    options: dict[str, Any] | None = None,
    max_file_size: int | None = None,
) -> dict[str, Any]:
    """アップロードファイルを解析・生成して .pptx / 原稿を出力する。

    同期的に処理を行い、生成結果のメタデータを返す。
    LLM API キーが未設定の場合は、文書構造から簡易な Presentation を生成する。
    """
    options = options or {}
    file_path = Path(file_path)
    ext = file_path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise UnsupportedExtensionError(
            f"未対応のファイル形式です: {ext}。PDF または Word (.docx) をアップロードしてください"
        )

    file_size = file_path.stat().st_size
    size_limit = max_file_size if max_file_size is not None else 20971520
    if file_size > size_limit:
        raise FileTooLargeError(
            f"ファイルサイズが上限 ({size_limit / 1024 / 1024:.1f}MB) を超えています"
        )

    _ensure_dirs()
    job_id = uuid.uuid4().hex
    upload_dir, output_dir = _job_dirs(job_id)
    saved_path = upload_dir / file_path.name
    if saved_path.resolve() != file_path.resolve():
        saved_path.write_bytes(file_path.read_bytes())

    try:
        document = parse_document(saved_path, output_dir / "extracted")
    except DocumentParseError:
        raise
    except Exception as exc:
        raise DocumentParseError(f"文書の解析に失敗しました: {exc}") from exc

    theme = options.get("theme", "simple")
    total_minutes = options.get("total_minutes")
    slide_count = options.get("slide_count")

    client = LLMClient()
    presentation: Presentation
    if client.available:
        try:
            presentation = generate_presentation(
                document,
                options={
                    "slide_count": slide_count,
                    "audience": "一般",
                    "duration_minutes": total_minutes,
                },
                client=client,
            )
        except Exception:
            presentation = _build_mock_presentation(document, options)
    else:
        presentation = _build_mock_presentation(document, options)

    pptx_path = output_dir / "presentation.pptx"
    generate_pptx(presentation, theme, pptx_path)

    script = generate_script(presentation, total_minutes=total_minutes)
    md_path = output_dir / "script.md"
    txt_path = output_dir / "script.txt"
    md_path.write_text(script_to_markdown(script), encoding="utf-8")
    txt_path.write_text(script_to_text(script), encoding="utf-8")

    preview = {
        "title": presentation.title,
        "slides": [
            {
                "slide_number": slide.slide_number,
                "layout": slide.layout.value,
                "title": slide.title,
                "bullets": slide.bullets,
                "notes": slide.notes,
                "estimated_seconds": slide.estimated_seconds,
            }
            for slide in presentation.slides
        ],
        "total_seconds": script.total_seconds,
        "total_minutes": script.total_minutes,
    }
    preview_path = output_dir / "preview.json"
    preview_path.write_text(json.dumps(preview, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "job_id": job_id,
        "status": "completed",
        "pptx_path": str(pptx_path),
        "script_md_path": str(md_path),
        "script_txt_path": str(txt_path),
        "preview": preview,
    }


def get_job_result(job_id: str) -> dict[str, Any]:
    """生成済みジョブの結果を取得する。"""
    preview_path = OUTPUT_DIR / job_id / "preview.json"
    if not preview_path.exists():
        raise FileNotFoundError(f"Job not found: {job_id}")
    return json.loads(preview_path.read_text(encoding="utf-8"))


def get_output_path(job_id: str, filename: str) -> Path:
    """ジョブの出力ファイルパスを返す。"""
    return OUTPUT_DIR / job_id / filename
