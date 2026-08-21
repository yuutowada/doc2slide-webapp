"""E2E テスト: アップロードから PPTX / 原稿ダウンロードまでの一連の流れ。"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

SAMPLES_DIR = Path(__file__).parent / "samples"


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def _upload_and_complete(client: TestClient, sample_path: Path, theme: str = "simple") -> str:
    """ファイルをアップロードし、ジョブが完了するまで一連の流れを実行する。"""
    with sample_path.open("rb") as f:
        response = client.post(
            "/api/jobs",
            data={"theme": theme, "total_minutes": "5", "slide_count": "4"},
            files={
                "file": (
                    sample_path.name,
                    f,
                    "application/pdf" if sample_path.suffix == ".pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "completed"
    assert "job_id" in result
    assert len(result["preview"]["slides"]) >= 1

    return result["job_id"]


def test_e2e_docx_upload_download(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Word ファイルをアップロードし、PPTX と原稿をダウンロードする。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    docx_path = SAMPLES_DIR / "sample_proposal.docx"
    job_id = _upload_and_complete(client, docx_path, theme="business")

    # 結果取得
    status_response = client.get(f"/api/jobs/{job_id}")
    assert status_response.status_code == 200
    status = status_response.json()
    assert status["job_id"] == job_id
    assert status["status"] == "completed"
    assert status["preview"]["title"]

    # PPTX ダウンロード
    pptx_response = client.get(f"/api/jobs/{job_id}/download/pptx")
    assert pptx_response.status_code == 200
    assert pptx_response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    assert len(pptx_response.content) > 0

    # 原稿ダウンロード
    script_response = client.get(f"/api/jobs/{job_id}/download/script")
    assert script_response.status_code == 200
    assert "markdown" in script_response.headers["content-type"]
    assert len(script_response.text) > 0


def test_e2e_pdf_upload_download(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """PDF ファイルをアップロードし、PPTX と原稿をダウンロードする。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    pdf_path = SAMPLES_DIR / "sample_paper.pdf"
    job_id = _upload_and_complete(client, pdf_path, theme="academic")

    pptx_response = client.get(f"/api/jobs/{job_id}/download/pptx")
    assert pptx_response.status_code == 200
    assert len(pptx_response.content) > 0

    script_response = client.get(f"/api/jobs/{job_id}/download/script")
    assert script_response.status_code == 200
    assert len(script_response.text) > 0


def test_e2e_rejects_invalid_extension(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """未対応の拡張子をアップロードすると 400 エラーになる。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    response = client.post(
        "/api/jobs",
        data={"theme": "simple"},
        files={"file": ("bad.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400
    assert "未対応" in response.json()["detail"]


def test_e2e_rejects_oversized_file(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """サイズ上限を超えるファイルをアップロードすると 413 エラーになる。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("MAX_FILE_SIZE", "10")

    # 設定再読み込みのためモジュールを再import
    from app.core import config as config_module
    from app.api.endpoints import jobs as jobs_module

    monkeypatch.setattr(config_module, "MAX_FILE_SIZE", 10)
    monkeypatch.setattr(jobs_module, "MAX_FILE_SIZE", 10)

    response = client.post(
        "/api/jobs",
        data={"theme": "simple"},
        files={"file": ("big.pdf", b"x" * 20, "application/pdf")},
    )
    assert response.status_code == 413
    assert "上限" in response.json()["detail"]
