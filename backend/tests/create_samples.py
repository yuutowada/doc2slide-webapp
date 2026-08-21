"""テスト用サンプル文書（PDF / Word）を生成するスクリプト。"""

from __future__ import annotations

import pymupdf as fitz
from docx import Document
from docx.shared import Inches
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path


def create_sample_image(path: Path) -> None:
    """サンプル用の画像（簡易グラフ）を生成する。"""
    width, height = 400, 250
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    # 日本語対応フォントがあれば使用
    font_path = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
    try:
        title_font = ImageFont.truetype(font_path, 20)
        label_font = ImageFont.truetype(font_path, 14)
    except OSError:
        title_font = ImageFont.load_default()
        label_font = title_font

    draw.text((width // 2 - 80, 10), "サンプル図：売上推移", fill="black", font=title_font)

    # 簡易棒グラフ
    bars = [("Q1", 120), ("Q2", 180), ("Q3", 150), ("Q4", 210)]
    x0, y0 = 60, 60
    bar_w = 50
    gap = 30
    max_h = 120
    for i, (label, value) in enumerate(bars):
        h = int(value / 250 * max_h)
        x = x0 + i * (bar_w + gap)
        y = y0 + max_h - h
        draw.rectangle([x, y, x + bar_w, y0 + max_h], fill="steelblue")
        draw.text((x + 5, y0 + max_h + 5), label, fill="black", font=label_font)
        draw.text((x + 5, y - 20), str(value), fill="black", font=label_font)

    img.save(path)


def create_sample_pdf(path: Path, image_path: Path) -> None:
    """PyMuPDF Story を使ってサンプル PDF を生成する。"""
    archive = fitz.Archive(str(image_path.parent))
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
      body {{ font-family: sans-serif; font-size: 11pt; line-height: 1.4; }}
      h1 {{ font-size: 22pt; color: #1a1a1a; margin-top: 18pt; }}
      h2 {{ font-size: 16pt; color: #333333; margin-top: 14pt; }}
      h3 {{ font-size: 13pt; color: #444444; margin-top: 12pt; }}
      p {{ margin: 6pt 0; }}
      ul {{ margin: 6pt 0; }}
      li {{ margin: 2pt 0; }}
      table {{ border-collapse: collapse; width: 100%; margin-top: 8pt; }}
      th, td {{ border: 1px solid #666; padding: 4pt; text-align: left; }}
      th {{ background-color: #f2f2f2; }}
      img {{ max-width: 100%; height: auto; margin-top: 8pt; }}
    </style>
    </head>
    <body>
      <h1>Doc2Slide サンプル論文</h1>
      <h2>1. はじめに</h2>
      <p>本論文では、文書からプレゼンテーションを自動生成する Doc2Slide システムについて述べる。</p>
      <p>近年、AI 技術の発展に伴い、大量の文書を要約・可視化するニーズが高まっている。</p>
      <ul>
        <li>文書の構造を自動で解析する。</li>
        <li>重要な図表を抽出する。</li>
        <li>聴衆に合わせた発表原稿を生成する。</li>
      </ul>

      <h2>2. 提案手法</h2>
      <p>提案手法は、以下の 3 段階で構成される。</p>
      <h3>2.1 ドキュメント解析</h3>
      <p>PDF および Word 文書からテキスト、見出し、表、画像を抽出する。</p>
      <h3>2.2 要約・構成抽出</h3>
      <p>抽出した構造を LLM に入力し、スライド構成を生成する。</p>

      <h2>3. 評価</h2>
      <p>実験にはサンプル文書を用い、構造化 JSON の正解率を評価した。</p>
      <table>
        <tr><th>指標</th><th>値</th></tr>
        <tr><td>見出し抽出精度</td><td>0.92</td></tr>
        <tr><td>画像抽出成功率</td><td>0.88</td></tr>
        <tr><td>表抽出成功率</td><td>0.85</td></tr>
      </table>
      <img src="{image_path.name}" />
    </body>
    </html>
    """

    writer = fitz.DocumentWriter(str(path))
    story = fitz.Story(html, archive=archive)
    mediabox = fitz.paper_rect("a4")
    more = 1
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(mediabox)
        story.draw(device)
        writer.end_page()
    writer.close()


def create_sample_docx(path: Path, image_path: Path) -> None:
    """python-docx を使ってサンプル Word 文書を生成する。"""
    doc = Document()

    doc.add_heading("Doc2Slide サンプル企画書", level=1)

    doc.add_heading("1. 背景", level=2)
    doc.add_paragraph("社内の企画書・報告書はPDFやWordで作成されるが、プレゼン資料への変換には多くの工数がかかっている。")
    doc.add_paragraph("競合分析として、以下の課題が挙げられる。")

    bullets = [
        "手作業でのコピー＆ペーストが多い",
        "図表の配置調整に時間がかかる",
        "要旨の整理に経験が必要",
    ]
    for text in bullets:
        doc.add_paragraph(text, style="List Bullet")

    doc.add_heading("2. 目的", level=2)
    doc.add_paragraph("本企画では、文書アップロードからスライドと原稿を自動生成することで、資料作成工数を 50% 削減することを目指す。")

    doc.add_heading("3. 機能", level=2)
    doc.add_heading("3.1 アップロード", level=3)
    doc.add_paragraph("PDF / Word ファイルをドラッグ＆ドロップでアップロードする。")
    doc.add_heading("3.2 自動解析", level=3)
    doc.add_paragraph("テキスト、見出し、表、画像を構造化 JSON として抽出する。")

    doc.add_heading("4. 効果", level=2)
    doc.add_paragraph("導入後の効果を以下に示す。")

    table = doc.add_table(rows=1, cols=2)
    table.style = "Light Grid Accent 1"
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = "項目"
    hdr_cells[1].text = "効果"
    rows = [
        ("資料作成時間", "-50%"),
        ("修正回数", "-30%"),
        ("品質のばらつき", "削減"),
    ]
    for item, effect in rows:
        row_cells = table.add_row().cells
        row_cells[0].text = item
        row_cells[1].text = effect

    doc.add_paragraph("図 1 に本システムの利用イメージを示す。")
    doc.add_picture(str(image_path), width=Inches(3.5))

    doc.save(path)


def main() -> None:
    samples_dir = Path(__file__).parent / "samples"
    samples_dir.mkdir(exist_ok=True)

    image_path = samples_dir / "sample_image.png"
    create_sample_image(image_path)

    create_sample_pdf(samples_dir / "sample_paper.pdf", image_path)
    create_sample_docx(samples_dir / "sample_proposal.docx", image_path)

    print(f"Samples created in {samples_dir}")


if __name__ == "__main__":
    main()
