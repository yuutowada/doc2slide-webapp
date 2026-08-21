"""Word (.docx) 文書から構造化データを抽出するモジュール。"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from docx import Document as DocxDocument
from PIL import Image as PILImage

from app.schemas.document import Document, ImageItem, Section, TableItem


NS_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
NS_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _normalize_text(text: str) -> str:
    """改行・空白を正規化する。"""
    return " ".join(text.replace("\r", " ").replace("\n", " ").split())


def _parse_heading_level(style_name: str) -> Optional[int]:
    """段落スタイル名から見出しレベルを取得する。"""
    name_lower = style_name.lower()
    if not name_lower.startswith("heading"):
        return None
    try:
        level = int(name_lower.split()[1])
    except (IndexError, ValueError):
        level = 1
    return max(1, min(level, 3))


def _image_extension(content_type: str) -> str:
    """Content-Type からファイル拡張子を決定する。"""
    ext = content_type.split("/")[-1]
    if ext == "jpeg":
        ext = "jpg"
    return ext


def _save_image_part(
    part, output_dir: Path, index: int
) -> ImageItem:
    """docx の画像パートを保存して ImageItem を返す。"""
    ext = _image_extension(part.content_type)
    filename = output_dir / f"docx_image_{index:03d}.{ext}"
    filename.write_bytes(part.blob)

    width = height = None
    try:
        with PILImage.open(filename) as img:
            width, height = img.size
    except Exception:
        pass

    return ImageItem(filename=str(filename), width=width, height=height)


def parse_docx(file_path: str | Path, output_dir: str | Path | None = None) -> Document:
    """Word ファイルを解析して Document モデルを返す。"""
    file_path = Path(file_path)
    if output_dir is None:
        output_dir = file_path.parent / "extracted_images"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = DocxDocument(str(file_path))

    sections: list[Section] = []
    tables: list[TableItem] = []
    images: list[ImageItem] = []
    current_section: Section | None = None
    title = ""
    image_index = 0
    saved_rel_ids: set[str] = set()

    for para in doc.paragraphs:
        level = _parse_heading_level(para.style.name)
        if level:
            current_section = Section(heading=_normalize_text(para.text), level=level)
            sections.append(current_section)
            if not title and level == 1:
                title = current_section.heading
            continue

        text = _normalize_text(para.text)
        if text:
            if current_section is None:
                current_section = Section(heading="", level=1)
                sections.append(current_section)
                if not title:
                    title = text
            current_section.paragraphs.append(text)

        # 段落内の画像を抽出
        for run in para.runs:
            for blip in run._element.findall(f".//{NS_A}blip"):
                embed = blip.get(f"{NS_R}embed")
                if not embed:
                    continue
                part = doc.part.related_parts.get(embed)
                if part is None or not part.content_type.startswith("image/"):
                    continue
                saved_rel_ids.add(embed)
                image_item = _save_image_part(part, output_dir, image_index)
                image_index += 1
                images.append(image_item)
                if current_section is not None:
                    current_section.images.append(image_item)

    # 表の抽出
    for tbl in doc.tables:
        rows = [[_normalize_text(cell.text) for cell in row.cells] for row in tbl.rows]
        if rows and len(rows[0]) > 0:
            tables.append(TableItem(rows=rows))

    # 段落に紐づかなかった画像も関連パートから回収
    for rel in doc.part.rels.values():
        if rel.rId in saved_rel_ids or "image" not in rel.target_ref:
            continue
        part = rel.target_part
        image_item = _save_image_part(part, output_dir, image_index)
        image_index += 1
        images.append(image_item)

    if not title and sections:
        first = sections[0]
        title = first.heading or (first.paragraphs[0] if first.paragraphs else file_path.stem)

    return Document(title=title, sections=sections, tables=tables, images=images)
