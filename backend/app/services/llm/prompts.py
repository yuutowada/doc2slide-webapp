"""LLM へ送信するプロンプトテンプレート。"""

from __future__ import annotations

import json

from app.schemas.document import Document


SYSTEM_PROMPT = """\
あなたは文書からプレゼンテーション構成を抽出する専門家です。
与えられた文書を基に、タイトル、スライド構成、各スライドの箇条書き、発表原稿、発表目安時間を含む JSON を出力してください。

出力は以下の JSON スキーマに厳密に従ってください。余分な説明文やマークダウンのコードブロックは含めず、JSON のみを出力してください。

{
  "title": "プレゼンテーションタイトル（文字列）",
  "slides": [
    {
      "slide_number": 1,
      "layout": "title | section | content | two_column | image_focus | closing",
      "title": "スライドタイトル",
      "bullets": ["箇条書き1", "箇条書き2"],
      "notes": "このスライドで話す発表原稿",
      "estimated_seconds": 60
    }
  ]
}

レイアウトの用途:
- title: 表紙・タイトルスライド
- section: セクション区切り
- content: タイトル＋箇条書きの通常スライド
- two_column: 2カラム構成
- image_focus: 画像を強調
- closing: まとめ・締め

発表原稿は話し言葉を想定し、スライドのタイトルと箇条書きを自然につなげてください。
estimated_seconds は発表時間を総スライド枚数で割った目安を基本とし、内容の重要度に応じて調整してください。
"""


def document_to_text(document: Document) -> str:
    """Document スキーマを LLM へ渡しやすいプレーンテキストに変換する。"""
    lines: list[str] = []
    lines.append(f"# {document.title}")
    lines.append("")

    for section in document.sections:
        heading_prefix = "#" * section.level
        lines.append(f"{heading_prefix} {section.heading}")
        lines.append("")
        for paragraph in section.paragraphs:
            if paragraph.strip():
                lines.append(paragraph.strip())
        if section.images:
            lines.append("")
            lines.append("[画像]")
            for image in section.images:
                lines.append(f"- {image.filename}")
        lines.append("")

    if document.tables:
        lines.append("## 表")
        for idx, table in enumerate(document.tables, start=1):
            lines.append(f"### 表 {idx}")
            for row in table.rows:
                lines.append(" | ".join(cell or "" for cell in row))
        lines.append("")

    if document.images:
        lines.append("## 文書全体の画像")
        for image in document.images:
            lines.append(f"- {image.filename}")

    return "\n".join(lines)


def build_user_prompt(document: Document, options: dict | None = None) -> str:
    """Document と生成オプションから LLM 用の User Prompt を作成する。"""
    options = options or {}
    slide_count = options.get("slide_count", "未指定（適切に決定）")
    audience = options.get("audience", "未指定")
    duration_minutes = options.get("duration_minutes", "未指定")

    doc_text = document_to_text(document)

    instruction = f"""\
以下の文書を読み込み、プレゼンテーション構成を JSON で出力してください。

【生成条件】
- スライド枚数: {slide_count}
- 対象聴衆: {audience}
- 発表時間: {duration_minutes} 分

【文書内容】
{doc_text}
"""
    return instruction


def build_summary_prompt(section_text: str) -> str:
    """Map-Reduce の「Map」ステップで、各セクションを要約するための User Prompt。"""
    return f"""\
以下はプレゼンテーション元文書の一部です。
この部分の主要なトピック・主張・数字・キーワードを簡潔に要約してください。

{section_text}
"""


def build_reduce_prompt(summaries: list[str], options: dict | None = None) -> str:
    """Map-Reduce の「Reduce」ステップで、要約群からプレゼンテーションを生成する Prompt。"""
    options = options or {}
    slide_count = options.get("slide_count", "未指定（適切に決定）")
    audience = options.get("audience", "未指定")
    duration_minutes = options.get("duration_minutes", "未指定")

    summaries_text = "\n\n---\n\n".join(
        f"【要約 {i + 1}】\n{s}" for i, s in enumerate(summaries)
    )

    return f"""\
以下は文書をセクションごとに要約したものです。
これらを統合して、一貫性のあるプレゼンテーション構成を JSON で出力してください。

【生成条件】
- スライド枚数: {slide_count}
- 対象聴衆: {audience}
- 発表時間: {duration_minutes} 分

【セクション要約】
{summaries_text}
"""


def build_fix_json_prompt(raw_text: str, error_message: str) -> str:
    """JSON パースに失敗した際に、LLM に修正させるための User Prompt。"""
    return f"""\
以下のテキストは JSON としてパースできませんでした。
エラー: {error_message}

テキスト中の JSON 部分だけを取り出し、構文を修正して有効な JSON オブジェクトのみを出力してください。
余分な説明は不要です。

---
{raw_text}
---
"""
