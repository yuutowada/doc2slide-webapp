from __future__ import annotations

from pydantic import BaseModel, Field


class ImageItem(BaseModel):
    """抽出された画像を表すスキーマ。"""

    filename: str = Field(..., description="画像ファイル名または保存パス")
    width: int | None = Field(None, description="画像の幅（px）")
    height: int | None = Field(None, description="画像の高さ（px）")


class TableCell(BaseModel):
    """表のセルを表すスキーマ。"""

    text: str
    row: int
    col: int


class TableItem(BaseModel):
    """抽出された表を表すスキーマ。"""

    rows: list[list[str]] = Field(default_factory=list)
    page: int | None = Field(None, description="PDFの場合のページ番号")


class Section(BaseModel):
    """文書内のセクション（見出しとその本文）を表すスキーマ。"""

    heading: str
    level: int = Field(1, ge=1, le=3, description="見出しレベル（1〜3）")
    paragraphs: list[str] = Field(default_factory=list)
    images: list[ImageItem] = Field(default_factory=list)


class Document(BaseModel):
    """解析済み文書の構造化データスキーマ。"""

    title: str
    sections: list[Section] = Field(default_factory=list)
    tables: list[TableItem] = Field(default_factory=list)
    images: list[ImageItem] = Field(default_factory=list)
