"""ジョブ API エンドポイントのテスト。"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


SAMPLES_DIR = Path(__file__).parent / "samples"


def test_create_job_docx(monkeypatch: pytest.MonkeyPatch) -> None:
    """Word ファイルをアップロードしてジョブが作成されることを確認する。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    client = TestClient(app)
    docx_path = SAMPLES_DIR / "sample_proposal.docx"

    with docx_path.open("rb") as f:
        response = client.post(
            "/api/jobs",
            data={"theme": "simple", "total_minutes": "3", "slide_count": "3"},
            files={"file": ("sample_proposal.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "completed"
    assert "job_id" in result
    assert len(result["preview"]["slides"]) >= 1

    job_id = result["job_id"]

    # 結果取得
    get_response = client.get(f"/api/jobs/{job_id}")
    assert get_response.status_code == 200
    assert get_response.json()["status"] == "completed"

    # ダウンロード
    pptx_response = client.get(f"/api/jobs/{job_id}/download/pptx")
    assert pptx_response.status_code == 200
    assert pptx_response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.presentationml.presentation"

    script_response = client.get(f"/api/jobs/{job_id}/download/script")
    assert script_response.status_code == 200
    assert "markdown" in script_response.headers["content-type"]


def test_create_job_rejects_invalid_extension(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    client = TestClient(app)
    response = client.post(
        "/api/jobs",
        data={"theme": "simple"},
        files={"file": ("bad.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400


def test_get_job_not_found() -> None:
    client = TestClient(app)
    response = client.get("/api/jobs/does-not-exist")
    assert response.status_code == 404


def test_health_endpoint_still_returns_200() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
