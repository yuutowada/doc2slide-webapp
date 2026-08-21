"""ドキュメント解析モジュールのテスト。"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.services.parser import parse_document


SAMPLES_DIR = Path(__file__).parent / "samples"
OUTPUT_DIR = Path(__file__).parent / "output"


def _print_document(label: str, document) -> None:
    print(f"\n===== {label} =====")
    print(
        json.dumps(
            document.model_dump(),
            ensure_ascii=False,
            indent=2,
        )
    )


def test_parse_pdf() -> None:
    pdf_path = SAMPLES_DIR / "sample_paper.pdf"
    doc = parse_document(pdf_path, OUTPUT_DIR / "pdf")
    _print_document("PDF 解析結果", doc)

    assert doc.title
    assert len(doc.sections) >= 3
    assert any(section.level == 1 for section in doc.sections)
    assert len(doc.tables) >= 1
    assert len(doc.images) >= 1


def test_parse_docx() -> None:
    docx_path = SAMPLES_DIR / "sample_proposal.docx"
    doc = parse_document(docx_path, OUTPUT_DIR / "docx")
    _print_document("Word 解析結果", doc)

    assert doc.title
    assert len(doc.sections) >= 3
    assert any(section.level == 1 for section in doc.sections)
    assert len(doc.tables) >= 1
    assert len(doc.images) >= 1


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


if __name__ == "__main__":
    test_parse_pdf()
    test_parse_docx()
    test_health_endpoint()
    print("\nすべてのテストが完了しました。")
