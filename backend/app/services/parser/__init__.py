"""ドキュメント解析モジュールのエントリーポイント。"""

from __future__ import annotations

from pathlib import Path

from app.schemas.document import Document
from app.services.parser.docx_parser import parse_docx
from app.services.parser.pdf_parser import parse_pdf


class DocumentParseError(ValueError):
    """ドキュメント解析に失敗した場合の例外。"""


def parse_document(file_path: str | Path, output_dir: str | Path | None = None) -> Document:
    """ファイル拡張子から PDF / Word を自動判別して解析する。"""
    file_path = Path(file_path)
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        try:
            return parse_pdf(file_path, output_dir)
        except Exception as exc:
            raise DocumentParseError(f"PDF の解析に失敗しました: {exc}") from exc
    if ext == ".docx":
        try:
            return parse_docx(file_path, output_dir)
        except Exception as exc:
            raise DocumentParseError(f"Word の解析に失敗しました: {exc}") from exc
    raise DocumentParseError(f"未対応のファイル形式です: {ext} ({file_path})")


__all__ = ["DocumentParseError", "parse_document", "parse_pdf", "parse_docx"]
