"""アプリケーション設定。"""

from __future__ import annotations

import os
from pathlib import Path


def _parse_cors_origins(value: str | None) -> list[str]:
    """カンマ区切りの文字列を CORS オリジンリストに変換する。"""
    if not value:
        return ["*"]
    return [origin.strip() for origin in value.split(",") if origin.strip()]


BASE_DIR = Path(__file__).parent.parent.parent.resolve()

# アップロード・出力ディレクトリ
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "uploads")).resolve()
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", BASE_DIR / "outputs")).resolve()

# ファイル制限
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "20971520"))  # 20MB
ALLOWED_EXTENSIONS = {".pdf", ".docx"}

# CORS
CORS_ORIGINS = _parse_cors_origins(os.getenv("CORS_ORIGINS"))

# LLM 設定
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")

# データベース / Redis
DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL")
