"""Presentation スキーマから .pptx を生成するモジュール。"""

from __future__ import annotations

import platform
from pathlib import Path
from typing import TYPE_CHECKING

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

from app.schemas.presentation import LayoutEnum, Presentation as PresentationSchema
from app.services.pptx.themes import Theme, get_theme

if TYPE_CHECKING:
    from pptx.slide import Slide


# テンプレート配置ディレクトリ
TEMPLATES_DIR = Path(__file__).parent.parent.parent / "templates"

# 日本語フォント候補（表示環境に依存するため、優先順位順に指定）
_JA_FONT_CANDIDATES = [
    "Noto Sans JP",
    "Hiragino Kaku Gothic Pro",
    "Hiragino Sans",
    "Meiryo",
    "MS Gothic",
    "Yu Gothic",
    "AppleGothic",
    "Arial",
]

# スライドサイズ（16:9）
SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)


def _system_font_exists(font_name: str) -> bool:
    """システムに指定フォントが存在するか簡易チェックする。"""
    system = platform.system()
    normalized = font_name.replace(" ", "").lower()

    if system == "Windows":
        font_dir = Path(r"C:\Windows\Fonts")
    elif system == "Darwin":
        font_dirs = [
            Path("/Library/Fonts"),
            Path("/System/Library/Fonts"),
            Path("/System/Library/Fonts/Supplemental"),
            Path.home() / "Library/Fonts",
        ]
        for font_dir in font_dirs:
            if not font_dir.exists():
                continue
            for entry in font_dir.iterdir():
                if normalized in entry.stem.replace(" ", "").lower():
                    return True
        return False
    else:
        font_dir = Path("/usr/share/fonts")

    if font_dir.exists():
        for entry in font_dir.rglob("*"):
            if entry.is_file() and normalized in entry.stem.replace(" ", "").lower():
                return True
    return False


def _resolve_font() -> str:
    """利用可能な日本語フォントを解決する。見つからない場合は Noto Sans JP を返す。"""
    for candidate in _JA_FONT_CANDIDATES:
        if _system_font_exists(candidate):
            return candidate
    return "Noto Sans JP"


def _set_run_font(run, font_name: str, size: int, color: str, bold: bool = False) -> None:
    """1 つのテキストランにフォント・サイズ・色を設定する。"""
    run.font.name = font_name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)

    # 東アジアフォントも同じフォント名に設定し、日本語文字化けを抑える
    rPr = run.font._rPr
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = rPr.makeelement(qn("a:ea"))
        rPr.append(ea)
    ea.set("typeface", font_name)


def _set_text_frame_text(
    text_frame,
    text: str,
    font_name: str,
    size: int,
    color: str,
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
) -> None:
    """テキストフレームをクリアして新しいテキストを設定する。"""
    text_frame.clear()
    p = text_frame.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    _set_run_font(run, font_name, size, color, bold=bold)


def _add_text_box(
    slide: Slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_name: str,
    size: int,
    color: str,
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
) -> None:
    """スライドにテキストボックスを追加する。"""
    shape = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    tf.auto_size = None  # 自動サイズ調整は無効化
    _set_text_frame_text(tf, text, font_name, size, color, bold=bold, align=align)


def _add_bullets(
    slide: Slide,
    left: float,
    top: float,
    width: float,
    height: float,
    bullets: list[str],
    font_name: str,
    size: int,
    color: str,
) -> None:
    """箇条書きテキストボックスを追加する。"""
    shape = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    tf.clear()
    for idx, bullet in enumerate(bullets):
        if idx == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.level = 0
        p.text = f"• {bullet}"
        p.font.name = font_name
        p.font.size = Pt(size)
        p.font.color.rgb = RGBColor.from_string(color)
        # 箇条書きの東アジアフォントも設定
        for run in p.runs:
            _set_run_font(run, font_name, size, color)


