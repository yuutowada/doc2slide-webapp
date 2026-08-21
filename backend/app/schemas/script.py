"""発表原稿のPydanticスキーマ。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ScriptSlide(BaseModel):
    """1枚のスライドに対応する発表原稿を表すスキーマ。"""

    slide_number: int = Field(..., ge=1, description="スライド番号（1始まり）")
    title: str = Field(..., description="スライドタイトル")
    content: str = Field(..., description="このスライドで話す自然な日本語原稿")
    estimated_seconds: int = Field(
        ...,
        ge=0,
        description="このスライドの発表目安時間（秒）",
    )


class Script(BaseModel):
    """プレゼンテーション全体の発表原稿を表すスキーマ。"""

    title: str = Field(..., description="プレゼンテーションタイトル")
    slides: list[ScriptSlide] = Field(default_factory=list, description="スライドごとの原稿リスト")
    total_seconds: int = Field(
        default=0,
        ge=0,
        description="全体の発表目安時間（秒）",
    )
    total_minutes: float = Field(
        default=0.0,
        ge=0.0,
        description="全体の発表目安時間（分）",
    )
