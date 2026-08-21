"""PPTX テーマ定義。

各テーマは色（プライマリー・アクセント・背景・文字色）とフォントの組み合わせを保持する。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class Theme:
    """1 つのテーマを表す。"""

    name: str
    primary: str
    accent: str
    background: str
    text: str
    heading_font: str
    body_font: str

    # 日本語テキストで優先的に使用するフォント候補（先頭から順に探す）
    FONT_CANDIDATES: ClassVar[list[str]] = [
        "Noto Sans JP",
        "Hiragino Kaku Gothic Pro",
        "Hiragino Sans",
        "Meiryo",
        "MS Gothic",
        "Yu Gothic",
        "AppleGothic",
        "Arial",
    ]


THEMES: dict[str, Theme] = {
    "business": Theme(
        name="business",
        primary="1F4E79",
        accent="2E75B6",
        background="FFFFFF",
        text="333333",
        heading_font="Noto Sans JP",
        body_font="Noto Sans JP",
    ),
    "academic": Theme(
        name="academic",
        primary="5B2C6F",
        accent="2874A6",
        background="FDFEFE",
        text="2C3E50",
        heading_font="Noto Sans JP",
        body_font="Noto Sans JP",
    ),
    "simple": Theme(
        name="simple",
        primary="333333",
        accent="E74C3C",
        background="FFFFFF",
        text="000000",
        heading_font="Noto Sans JP",
        body_font="Noto Sans JP",
    ),
}


def get_theme(theme_name: str) -> Theme:
    """テーマ名からテーマを取得する。存在しない場合は simple を返す。"""
    return THEMES.get(theme_name, THEMES["simple"])
