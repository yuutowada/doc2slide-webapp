"""プレゼンテーション構造のPydanticスキーマ。"""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


class LayoutEnum(str, Enum):
    """スライドのレイアウト種別。"""

    TITLE = "title"
    SECTION = "section"
    CONTENT = "content"
    TWO_COLUMN = "two_column"
    IMAGE_FOCUS = "image_focus"
    CLOSING = "closing"


class Slide(BaseModel):
    """1枚のスライドを表すスキーマ。"""

    slide_number: int = Field(..., ge=1, description="スライド番号（1始まり）")
    layout: LayoutEnum = Field(..., description="スライドレイアウト")
    title: str = Field(..., description="スライドタイトル")
    bullets: list[str] = Field(default_factory=list, description="箇条書きの本文リスト")
    notes: str = Field(default="", description="発表原稿（このスライドで話す内容）")
    estimated_seconds: int = Field(
        default=60,
        ge=0,
        description="このスライドの発表目安時間（秒）",
    )
    image_path: Path | None = Field(
        default=None,
        description="配置する画像ファイルのパス（任意）",
    )


class Presentation(BaseModel):
    """LLMが生成したプレゼンテーション構成を表すスキーマ。"""

    title: str = Field(..., description="プレゼンテーションタイトル")
    slides: list[Slide] = Field(default_factory=list, description="スライドのリスト")
