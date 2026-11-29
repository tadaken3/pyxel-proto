#!/usr/bin/env python3
"""iOS のアイコンと起動画面の絵を作る（Pillow が必要）。絵を変えたいときだけ実行する。

使い方: python3 tools/make_ios_art.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "ios/App/App/Assets.xcassets"
NAVY, PURPLE, TEAL, BROWN, DBLUE = "#2b335f", "#7e2072", "#19959c", "#8b4852", "#395c98"
LBLUE, WHITE, RED, ORANGE, YELLOW, GRAY, CYAN = "#a9c1ff", "#eeeeee", "#d4186c", "#d38441", "#e9c35b", "#a3a3a3", "#7696de"


def cabin(d, ox, oy):
    """64×64 のドット絵: 雪の湖畔のサウナ小屋。"""
    for i in range(26):  # 星
        d.point((ox + (i * 37) % 64, oy + (i * 23) % 30), LBLUE if i % 3 else WHITE)
    d.ellipse((ox + 47, oy + 6, ox + 56, oy + 15), YELLOW)
    d.rectangle((ox, oy + 50, ox + 63, oy + 63), DBLUE)  # 湖
    for i in range(7):
        x = ox + (i * 19) % 56
        d.line((x, oy + 54 + (i * 5) % 9, x + 4, oy + 54 + (i * 5) % 9), CYAN)
    d.rectangle((ox, oy + 47, ox + 50, oy + 50), WHITE)  # 雪
    d.rectangle((ox + 14, oy + 30, ox + 44, oy + 47), BROWN)  # 小屋
    for y in range(oy + 33, oy + 47, 3):
        d.line((ox + 14, y, ox + 44, y), PURPLE)
    d.polygon(((ox + 10, oy + 30), (ox + 48, oy + 30), (ox + 29, oy + 18)), GRAY)
    d.line((ox + 10, oy + 30, ox + 29, oy + 18), WHITE, 2)
    d.line((ox + 48, oy + 30, ox + 29, oy + 18), WHITE, 2)
    d.rectangle((ox + 37, oy + 18, ox + 40, oy + 24), GRAY)  # 煙突
    for k, (sx, sy) in enumerate(((39, 15), (41, 12), (40, 9))):
        d.point((ox + sx, oy + sy), GRAY)
    d.rectangle((ox + 18, oy + 35, ox + 26, oy + 41), YELLOW)  # 窓
    d.line((ox + 22, oy + 35, ox + 22, oy + 41), BROWN)
    d.rectangle((ox + 32, oy + 35, ox + 38, oy + 47), PURPLE)  # ドア
    for tx in (4, 54):  # 木
        d.rectangle((ox + tx + 2, oy + 43, ox + tx + 3, oy + 47), BROWN)
        for k in range(3):
            d.polygon(((ox + tx + 2, oy + 28 + k * 5), (ox + tx - 2 + k, oy + 36 + k * 4),
                       (ox + tx + 7 - k, oy + 36 + k * 4)), TEAL)


def icon():
    small = Image.new("RGB", (64, 64), NAVY)
    cabin(ImageDraw.Draw(small), 0, 0)
    small.resize((1024, 1024), Image.NEAREST).save(ASSETS / "AppIcon.appiconset/AppIcon-512@2x.png")


def splash():
    small = Image.new("RGB", (342, 342), NAVY)  # 2732 / 8。中央だけが、どの画面比でも見える
    cabin(ImageDraw.Draw(small), 139, 139)
    big = small.resize((2736, 2736), Image.NEAREST).crop((2, 2, 2734, 2734))
    for name in ("splash-2732x2732.png", "splash-2732x2732-1.png", "splash-2732x2732-2.png"):
        big.save(ASSETS / "Splash.imageset" / name)


icon()
splash()
print("OK:", ASSETS)
