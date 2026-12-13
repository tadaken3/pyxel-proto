#!/usr/bin/env python3
"""iOS のアイコンと起動画面の絵を作る（Pillow が必要）。絵を変えたいときだけ実行する。

絵: 線画で描いた、サウナ室の断面図（アイソメトリック）。起動画面には、点で書いた「THE SAUNA」も入れる（アイコンは絵だけ）。
3 段のひな壇・石を山盛りにしたストーブ・窓つきのドア・温度計・サウナハット・ヴィヒタ・桶。
色はストーブの火・木の座面・ハット・ヴィヒタの葉・湯気だけ。128×128 で描いて、ドットのまま 8 倍にする。

アイコンは 3 種類（iOS 18 から、ホーム画面の見た目に合わせて切りかわる）:
  通常   = 青焼きの図面（紺に白い線と方眼）。App Store にもこれが出る
  ダーク = 黒地に方眼（ダークモードのホーム画面）
  色合い = ダークの絵を灰色にしたもの（ホーム画面を 1 色に染める設定）
起動画面も通常 / ダークの 2 種類。

使い方:
  python3 tools/make_ios_art.py
      アイコンと起動画面を作り直す
  python3 tools/make_ios_art.py --preview [black|white|blueprint|gold] [mono] [grid] 出力.png
      案を 1 枚だけ描く（mono: 色はストーブの火だけ。grid: 方眼の紙）
"""

import sys

from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "ios/App/App/Assets.xcassets"
THEMES = {  # 線 / 紙（背景と面） / 細い線（板目）
    "black": ("#f2efe8", "#141417", "#3c3c45"),
    "white": ("#1b1b1f", "#ffffff", "#c9c9cf"),
    "blueprint": ("#e6eef8", "#1d3a6b", "#2f5288"),   # 青焼きの図面
    "gold": ("#d8b46a", "#121214", "#3a3226"),        # 黒に金の線
}
MONO = False  # True: 色はストーブの火だけ（ほかは線と紙の色）
GRID = False  # True: 方眼（図面の紙）。青焼きはいつも方眼
GRID_COLORS = {"#1d3a6b": "#24477d", "#141417": "#22222a", "#121214": "#211d18", "#ffffff": "#e6e6ec"}
INK, PAPER, LINE2 = THEMES["black"]
LEAF = ("#2f6a47", "#4a8f52", "#7cc06a")             # ヴィヒタの葉
FIRE, GLOW = "#e0522b", "#ff9a3c"                    # 温度計・ストーブの火
WOOD, FELT, FELT2, STEAM = "#f3c78e", "#dcc296", "#b89a6c", "#9aa3ad"
COLORS = (WOOD, FELT, FELT2, STEAM, LEAF)  # mono で消す色（もとの値）
N = 128                                              # 描く大きさ
TW, TH, ZH = 5.9, 2.95, 5.9                          # 1 マスの半分の幅・高さ、高さ 1 の長さ
W, D, H = 10, 10, 6.0                                # 部屋の幅・奥行き・壁の高さ


