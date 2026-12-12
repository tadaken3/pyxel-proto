"""遊び方の説明書（docs/manual.md）を、HTML と PDF にする。

使い方（リポジトリの直下で）:
  python3 tools/make_manual_pdf.py [出力のフォルダ]
出力: <フォルダ>/manual.html と manual.pdf（フォルダを書かなければ dist/manual/）。
Python の markdown と、Node の playwright（Chromium）が要る。画像は docs/images/manual/ から HTML に埋めこむ。
"""
import base64
import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist" / "manual").resolve()
CSS = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: "IPAGothic", "Hiragino Sans", "Noto Sans JP", sans-serif; font-size: 10.5pt; line-height: 1.75; color: #222; max-width: 780px; margin: 0 auto; padding: 0 12px; }
h1 { font-size: 22pt; border-bottom: 3px solid #c8a24a; padding-bottom: 6px; }
h2 { font-size: 15pt; margin-top: 1.8em; border-left: 6px solid #c8a24a; padding-left: 8px; break-after: avoid; }
h3 { font-size: 12pt; margin-top: 1.3em; break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 0.6em 0; font-size: 9.5pt; break-inside: avoid; }
th, td { border: 1px solid #bbb; padding: 4px 8px; text-align: left; vertical-align: top; }
th { background: #f3ead2; }
img { display: block; width: 78%; margin: 0.6em auto 0.2em; image-rendering: pixelated; border: 1px solid #888; }
p:has(> img) { text-align: center; font-size: 9pt; color: #555; break-inside: avoid; }
code { background: #f2f2f2; padding: 0 3px; }
li { margin: 0.15em 0; }
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    text = (ROOT / "docs" / "manual.md").read_text(encoding="utf-8")
    body = markdown.markdown(text, extensions=["tables", "sane_lists"], tab_length=2)

    def embed(match):  # 画像を埋めこんで、下に説明をつける
        alt, src = match.group(1), match.group(2)
        data = base64.b64encode((ROOT / "docs" / src).read_bytes()).decode()
        return f'<img alt="{alt}" src="data:image/png;base64,{data}">{alt}'
    body = re.sub(r'<img alt="([^"]*)" src="([^"]+)"\s*/?>', embed, body)
    html = f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>THE SAUNA 遊び方</title><style>{CSS}</style></head><body>{body}</body></html>'
    page = OUT / "manual.html"
    page.write_text(html, encoding="utf-8")
    script = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
              f"await p.goto('file://{page}');await p.pdf({{path:'{OUT / 'manual.pdf'}',format:'A4',printBackground:true}});await b.close();}})()")
    subprocess.run(["node", "-e", script], check=True)
    print(page, OUT / "manual.pdf", sep="\n")


if __name__ == "__main__":
    main()
