"""テーマ別 PPTX テンプレートを生成するビルドスクリプト。

実行すると ``backend/templates/`` 以下に ``business.pptx``、``academic.pptx``、
``simple.pptx`` が作成される。
"""

from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.services.pptx.themes import THEMES, Theme

TEMPLATES_DIR = Path(__file__).parent


def _set_layout_background(slide_layout, color: str) -> None:
    """レイアウトの背景色を設定する。"""
    fill = slide_layout.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(color)


def _apply_master_fonts(master, theme: Theme) -> None:
    """マスター上のテキストプレースホルダーにフォントと色を適用する。"""
    for layout in master.slide_layouts:
        for shape in layout.shapes:
            if not shape.has_text_frame:
                continue
            tf = shape.text_frame
            for paragraph in tf.paragraphs:
                paragraph.font.name = theme.body_font
                paragraph.font.color.rgb = RGBColor.from_string(theme.text)


def _build_layouts(prs: Presentation, theme: Theme) -> dict[str, int]:
    """プレゼンテーションに必要なレイアウトを構築し、名前→インデックスの対応を返す。"""
    master = prs.slide_masters[0]

    # 組み込みレイアウトを取得・背景色を統一
    # python-pptx の組み込みレイアウトはインデックス 0〜8 程度存在する。
    layout_indices = {
        "title": 0,
        "section": 2,
        "content": 1,
        "two_column": 3,
        "image_focus": 6,
        "closing": 5,
    }
    for idx in layout_indices.values():
        if idx < len(master.slide_layouts):
            _set_layout_background(master.slide_layouts[idx], theme.background)

    _apply_master_fonts(master, theme)

    return layout_indices


def build_template(theme: Theme, output_path: Path) -> None:
    """指定テーマのテンプレート PPTX を作成する。"""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # マスタースライドの背景色を設定
    master = prs.slide_masters[0]
    background = master.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(theme.background)

    _build_layouts(prs, theme)

    prs.save(str(output_path))


def main() -> None:
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        output_path = TEMPLATES_DIR / f"{name}.pptx"
        build_template(theme, output_path)
        print(f"Created: {output_path}")


if __name__ == "__main__":
    main()