def _add_image_with_aspect_ratio(
    slide: Slide,
    image_path: Path,
    left: float,
    top: float,
    max_width: float,
    max_height: float,
) -> None:
    """画像をアスペクト比を保ってスライドに配置する。"""
    from PIL import Image as PILImage

    with PILImage.open(image_path) as img:
        orig_width, orig_height = img.size

    max_w_emu = Inches(max_width)
    max_h_emu = Inches(max_height)
    orig_w_emu = Emu(orig_width * 914400 // 72)  # 1 inch = 72 pt = 914400 EMU
    orig_h_emu = Emu(orig_height * 914400 // 72)

    # アスペクト比を保ちつつ収まるサイズを計算
    scale_w = max_w_emu / orig_w_emu
    scale_h = max_h_emu / orig_h_emu
    scale = min(scale_w, scale_h)

    new_width = orig_w_emu * scale
    new_height = orig_h_emu * scale

    # 中央揃え
    left_emu = Inches(left) + (max_w_emu - new_width) / 2
    top_emu = Inches(top) + (max_h_emu - new_height) / 2

    slide.shapes.add_picture(
        str(image_path),
        left_emu,
        top_emu,
        width=new_width,
        height=new_height,
    )


def _layout_for(slide_layout: LayoutEnum, theme: Theme, template_prs: Presentation) -> object:
    """テーマとレイアウト種別に応じたテンプレートレイアウトを返す。"""
    mapping = {
        LayoutEnum.TITLE: 0,
        LayoutEnum.CONTENT: 1,
        LayoutEnum.SECTION: 2,
        LayoutEnum.TWO_COLUMN: 3,
        LayoutEnum.CLOSING: 5,
        LayoutEnum.IMAGE_FOCUS: 6,
    }
    idx = mapping.get(slide_layout, 1)
    layouts = template_prs.slide_layouts
    if idx < len(layouts):
        return layouts[idx]
    return layouts[1]


def _build_title_slide(slide: Slide, slide_schema, theme: Theme, font_name: str) -> None:
    """title レイアウトのスライドを構築する。"""
    subtitle = ""
    if slide_schema.bullets:
        subtitle = slide_schema.bullets[0]
    _add_text_box(
        slide, 0.75, 2.0, 12.0, 1.5,
        slide_schema.title, font_name, 40, theme.primary, bold=True
    )
    if subtitle:
        _add_text_box(
            slide, 0.75, 3.75, 12.0, 1.0,
            subtitle, font_name, 20, theme.text
        )


def _build_section_slide(slide: Slide, slide_schema, theme: Theme, font_name: str) -> None:
    """section レイアウトのスライドを構築する。"""
    _add_text_box(
        slide, 0.75, 2.75, 12.0, 1.5,
        slide_schema.title, font_name, 36, theme.primary, bold=True, align=PP_ALIGN.CENTER
    )


def _build_content_slide(slide: Slide, slide_schema, theme: Theme, font_name: str) -> None:
    """content レイアウトのスライドを構築する。"""
    _add_text_box(
        slide, 0.5, 0.4, 12.5, 0.9,
        slide_schema.title, font_name, 32, theme.primary, bold=True
    )
    if slide_schema.bullets:
        _add_bullets(
            slide, 0.75, 1.5, 12.0, 5.5,
            slide_schema.bullets, font_name, 20, theme.text
        )


def _build_two_column_slide(slide: Slide, slide_schema, theme: Theme, font_name: str) -> None:
    """two_column レイアウトのスライドを構築する。"""
    _add_text_box(
        slide, 0.5, 0.4, 12.5, 0.9,
        slide_schema.title, font_name, 32, theme.primary, bold=True
    )

    # 左カラム：箇条書き
    left_bullets = slide_schema.bullets
    if left_bullets:
        _add_bullets(
            slide, 0.5, 1.5, 5.8, 5.5,
            left_bullets, font_name, 18, theme.text
        )

    # 右カラム：画像または追加テキスト
    if slide_schema.image_path and slide_schema.image_path.exists():
        _add_image_with_aspect_ratio(
            slide, slide_schema.image_path,
            6.7, 1.5, 5.8, 5.5
        )
    elif len(left_bullets) > 0:
        # 画像がない場合は右カラムにも箇条書きの続きや注釈を表示
        _add_text_box(
            slide, 6.7, 1.5, 5.8, 5.5,
            "画像が指定されていません。",
            font_name, 16, "999999", align=PP_ALIGN.CENTER
        )


def _build_image_focus_slide(slide: Slide, slide_schema, theme: Theme, font_name: str) -> None:
    """image_focus レイアウトのスライドを構築する。"""
    _add_text_box(
        slide, 0.5, 0.4, 12.5, 0.8,
        slide_schema.title, font_name, 28, theme.primary, bold=True
    )

    if slide_schema.image_path and slide_schema.image_path.exists():
        _add_image_with_aspect_ratio(
            slide, slide_schema.image_path,
            0.75, 1.4, 11.5, 5.0
        )
    else:
        # 画像がない場合はテキストのみのレイアウトにフォールバック
        if slide_schema.bullets:
            _add_bullets(
                slide, 0.75, 1.5, 11.5, 5.5,
                slide_schema.bullets, font_name, 20, theme.text
            )
        else:
            _add_text_box(
                slide, 0.75, 2.5, 11.5, 2.0,
                "画像が指定されていません。",
                font_name, 20, "999999", align=PP_ALIGN.CENTER
            )

    if slide_schema.bullets:
        caption = slide_schema.bullets[0]
        _add_text_box(
            slide, 0.75, 6.6, 11.5, 0.5,
            caption, font_name, 14, theme.text
        )


def _build_closing_slide(slide: Slide, slide_schema, theme: Theme, font_name: str) -> None:
    """closing レイアウトのスライドを構築する。"""
    _add_text_box(
        slide, 0.75, 2.75, 12.0, 1.5,
        slide_schema.title, font_name, 40, theme.primary, bold=True, align=PP_ALIGN.CENTER
    )
    if slide_schema.bullets:
        _add_text_box(
            slide, 0.75, 4.5, 12.0, 1.0,
            slide_schema.bullets[0], font_name, 20, theme.text, align=PP_ALIGN.CENTER
        )


def _set_slide_notes(slide: Slide, notes_text: str, font_name: str) -> None:
    """スライドのノート（発表原稿）を設定する。"""
    notes_slide = slide.notes_slide
    notes_text_frame = notes_slide.notes_text_frame
    _set_text_frame_text(notes_text_frame, notes_text, font_name, 12, "000000")


def generate_pptx(
    presentation: PresentationSchema,
    theme: str,
    output_path: Path,
) -> Path:
    """Presentation スキーマから .pptx を生成する。

    Args:
        presentation: 生成元の Presentation スキーマ。
        theme: テーマ名（business / academic / simple）。
        output_path: 出力先のパス。

    Returns:
        生成された .pptx のパス。
    """
    theme_obj = get_theme(theme)
    template_path = TEMPLATES_DIR / f"{theme_obj.name}.pptx"

    if not template_path.exists():
        # テンプレートが存在しない場合は空のプレゼンテーションから開始
        prs = Presentation()
        prs.slide_width = SLIDE_WIDTH
        prs.slide_height = SLIDE_HEIGHT
    else:
        prs = Presentation(str(template_path))

    font_name = _resolve_font()

    layout_dispatch = {
        LayoutEnum.TITLE: _build_title_slide,
        LayoutEnum.SECTION: _build_section_slide,
        LayoutEnum.CONTENT: _build_content_slide,
        LayoutEnum.TWO_COLUMN: _build_two_column_slide,
        LayoutEnum.IMAGE_FOCUS: _build_image_focus_slide,
        LayoutEnum.CLOSING: _build_closing_slide,
    }

    for slide_schema in presentation.slides:
        layout = _layout_for(slide_schema.layout, theme_obj, prs)
        slide = prs.slides.add_slide(layout)

        builder = layout_dispatch.get(slide_schema.layout, _build_content_slide)
        builder(slide, slide_schema, theme_obj, font_name)

        if slide_schema.notes:
            _set_slide_notes(slide, slide_schema.notes, font_name)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    return output_path
