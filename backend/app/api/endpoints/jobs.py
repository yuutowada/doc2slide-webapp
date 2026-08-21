"""ジョブ関連 API エンドポイント。"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.core.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from app.services.pipeline import (
    FileTooLargeError,
    UnsupportedExtensionError,
    get_job_result,
    get_output_path,
    process_file,
)
from app.services.parser import DocumentParseError

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _file_extension(filename: str | None) -> str:
    if not filename:
        return ""
    return Path(filename).suffix.lower()


@router.post("")
async def create_job(
    file: UploadFile = File(...),
    theme: str = Form("simple"),
    total_minutes: int | None = Form(None),
    slide_count: int | None = Form(None),
) -> dict[str, object]:
    """ファイルをアップロードし、解析・生成パイプラインを実行する。"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="ファイル名が不明です")

    ext = _file_extension(file.filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="未対応のファイル形式です。PDF または Word (.docx) をアップロードしてください",
        )

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"ファイルサイズが上限 ({MAX_FILE_SIZE / 1024 / 1024:.0f}MB) を超えています",
        )

    from app.core.config import UPLOAD_DIR

    job_upload_dir = UPLOAD_DIR / "pending"
    job_upload_dir.mkdir(parents=True, exist_ok=True)
    saved_path = job_upload_dir / file.filename
    saved_path.write_bytes(contents)

    try:
        result = process_file(
            saved_path,
            options={
                "theme": theme,
                "total_minutes": total_minutes,
                "slide_count": slide_count,
            },
            max_file_size=MAX_FILE_SIZE,
        )
    except UnsupportedExtensionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except DocumentParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"処理中にエラーが発生しました: {exc}") from exc
    finally:
        # pending 一時ファイルは不要なため削除する
        if saved_path.exists():
            saved_path.unlink()

    return result


@router.get("/{job_id}")
def get_job(job_id: str) -> dict[str, object]:
    """ジョブの状態と生成結果プレビューを取得する。"""
    try:
        preview = get_job_result(job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "job_id": job_id,
        "status": "completed",
        "preview": preview,
    }


@router.get("/{job_id}/download/pptx")
def download_pptx(job_id: str) -> FileResponse:
    """生成された PPTX をダウンロードする。"""
    path = get_output_path(job_id, "presentation.pptx")
    if not path.exists():
        raise HTTPException(status_code=404, detail="PPTX が見つかりません")
    return FileResponse(
        path,
        filename=f"{job_id}.pptx",
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )


@router.get("/{job_id}/download/script")
def download_script(job_id: str) -> FileResponse:
    """生成された原稿（Markdown）をダウンロードする。"""
    path = get_output_path(job_id, "script.md")
    if not path.exists():
        raise HTTPException(status_code=404, detail="原稿が見つかりません")
    return FileResponse(
        path,
        filename=f"{job_id}_script.md",
        media_type="text/markdown",
    )
