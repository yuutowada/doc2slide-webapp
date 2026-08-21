"""発表原稿生成サービス。

Presentationスキーマから、スライドごとの自然な日本語原稿を生成する。
LLMを使用せず、ルールベースで確実に原稿を作成する。
"""

from __future__ import annotations

import random

from app.schemas.presentation import LayoutEnum, Presentation, Slide
from app.schemas.script import Script, ScriptSlide

# 話速の目安: 1分あたり300〜400字の中間値（字/秒）
DEFAULT_CHARS_PER_SECOND = 5.8
DEFAULT_SECONDS_PER_SLIDE = 60

# 目標文字数に対する許容範囲
LENGTH_TOLERANCE = 0.15


_OPENING_PHRASES = [
    "まず、",
    "最初に、",
    "本日は",
]

_TRANSIT_PHRASES = [
    "次に、",
    "続いて、",
    "では、",
]

_CLOSING_PHRASES = [
    "以上をまとめると、",
    "最後に、",
    "まとめますと、",
]

# 内容を拡張する際の文接続フレーズ（重複を避けて自然に追加）
_EXPANSION_TEMPLATES = [
    "この点は、本発表を通じて重要なポイントとなります。",
    "これにより、{topic}の全体像がより明確になります。",
    "この内容を踏まえて、次の項目に進みます。",
    "この結果、実務への応用が期待できます。",
    "このような背景から、{topic}の重要性が高まっています。",
    "これらを総合すると、明確な方向性が見えてきます。",
    "この議論は、今後の検討にもつながります。",
    "このトピックは、聴衆の皆様にとって身近な内容です。",
]


def _estimate_seconds(total_minutes: int | None, slide_count: int) -> int:
    """1枚あたりの目安時間（秒）を算出する。"""
    if slide_count <= 0:
        return 0
    if total_minutes is None:
        return DEFAULT_SECONDS_PER_SLIDE
    return int(total_minutes * 60 / slide_count)


def _target_chars(estimated_seconds: int, chars_per_second: float = DEFAULT_CHARS_PER_SECOND) -> int:
    """目安時間に収めるための目標文字数を算出する。"""
    return max(int(estimated_seconds * chars_per_second), 10)


def _title_phrase(title: str, suffix: str = "について") -> str:
    """タイトルに接尾辞を付ける際の重複を防ぐ。"""
    if title.endswith(suffix):
        return title
    return f"{title}{suffix}"


def _join_natural(parts: list[str]) -> str:
    """複数の文を自然な日本語の段落に結合する。"""
    text = "".join(parts)
    text = text.replace("。。", "。")
    text = text.replace("、。", "。")
    text = text.replace(",。", "。")
    text = text.replace("についてについて", "について")
    if text and text[-1] not in {"。", "！", "？", "…"}:
        text += "。"
    return text


def _trim_to_chars(text: str, max_chars: int) -> str:
    """文字数をmax_chars以下に収めるよう、句点で区切ってトリミングする。"""
    if len(text) <= max_chars:
        return text
    sentences = text.split("。")
    result_parts: list[str] = []
    current_len = 0
    for sentence in sentences:
        if not sentence:
            continue
        add_len = len(sentence) + 1  # 句点分
        if current_len + add_len > max_chars and result_parts:
            break
        result_parts.append(sentence + "。")
        current_len += add_len
    return "".join(result_parts)


def _contextual_expand(text: str, topic: str, target_chars: int) -> str:
    """トピックに応じた拡張フレーズを追加し、目標文字数に近づける。"""
    if len(text) >= target_chars:
        return text
    templates = [t.format(topic=topic) for t in _EXPANSION_TEMPLATES]
    random.seed(text)
    used: set[str] = set()
    max_iterations = 50
    while len(text) < target_chars * (1 - LENGTH_TOLERANCE) and max_iterations > 0:
        available = [t for t in templates if t not in used]
        if not available:
            used.clear()
            available = templates
        phrase = random.choice(available)
        used.add(phrase)
        text += phrase
        max_iterations -= 1
    return text


def _adjust_length(text: str, topic: str, target_chars: int) -> str:
    """原稿を目標文字数の許容範囲に収める。"""
    upper_bound = int(target_chars * (1 + LENGTH_TOLERANCE))
    lower_bound = int(target_chars * (1 - LENGTH_TOLERANCE))
    if len(text) > upper_bound:
        return _trim_to_chars(text, upper_bound)
    if len(text) < lower_bound:
        text = _contextual_expand(text, topic, target_chars)
    if len(text) > upper_bound:
        return _trim_to_chars(text, upper_bound)
    return text


def _generate_opening(slide: Slide, estimated_seconds: int) -> str:
    """表紙・導入スライドの原稿を生成する。"""
    target = _target_chars(estimated_seconds)
    title = _title_phrase(slide.title, "について")
    parts = [
        random.choice(_OPENING_PHRASES),
        f"{title}、ご説明させていただきます。",
    ]
    if slide.bullets:
        parts.append(f"本発表では、{slide.bullets[0]}という点を中心に扱います。")
        for bullet in slide.bullets[1:3]:
            parts.append(f"さらに、{bullet}ことにも触れていきます。")
    else:
        parts.append("本発表の概要をお伝えします。")
    text = _join_natural(parts)
    return _adjust_length(text, slide.title, target)