class Pen:
    def __init__(self, image, ox, oy):
        self.d = ImageDraw.Draw(image)
        self.ox, self.oy = ox, oy

    def p(self, x, y, z=0):
        return (self.ox + (x - y) * TW, self.oy + (x + y) * TH - z * ZH)

    def poly(self, pts, fill=None, w=1):
        self.d.polygon([self.p(*q) for q in pts], fill=fill or PAPER, outline=INK, width=w)

    def line(self, a, b, col=None, w=1):
        self.d.line([self.p(*a), self.p(*b)], fill=col or INK, width=w)

    def box(self, x0, y0, z0, x1, y1, z1, top=None, w=1):
        """見える 3 面（手前左・手前右・上）。"""
        self.poly(((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)), None, w)
        self.poly(((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), None, w)
        self.poly(((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), top, w)

    def ellipse_at(self, x, y, z, rx, ry, fill=None):
        cx, cy = self.p(x, y, z)
        self.d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=fill or PAPER, outline=INK)
        return cx, cy


def room(pen):
    pen.poly(((0, D, 0), (W, D, 0), (W, D, -0.8), (0, D, -0.8)))       # 床の厚み
    pen.poly(((W, 0, 0), (W, D, 0), (W, D, -0.8), (W, 0, -0.8)))
    pen.poly(((0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)), w=2)        # 床
    for k in range(1, W):                                              # 床の板目
        pen.line((k, 0, 0), (k, D, 0), LINE2)
    pen.poly(((0, 0, 0), (W, 0, 0), (W, 0, H), (0, 0, H)), w=2)        # 奥の壁（板張り）
    pen.poly(((0, 0, 0), (0, D, 0), (0, D, H), (0, 0, H)), w=2)
    for z in (1.5, 3, 4.5):
        pen.line((0, 0, z), (W, 0, z), LINE2)
        pen.line((0, 0, z), (0, D, z), LINE2)
    pen.poly(((-0.5, -0.5, H), (W, -0.5, H), (W, 0, H), (0, 0, H)))    # 壁の厚み
    pen.poly(((-0.5, -0.5, H), (0, 0, H), (0, D, H), (-0.5, D, H)))
    pen.poly(((0, 6.2, 0), (0, 8.6, 0), (0, 8.6, 4.6), (0, 6.2, 4.6)), w=2)   # ドア
    pen.poly(((0, 6.8, 2.4), (0, 8.0, 2.4), (0, 8.0, 3.9), (0, 6.8, 3.9)))     # ドアの窓
    pen.poly(((2.0, 0, 3.4), (3.0, 0, 3.4), (3.0, 0, 5.4), (2.0, 0, 5.4)))     # 温度計
    pen.line((2.5, 0, 3.8), (2.5, 0, 5.0), FIRE)


def stove(pen):
    """奥の角のストーブと、山盛りの石と湯気。"""
    pen.box(0.6, 0.6, 0, 3.0, 3.0, 2.4, w=2)
    pen.poly(((1.0, 3.0, 0.6), (2.6, 3.0, 0.6), (2.6, 3.0, 1.6), (1.0, 3.0, 1.6)), GLOW)  # 火の窓
    for x, y, z in ((1.1, 1.1, 2.6), (2.2, 1.0, 2.6), (1.0, 2.2, 2.6), (2.2, 2.2, 2.6),
                    (1.6, 1.6, 3.4), (1.1, 1.8, 3.2), (2.0, 1.4, 3.3), (1.6, 1.6, 4.1)):
        cx, cy = pen.ellipse_at(x, y, z, 3, 2.4)
        pen.d.point((cx - 1, cy - 1), INK)
    for x, y, z in ((1.3, 1.3, 5.2), (2.0, 1.0, 6.0), (1.2, 1.9, 6.6)):
        cx, cy = pen.p(x, y, z)
        pen.d.arc((cx - 3, cy - 3, cx + 3, cy + 3), 180, 360, fill=STEAM)


def benches(pen):
    """右の壁ぞいの 3 段のひな壇（奥の高い段から描く）。"""
    for y1, z in ((1.9, 4.2), (3.7, 2.8), (5.5, 1.4)):
        pen.box(3.8, y1 - 1.8, 0, 9.9, y1, z, top=WOOD)
        for k in range(4, 10):
            pen.line((k, y1 - 1.8, z), (k, y1, z), LINE2)


def props(pen):
    """いちばん上の段にサウナハット、床に木の桶とひしゃく。"""
    cx, cy = pen.p(7.4, 1.0, 4.2)
    pen.d.ellipse((cx - 8, cy - 4, cx + 8, cy + 1), fill=FELT2, outline=INK)   # つば
    pen.d.ellipse((cx - 5, cy - 9, cx + 5, cy - 1), fill=FELT, outline=INK)    # ハット
    vx, vy = pen.p(6.6, 2.9, 2.8)                                                  # まん中の段にヴィヒタ
    pen.d.line((vx + 4, vy - 1, vx + 11, vy + 3), fill="#8a4f26", width=2)        # 柄
    for i, (dx, dy) in enumerate(((-5, -3), (-1, -5), (-4, 0), (1, -2), (-7, -1), (2, -5), (-2, 1))):
        pen.d.ellipse((vx + dx - 2, vy + dy - 2, vx + dx + 3, vy + dy + 2), fill=LEAF[i % 3])
    bx, by = pen.p(3.0, 6.4, 0)
    pen.d.rectangle((bx - 5, by - 7, bx + 5, by), fill=WOOD, outline=INK)      # 桶
    pen.d.ellipse((bx - 5, by - 9, bx + 5, by - 5), fill=PAPER, outline=INK)
    pen.d.line((bx + 2, by - 8, bx + 8, by - 15), fill=INK, width=1)           # ひしゃく


DOTS = {  # 5×7 のドット文字
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    " ": ("000",) * 7,
}


def dot_title(draw, text, y, size=N, step=2):
    """点で書いた文字（1 点 = 1 ドット、step ドットおき）を、横の真ん中に。"""
    width = sum((len(DOTS[ch][0]) + 1) * step for ch in text) - step
    x = (size - width) // 2
    for ch in text:
        rows = DOTS[ch]
        for r, row in enumerate(rows):
            for k, bit in enumerate(row):
                if bit == "1":
                    draw.point((x + k * step, y + r * step), INK)
        x += (len(rows[0]) + 1) * step


def set_theme(theme, mono=False, grid=False):
    """背景と線の色・色の数・方眼をえらぶ。"""
    global INK, PAPER, LINE2, MONO, GRID, WOOD, FELT, FELT2, STEAM, LEAF
    INK, PAPER, LINE2 = THEMES[theme]
    MONO, GRID = mono, grid or theme == "blueprint"  # 青焼きはいつも方眼
    WOOD, FELT, FELT2, STEAM, LEAF = COLORS
    if MONO:  # 色はストーブの火だけ
        WOOD = FELT = FELT2 = PAPER
        LEAF = (LINE2, LINE2, LINE2)
        STEAM = LINE2


def paper(size):
    """背景（方眼なら方眼を引く）。"""
    image = Image.new("RGB", (size, size), PAPER)
    if GRID:
        d = ImageDraw.Draw(image)
        for k in range(size % 8 // 2, size, 8):
            d.line((k, 0, k, size), fill=GRID_COLORS[PAPER])
            d.line((0, k, size, k), fill=GRID_COLORS[PAPER])
    return image


def art(size=N, title=True):
    """title: 下に「THE SAUNA」を入れる（起動画面）。入れないとき（アイコン）は、部屋をまん中に寄せる。"""
    image = paper(size)
    pen = Pen(image, size // 2, size // 2 - (23 if title else 12))
    room(pen)
    stove(pen)
    benches(pen)
    props(pen)
    if title:
        dot_title(pen.d, "THE SAUNA", size - 15, size)
        if MONO:  # 図面の表題欄のような細い線
            pen.d.line((14, size - 19, size - 15, size - 19), fill=INK)
    return image


def icon_image():
    """アイコンは絵だけ（字は、ホーム画面で角が丸く切られると端が欠けた）。"""
    return art(title=False).resize((1024, 1024), Image.NEAREST)


def splash_image():
    small = paper(342)  # 2732 / 8。中央だけが、どの画面比でも見える
    small.paste(art(), ((342 - N) // 2, (342 - N) // 2))
    return small.resize((2736, 2736), Image.NEAREST).crop((2, 2, 2734, 2734))


def build():
    icons, splashes = ASSETS / "AppIcon.appiconset", ASSETS / "Splash.imageset"
    set_theme("blueprint")  # 通常: 青焼き
    icon_image().save(icons / "AppIcon-512@2x.png")
    light = splash_image()
    set_theme("black", grid=True)  # ダーク: 黒地に方眼
    dark = icon_image()
    dark.save(icons / "AppIcon-dark.png")
    dark.convert("L").convert("RGB").save(icons / "AppIcon-tinted.png")  # 色合い: 灰色（iOS が色をつける）
    dark_splash = splash_image()
    for name in ("splash-2732x2732.png", "splash-2732x2732-1.png", "splash-2732x2732-2.png"):
        light.save(splashes / name)
        dark_splash.save(splashes / name.replace(".png", "-dark.png"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"]:
        set_theme(sys.argv[2], "mono" in sys.argv[3:], "grid" in sys.argv[3:])
        icon_image().save(sys.argv[-1])
    else:
        build()
