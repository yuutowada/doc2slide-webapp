"""PDF 文書から構造化データを抽出するモジュール。"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pdfplumber
import pymupdf as fitz

from app.schemas.document import Document, ImageItem, Section, TableItem


def _normalize_text(text: str) -> str:
    """改行・空白を正規化する。"""
    return " ".join(text.replace("\r", " ").replace("\n", " ").split())


def _heading_level(font_size: float, body_size: float) -> Optional[int]:
    """フォントサイズから見出しレベルを判定する（1〜3）。"""
    if font_size > body_size + 8:
        return 1
    if font_size > body_size + 3:
        return 2
    if font_size > body_size + 0.5:
        return 3
    return None


def _collect_table_bboxes(path: str | Path) -> dict[int, list[fitz.Rect]]:
    """pdfplumber で検出した表の領域を PyMuPDF の Rect として返す。"""
    bboxes: dict[int, list[fitz.Rect]] = {}
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            page_bboxes = [fitz.Rect(t.bbox) for t in page.find_tables()]
            bboxes[page.page_number - 1] = page_bboxes
    return bboxes


def _extract_images(doc: fitz.Document, output_dir: Path) -> list[ImageItem]:
    """PDF に埋め込まれた画像を抽出して保存する。"""
    images: list[ImageItem] = []
    for page_index in range(len(doc)):
        page = doc.load_page(page_index)
        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            pix = fitz.Pixmap(doc, xref)
            if pix.n > 4:  # CMYK などの場合は RGB に変換
                pix = fitz.Pixmap(fitz.csRGB, pix)
            filename = output_dir / f"pdf_image_{page_index:03d}_{img_index:03d}.png"
            pix.save(str(filename))
            images.append(
                ImageItem(filename=str(filename), width=pix.width, height=pix.height)
            )
    return images


def _filter_tables(tables: list[list[list[str]]]) -> list[list[list[str]]]:
    """明らかにノイズと思われる表を除外する。"""
    filtered: list[list[list[str]]] = []
    for table in tables:
        if len(table) >= 2 and all(len(row) >= 2 for row in table):
            filtered.append(table)
    return filtered


def parse_pdf(file_path: str | Path, output_dir: str | Path | None = None) -> Document:
    """PDF ファイルを解析して Document モデルを返す。"""
    file_path = Path(file_path)
    if output_dir is None:
        output_dir = file_path.parent / "extracted_images"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(str(file_path))

    # 文書全体のフォントサイズ分布から本文サイズを推定
    size_weights: dict[float, int] = {}
    for page in doc:
        page_dict = page.get_text("dict")
        for block in page_dict["blocks"]:
            if block.get("type") != 0:
                continue
            for line in block["lines"]:
                for span in line["spans"]:
                    text = span["text"].strip()
                    if text:
                        size_weights[span["size"]] = (
                            size_weights.get(span["size"], 0) + len(text)
                        )
    body_size = max(size_weights, key=size_weights.get) if size_weights else 11.0

    table_bboxes = _collect_table_bboxes(file_path)
    images = _extract_images(doc, output_dir)

    sections: list[Section] = []
    current_section: Section | None = None
    title = ""

    for page in doc:
        page_number = page.number
        page_dict = page.get_text("dict")
        bboxes = table_bboxes.get(page_number, [])

        for block in page_dict["blocks"]:
            if block.get("type") != 0:
                continue

            block_rect = fitz.Rect(block["bbox"])
            # 表領域と重なるテキストは本文から除外
            if any(block_rect.intersects(tb) for tb in bboxes):
                continue

            block_text_parts: list[str] = []
            max_font_size = body_size
            for line in block["lines"]:
                for span in line["spans"]:
                    text = span["text"]
                    block_text_parts.append(text)
                    if span["text"].strip():
                        max_font_size = max(max_font_size, span["size"])

            text = _normalize_text("".join(block_text_parts))
            if not text:
                continue

            level = _heading_level(max_font_size, body_size)
            if level:
                current_section = Section(heading=text, level=level)
                sections.append(current_section)
                if not title and level == 1:
                    title = text
            else:
                if current_section is None:
                    current_section = Section(heading="", level=1)
                    sections.append(current_section)
                current_section.paragraphs.append(text)

    tables: list[TableItem] = []
    with pdfplumber.open(str(file_path)) as pdf:
        for page_index, page in enumerate(pdf.pages):
            for table in page.extract_tables():
                rows = [[cell or "" for cell in row] for row in table]
                rows = _filter_tables([rows])
                for row_set in rows:
                    tables.append(TableItem(rows=row_set, page=page_index + 1))

    if not title and sections:
        first = sections[0]
        title = first.heading or (first.paragraphs[0] if first.paragraphs else file_path.stem)

    doc.close()
    return Document(title=title, sections=sections, tables=tables, images=images)