def _generate_section(slide: Slide, estimated_seconds: int) -> str:
    """セクション区切りスライドの原稿を生成する。"""
    target = _target_chars(estimated_seconds)
    parts = [
        random.choice(_TRANSIT_PHRASES),
        f"{slide.title}の項目に進みます。",
    ]
    if slide.bullets:
        parts.append("ここでは、以下の点に焦点を当てます。")
        markers = ["まず、", "続いて、", "さらに、"]
        for idx, bullet in enumerate(slide.bullets[:3]):
            marker = markers[idx] if idx < len(markers) else "また、"
            parts.append(f"{marker}{bullet}という内容を扱います。")
    else:
        parts.append("ここからは、次のトピックについて説明します。")
    text = _join_natural(parts)
    return _adjust_length(text, slide.title, target)


def _generate_closing(slide: Slide, estimated_seconds: int) -> str:
    """締めスライドの原稿を生成する。"""
    target = _target_chars(estimated_seconds)
    closing_phrase = random.choice(_CLOSING_PHRASES)
    # 「まとめ」などのタイトルでは自然な接続にする
    if slide.title in ("まとめ", "まとめと今後の展望"):
        suffix = "では、"
    else:
        suffix = "として、"
    parts = [
        closing_phrase,
        f"{slide.title}{suffix}",
    ]
    if slide.bullets:
        for bullet in slide.bullets[:3]:
            parts.append(bullet)
            parts.append("、")
        parts.append("という内容を改めてお伝えしました。")
    else:
        parts.append("本発表のポイントを整理しました。")
    parts.append("ご清聴、ありがとうございました。")
    text = _join_natural(parts)
    return _adjust_length(text, slide.title, target)


def _generate_content(slide: Slide, estimated_seconds: int) -> str:
    """通常のコンテンツスライドの原稿を生成する。"""
    target = _target_chars(estimated_seconds)
    title = _title_phrase(slide.title, "について")
    parts = [f"{title}説明します。"]
    if slide.bullets:
        for idx, bullet in enumerate(slide.bullets[:5]):
            if idx == 0:
                parts.append(f"まず、{bullet}です。")
            else:
                parts.append(f"次に、{bullet}です。")
            parts.append(f"これは、{bullet}を実現する上で重要なポイントとなります。")
            parts.append(f"この点をしっかり押さえておくことで、全体の理解が深まります。")
    else:
        parts.append("本スライドでは、詳細な内容を提示しています。")
        parts.append("発表を進める上で押さえておきたいポイントです。")
    text = _join_natural(parts)
    return _adjust_length(text, slide.title, target)


def _generate_slide_script(slide: Slide, estimated_seconds: int) -> str:
    """スライドのレイアウトに応じた原稿を生成する。"""
    random.seed(slide.title)
    match slide.layout:
        case LayoutEnum.TITLE:
            return _generate_opening(slide, estimated_seconds)
        case LayoutEnum.SECTION:
            return _generate_section(slide, estimated_seconds)
        case LayoutEnum.CLOSING:
            return _generate_closing(slide, estimated_seconds)
        case _:
            return _generate_content(slide, estimated_seconds)


def generate_script(presentation: Presentation, total_minutes: int | None = None) -> Script:
    """Presentationスキーマから発表原稿を生成する。

    Args:
        presentation: スライド構成を含むPresentationスキーマ。
        total_minutes: 発表の総時間（分）。未指定の場合は1枚60秒を使用。

    Returns:
        スライドごとの原稿とタイムキープ情報を含むScriptスキーマ。
    """
    slide_count = len(presentation.slides)
    if slide_count == 0:
        return Script(title=presentation.title, slides=[], total_seconds=0, total_minutes=0.0)

    base_seconds = _estimate_seconds(total_minutes, slide_count)
    total_seconds = base_seconds * slide_count

    script_slides: list[ScriptSlide] = []
    for slide in presentation.slides:
        content = _generate_slide_script(slide, base_seconds)
        script_slides.append(
            ScriptSlide(
                slide_number=slide.slide_number,
                title=slide.title,
                content=content,
                estimated_seconds=base_seconds,
            )
        )

    return Script(
        title=presentation.title,
        slides=script_slides,
        total_seconds=total_seconds,
        total_minutes=round(total_seconds / 60, 2),
    )


def script_to_markdown(script: Script) -> str:
    """ScriptスキーマをMarkdown形式の文字列に変換する。"""
    lines: list[str] = [
        f"# {script.title}",
        "",
        f"- 総発表時間: {script.total_minutes}分 ({script.total_seconds}秒)",
        f"- スライド枚数: {len(script.slides)}枚",
        "",
    ]
    for s in script.slides:
        lines.extend([
            f"## スライド {s.slide_number}: {s.title}",
            "",
            f"- 目安時間: {s.estimated_seconds}秒",
            "",
            "### 原稿",
            "",
            s.content,
            "",
        ])
    return "\n".join(lines)


def script_to_text(script: Script) -> str:
    """Scriptスキーマをプレーンテキスト形式の文字列に変換する。"""
    lines: list[str] = [
        script.title,
        f"総発表時間: {script.total_minutes}分 ({script.total_seconds}秒)",
        f"スライド枚数: {len(script.slides)}枚",
        "",
    ]
    for s in script.slides:
        lines.extend([
            f"[スライド {s.slide_number}] {s.title}（目安時間: {s.estimated_seconds}秒）",
            s.content,
            "",
        ])
    return "\n".join(lines)
