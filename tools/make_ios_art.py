#!/usr/bin/env python3
"""iOS のアイコンと起動画面の絵を作る（Pillow が必要）。絵を変えたいときだけ実行する。

絵: サウナハットをかぶったカピバラ（温泉の動物）が、ヴィヒタ（白樺の葉の束）を持ってととのう。
64×64 のドット絵を描いて、ドットのまま拡大する。

使い方: python3 tools/make_ios_art.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "ios/App/App/Assets.xcassets"
BG, BG2 = "#f1e6cf", "#e2d2b2"                      # 背景（生成りの壁）
CAPY = ["#5a3d26", "#8f6844", "#b08458", "#c9a27a"]  # カピバラ（濃い → 明るい）
FELT = ["#8c6d45", "#b89a6c", "#dcc296"]             # フェルトのサウナハット
LEAF = ["#2f6a47", "#4a8f52", "#7cc06a"]             # ヴィヒタの葉
STEAM = ["#fffdf6", "#e4dccd"]
STICK, TOWEL, DARK, CHEEK = "#8a4f26", "#f8f6ef", "#2a1d17", "#e98da6"


def _steam(d, ox, oy, pts):
    for x, y, r in pts:
        d.ellipse((ox + x - r, oy + y - r, ox + x + r, oy + y + r), STEAM[0])
        d.ellipse((ox + x - r + 1, oy + y, ox + x + r - 1, oy + y + r), STEAM[1])


def capybara(d, ox, oy):
    """64×64 のドット絵（左上が ox, oy）。"""
    d.ellipse((ox + 4, oy + 30, ox + 60, oy + 74), BG2)            # 足もとの影
    d.ellipse((ox + 12, oy + 32, ox + 54, oy + 68), CAPY[1])       # 体
    d.ellipse((ox + 16, oy + 36, ox + 50, oy + 64), CAPY[2])
    d.rectangle((ox + 14, oy + 52, ox + 50, oy + 56), TOWEL)       # 腰のタオル
    d.line((ox + 14, oy + 56, ox + 50, oy + 56), FELT[2])
    # 頭: 大きな四角い顔。鼻先は幅の広い濃い色、鼻の穴は斜めの切れ目
    d.rounded_rectangle((ox + 14, oy + 16, ox + 50, oy + 46), 10, CAPY[1])
    d.rounded_rectangle((ox + 16, oy + 18, ox + 48, oy + 44), 9, CAPY[2])
    d.ellipse((ox + 13, oy + 15, ox + 19, oy + 21), CAPY[0])       # 耳
    d.ellipse((ox + 45, oy + 15, ox + 51, oy + 21), CAPY[0])
    d.rounded_rectangle((ox + 19, oy + 31, ox + 45, oy + 45), 6, CAPY[1])   # 鼻先
    d.rounded_rectangle((ox + 21, oy + 32, ox + 43, oy + 38), 4, CAPY[0])
    d.line((ox + 26, oy + 34, ox + 28, oy + 36), DARK)             # 鼻の穴
    d.line((ox + 38, oy + 34, ox + 36, oy + 36), DARK)
    d.line((ox + 30, oy + 41, ox + 34, oy + 41), DARK)             # 口
    d.line((ox + 21, oy + 26, ox + 26, oy + 26), DARK)             # ととのって細めた目
    d.line((ox + 38, oy + 26, ox + 43, oy + 26), DARK)
    d.rectangle((ox + 18, oy + 29, ox + 20, oy + 30), CHEEK)
    d.rectangle((ox + 44, oy + 29, ox + 46, oy + 30), CHEEK)
    # フェルトのサウナハット
    d.ellipse((ox + 18, oy + 5, ox + 46, oy + 19), FELT[1])
    d.rectangle((ox + 18, oy + 12, ox + 46, oy + 16), FELT[1])
    d.ellipse((ox + 21, oy + 7, ox + 30, oy + 12), FELT[2])
    d.ellipse((ox + 12, oy + 14, ox + 52, oy + 22), FELT[0])
    d.ellipse((ox + 13, oy + 14, ox + 51, oy + 19), FELT[1])
    # ヴィヒタ
    d.line((ox + 46, oy + 58, ox + 49, oy + 50), STICK, 2)
    for i, (dx, dy) in enumerate(((0, 0), (5, 1), (-3, 3), (3, -3), (7, 5), (-1, -4))):
        d.ellipse((ox + 46 + dx, oy + 44 + dy - 6, ox + 52 + dx, oy + 44 + dy), LEAF[i % 3])
    _steam(d, ox, oy, ((8, 12, 3), (11, 7, 2), (56, 10, 3), (53, 5, 2)))


def icon():
    small = Image.new("RGB", (64, 64), BG)
    capybara(ImageDraw.Draw(small), 0, 0)
    small.resize((1024, 1024), Image.NEAREST).save(ASSETS / "AppIcon.appiconset/AppIcon-512@2x.png")


def splash():
    small = Image.new("RGB", (342, 342), BG)  # 2732 / 8。中央だけが、どの画面比でも見える
    capybara(ImageDraw.Draw(small), 139, 139)
    big = small.resize((2736, 2736), Image.NEAREST).crop((2, 2, 2734, 2734))
    for name in ("splash-2732x2732.png", "splash-2732x2732-1.png", "splash-2732x2732-2.png"):
        big.save(ASSETS / "Splash.imageset" / name)


if __name__ == "__main__":
    icon()
    splash()
