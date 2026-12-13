#!/usr/bin/env python3
"""見本: 2 倍解像度（512×288）・色数を増やした・奥行きのある断面図（アイソメトリック）のメイン画面。

ゲームには組み込んでいない。見た目を決めるための 1 枚絵を作る。
使い方: python3 tools/mock_iso.py [出力先.png]   （画面のない環境では xvfb-run を前に付ける）
"""

import math
import os
import sys
from pathlib import Path

import pyxel

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "images" / "mock_iso.png"
BG = sys.argv[2] if len(sys.argv) > 2 else "mountain"  # plain / tokyo / city / mountain
W, H = 512, 288

# --- 色（Pyxel の 16 色のうしろに足す）-----------------------------------
PALETTE = {
    "sky0": 0x7fbfdc, "sky1": 0x9fd0e4, "sky2": 0xc2e2ee, "sky3": 0xe4f2f5,
    "mtn0": 0x7d9cb0, "mtn1": 0x5f8197, "snow": 0xf4f8fa,
    "tree0": 0x24503a, "tree1": 0x2f6a47, "tree2": 0x4a8f52, "grass0": 0x5d9a4f, "grass1": 0x77b35c,
    "cedar0": 0x8a4f26, "cedar1": 0xb26a33, "cedar2": 0xd08a48, "cedar3": 0xe8ac6a, "cedar4": 0xf3c78e,
    "deck0": 0x6e4e33, "deck1": 0x8f6844, "deck2": 0xb08458,
    "tile0": 0x7f9aa6, "tile1": 0xb9ccd4, "tile2": 0xdfeaee, "tile3": 0xf5f9fa,
    "water0": 0x1d6fa8, "water1": 0x2f93c9, "water2": 0x6cc3e8, "water3": 0xb8e6f7,
    "wall0": 0xc9b48f, "wall1": 0xe2d2b2, "wall2": 0xf1e6cf, "cap": 0xfff8ea,
    "floor0": 0x4a3324, "floor1": 0x5c4130, "floor2": 0x6d4f3b,
    "metal0": 0x2c2c33, "metal1": 0x4b4b55, "metal2": 0x7a7a86,
    "stone0": 0x6e6a66, "stone1": 0x9b958e, "stone2": 0xc9c2b8,
    "fire0": 0xe0522b, "fire1": 0xff9a3c, "glow": 0xffd77a,
    "skin0": 0xf6cfae, "skin1": 0xdea47c, "skin2": 0xa46c49,
    "hair0": 0x2a2120, "hair1": 0x6b4527, "hair2": 0xb9b2a8,
    "towel0": 0xf8f6ef, "towel1": 0x5b8fd8, "towel2": 0xe98da6, "towel3": 0x8bc48a,
    "felt0": 0xb89a6c, "felt1": 0xdcc296, "hatred": 0xc4513c,
    "noren0": 0x223f77, "noren1": 0x34599c,
    "staff": 0x2e6e8e, "line": 0x2a1d17, "shadow": 0x3a2a20,
    "ui0": 0x1d2027, "ui1": 0x2c3340, "ui2": 0x3d5079, "ui3": 0x5674ad,
    "text": 0xf6f4ee, "gold": 0xffd25a, "pink": 0xff8fa3, "lime": 0x9be564, "red": 0xd9473c,
    "bottle0": 0xf2a33a, "bottle1": 0x67c0e0, "fridge": 0xe9eef2, "plant0": 0x3c7d46, "plant1": 0x5aa95a,
    "pot": 0xb5653b, "sofa0": 0x6f4a8a, "sofa1": 0x8c65a8, "rope": 0xd9c08f,
    # 背景の見比べ用
    "dark0": 0x1e1c1f, "dark1": 0x2a272b, "dark2": 0x37333a, "dark3": 0x46414a,
    "night0": 0x1a2342, "night1": 0x2b3560, "night2": 0x4a4479, "night3": 0x8a5a7f, "dusk": 0xd98a6a,
    "bldg0": 0x1f2438, "bldg1": 0x2b3150, "bldg2": 0x3a4266, "win0": 0xffd98a, "win1": 0x9fd8ff,
    "asph0": 0x3b3d44, "asph1": 0x4b4e57, "asph2": 0x5e626c,
    "day0": 0xa9d6ec, "day1": 0xc8e6f2, "day2": 0xe6f4f7, "roof0": 0x8a4b3c, "roof1": 0x4f6a85,
    "house0": 0xe8dcc6, "house1": 0xcbbfa8, "field0": 0x8fbf6a, "field1": 0xa6cf7d, "road": 0xb9b3a6,
    "haze0": 0xa7c3d2, "haze1": 0x8eaec0, "meadow0": 0x7fae6a, "meadow1": 0x93bf78,
}
C = {}


def setup_palette():
    base = list(pyxel.colors)[:16]
    for i, (name, rgb) in enumerate(PALETTE.items()):
        C[name] = 16 + i
        base.append(rgb)
    pyxel.colors[:] = base


# --- アイソメトリックの座標 -----------------------------------------------
TW, TH = 12, 6           # タイル半分の幅・高さ（1 タイル = 24×12 px）
GW, GD = 20, 11          # 建物の広さ（x 方向 20、y 方向 11 タイル）
OX = W // 2 - (GW - GD) * TW // 2
OY = 98
WALL_H = 66              # 奥の壁の高さ
CUT_H = 14               # 手前の仕切り壁は低く切って中を見せる


def iso(x, y, z=0):
    return OX + (x - y) * TW, OY + (x + y) * TH - z


def quad(a, b, c_, d, col):
    pyxel.tri(*a, *b, *c_, col)
    pyxel.tri(*a, *c_, *d, col)


def line3(p, q, col):
    pyxel.line(*p, *q, col)


def floor_rect(x0, y0, x1, y1, col, z=0):
    quad(iso(x0, y0, z), iso(x1, y0, z), iso(x1, y1, z), iso(x0, y1, z), col)


def box(x0, y0, x1, y1, z0, h, top, left, right, edge=None):
    """直方体。見える 3 面（上・左手前・右手前）を塗る。"""
    z1 = z0 + h
    quad(iso(x0, y1, z0), iso(x1, y1, z0), iso(x1, y1, z1), iso(x0, y1, z1), left)    # y=y1 の面
    quad(iso(x1, y0, z0), iso(x1, y1, z0), iso(x1, y1, z1), iso(x1, y0, z1), right)   # x=x1 の面
    quad(iso(x0, y0, z1), iso(x1, y0, z1), iso(x1, y1, z1), iso(x0, y1, z1), top)
    if edge is not None:
        for a, b in (((x0, y1, z1), (x1, y1, z1)), ((x1, y0, z1), (x1, y1, z1)),
                     ((x1, y1, z0), (x1, y1, z1))):
            line3(iso(*a), iso(*b), edge)


def wall_y(y, x0, x1, h, col, z0=0):
    """y = 一定 の面（手前の左下を向く）。"""
    quad(iso(x0, y, z0), iso(x1, y, z0), iso(x1, y, z0 + h), iso(x0, y, z0 + h), col)


def wall_x(x, y0, y1, h, col, z0=0):
    """x = 一定 の面（手前の右下を向く）。"""
    quad(iso(x, y0, z0), iso(x, y1, z0), iso(x, y1, z0 + h), iso(x, y0, z0 + h), col)


def cut_wall_y(y, x0, x1, gaps=()):
    """手前の仕切り壁（低く切ったもの）。gaps は出入口の x の範囲。"""
    spans, start = [], x0
    for g0, g1 in gaps:
        spans.append((start, g0))
        start = g1
    spans.append((start, x1))
    for a, b in spans:
        box(a, y - 0.25, b, y, 0, CUT_H, C["cap"], C["wall1"], C["wall0"], C["wall0"])


def cut_wall_x(x, y0, y1, gaps=(), cols=("cap", "wall1", "wall0")):
    spans, start = [], y0
    for g0, g1 in gaps:
        spans.append((start, g0))
        start = g1
    spans.append((start, y1))
    for a, b in spans:
        box(x - 0.25, a, x, b, 0, CUT_H, C[cols[0]], C[cols[1]], C[cols[2]], C[cols[2]])


# --- 背景 ---------------------------------------------------------------
def tree(x, y, s=1.0):
    pyxel.rect(x - 1, y - 4, 3, 6, C["cedar0"])
    for k in range(4):
        w = int((12 - k * 2.5) * s)
        ty = y - 4 - k * int(7 * s)
        pyxel.tri(x - w, ty, x + w, ty, x, ty - int(12 * s), C["tree0" if k % 2 else "tree1"])
    pyxel.tri(x - 3, y - 4 - 3 * int(7 * s), x + 1, y - 4 - 3 * int(7 * s), x, y - 18 - 3 * int(7 * s), C["tree2"])


def bands(colors, y0, y1):
    """y0〜y1 を色の帯で塗る（境目は 1 行おきにまぜる）。"""
    n = len(colors)
    for y in range(y0, y1):
        t = (y - y0) * n / (y1 - y0)
        k = min(n - 1, int(t))
        col = colors[k]
        if k < n - 1 and t - k > 0.8 and y % 2:
            col = colors[k + 1]
        pyxel.line(0, y, W - 1, y, C[col])


def ground_shadow(col):
    """建物の下の影（地面に落ちる）。"""
    pts = [iso(-0.8, -0.8), iso(GW + 0.8, -0.8), iso(GW + 0.8, GD + 0.8), iso(-0.8, GD + 0.8)]
    quad(*[(x, y + 6) for x, y in pts], C[col])


def bg_plain():
    """建物だけを見せる。暗い無地に、うっすら床の影。"""
    bands(("dark3", "dark2", "dark1", "dark0"), 0, H)
    ground_shadow("dark0")


def bg_tokyo():
    """東京: 夕暮れのビル街。窓に明かりがともる。"""
    bands(("night0", "night1", "night2", "night3", "dusk"), 0, 190)
    for i, (x, w, h) in enumerate(((0, 40, 120), (36, 30, 150), (62, 46, 96), (104, 28, 132), (130, 52, 84),
                                   (360, 44, 110), (400, 26, 160), (424, 50, 100), (470, 42, 140))):
        top = 190 - h
        pyxel.rect(x, top, w, h, C["bldg1" if i % 2 else "bldg0"])
        pyxel.line(x, top, x + w - 1, top, C["bldg2"])
        for wy in range(top + 6, 186, 8):
            for wx in range(x + 4, x + w - 4, 7):
                if (wx * 7 + wy * 13 + i) % 5 < 2:
                    pyxel.rect(wx, wy, 3, 4, C["win0" if (wx + wy) % 3 else "win1"])
    pyxel.rect(408, 22, 2, 8, C["red"])  # 屋上の赤いランプ
    # ビルの足もとの歩道（車道は奥のビルの前を通る。店の下には通さない）
    pyxel.rect(0, 186, W, 8, C["asph0"])
    for x in range(0, W, 24):
        pyxel.line(x, 190, x + 10, 190, C["asph2"])
    bands(("asph2", "asph1"), 194, H)  # 店の前は石畳の広場
    for y in range(198, H, 8):
        for x in range((y // 8 % 2) * 8, W, 16):
            pyxel.line(x, y, x + 6, y, C["asph1"])
    ground_shadow("asph0")


def bg_city():
    """地方都市: 昼の住宅地。低い家並みと電柱。"""
    bands(("day0", "day1", "day2"), 0, 180)
    for i, x in enumerate(range(-10, W, 46)):
        if 120 < x < 400:
            continue
        top = 150 + (i * 7) % 12
        pyxel.rect(x, top, 38, 186 - top, C["house0" if i % 2 else "house1"])
        pyxel.tri(x - 4, top, x + 42, top, x + 19, top - 16, C["roof0" if i % 3 else "roof1"])
        pyxel.rect(x + 8, top + 8, 7, 6, C["win1"])
        pyxel.rect(x + 22, top + 8, 7, 6, C["win1"])
    # 電柱と電線: 店の右の家並みの前だけに立てる（電線が店の中を通らないように）
    for x in (452, 508):
        pyxel.rect(x, 120, 3, 70, C["stone0"])
        pyxel.rect(x - 8, 126, 19, 2, C["stone0"])
    pyxel.line(453, 127, 509, 127, C["line"])
    pyxel.line(453, 131, 509, 132, C["line"])
    pyxel.rect(0, 186, W, 8, C["road"])  # 家並みの前の道（店より奥）
    bands(("field1", "field0"), 194, H)
    ground_shadow("field0")


def bg_mountain():
    """山あい: かすんだ山と、少しの木。建物より目立たないよう色を薄く。"""
    bands(("sky1", "sky2", "sky3"), 0, 150)
    for x in range(W):
        h1 = 46 + 14 * math.sin(x / 53) + 6 * math.sin(x / 17 + 1)
        h2 = 30 + 10 * math.sin(x / 37 + 2) + 4 * math.sin(x / 11)
        pyxel.line(x, 150 - h1, x, 190, C["haze0"])
        if h1 > 58:
            pyxel.line(x, 150 - h1, x, 150 - h1 + (h1 - 58) // 2, C["snow"])
        pyxel.line(x, 175 - h2, x, 190, C["haze1"])
    bands(("meadow1", "meadow0"), 186, H)
    # 木は手前の草地に生やす（遠くの山には描かない）。手前ほど大きく
    for x, y, s in ((60, 200, 0.8), (26, 222, 1.0), (448, 204, 0.8), (488, 230, 1.1)):
        tree(x, y, s)
    ground_shadow("meadow0")


BACKGROUNDS = {"plain": bg_plain, "tokyo": bg_tokyo, "city": bg_city, "mountain": bg_mountain}


# --- 人 -----------------------------------------------------------------
def person(sx, sy, skin="skin0", hair="hair0", towel="towel0", pose="stand", hat=None, face=1):
    """足もとが (sx, sy)。高さ約 22 px。pose: stand / sit / lie / bath"""
    sk, hr, tw = C[skin], C[hair], C[towel]
    if pose == "bath":  # 湯の中: 頭と肩だけ
        pyxel.elli(sx - 5, sy - 4, 11, 5, C["water1"])
        pyxel.rect(sx - 4, sy - 7, 9, 4, sk)
        pyxel.circ(sx, sy - 11, 4, sk)
        pyxel.rect(sx - 4, sy - 16, 9, 3, hr)
        pyxel.rect(sx - 4, sy - 14, 2, 3, hr)
        pyxel.line(sx - 5, sy - 4, sx + 5, sy - 4, C["water3"])
        return
    if pose == "lie":  # 外気浴のイスで寝そべる（右上に頭）
        pyxel.line(sx - 10, sy, sx + 7, sy - 6, sk)
        pyxel.line(sx - 10, sy + 1, sx + 7, sy - 5, sk)
        pyxel.rect(sx - 3, sy - 6, 8, 5, tw)
        pyxel.circ(sx + 9, sy - 9, 4, sk)
        pyxel.rect(sx + 7, sy - 14, 7, 3, hr)
        return
    legs = 8 if pose == "stand" else 4
    top = sy - legs - 9
    if pose == "stand":
        pyxel.rect(sx - 3, sy - legs, 2, legs, sk)
        pyxel.rect(sx + 1, sy - legs, 2, legs, sk)
    else:  # 座る: ひざを前に
        pyxel.rect(sx - 3, sy - legs, 7, 2, sk)
        pyxel.rect(sx - 3 + 6 * face, sy - legs, 2, legs, sk)
    pyxel.rect(sx - 4, top, 9, 9, sk)                 # 胴
    pyxel.rect(sx - 4, sy - legs - 4, 9, 5, tw)       # 腰のタオル
    pyxel.line(sx - 4, sy - legs - 4, sx + 4, sy - legs - 4, C["towel0"] if towel != "towel0" else C["tile1"])
    pyxel.rect(sx - 6, top + 1, 2, 6, sk)             # 腕
    pyxel.rect(sx + 5, top + 1, 2, 6, sk)
    pyxel.circ(sx, top - 4, 4, sk)                    # 頭
    pyxel.pset(sx + 2 * face, top - 4, C["line"])     # 目
    if hat:  # サウナハット
        pyxel.circ(sx, top - 8, 4, C[hat])
        pyxel.rect(sx - 4, top - 8, 9, 3, C[hat])
        pyxel.rect(sx - 6, top - 6, 13, 2, C[hat])
    else:
        pyxel.rect(sx - 4, top - 9, 9, 3, hr)
        pyxel.rect(sx - 4 * face - (1 if face > 0 else 0), top - 7, 2, 3, hr)


def staff(sx, sy):
    pyxel.rect(sx - 4, sy - 17, 9, 9, C["staff"])  # はっぴ
    pyxel.line(sx - 4, sy - 17, sx + 4, sy - 9, C["towel0"])
    pyxel.rect(sx - 6, sy - 16, 2, 6, C["skin0"])
    pyxel.rect(sx + 5, sy - 16, 2, 6, C["skin0"])
    pyxel.circ(sx, sy - 21, 4, C["skin0"])
    pyxel.rect(sx - 4, sy - 26, 9, 3, C["hair1"])
    pyxel.rect(sx - 5, sy - 22, 11, 2, C["towel0"])  # はちまき


def bubble(sx, sy, text, font, col="text", bg="ui2"):
    tw = font.text_width(text)
    x, y = sx - tw // 2 - 4, sy - 17
    pyxel.rect(x + 1, y, tw + 7, 15, C[bg])
    pyxel.rect(x, y + 1, tw + 9, 13, C[bg])
    pyxel.tri(sx - 3, y + 14, sx + 3, y + 14, sx, y + 18, C[bg])
    pyxel.text(x + 5, y + 2, text, C[col], font)


# --- 施設 ---------------------------------------------------------------
def sauna_room(font):
    # 奥の壁: 杉の板張り
    wall_x(0, 0, 6, WALL_H, C["cedar2"])
    wall_y(0, 0, 6, WALL_H, C["cedar3"])
    for z in range(6, WALL_H, 6):
        line3(iso(0, 0, z), iso(0, 6, z), C["cedar1"])
        line3(iso(0, 0, z), iso(6, 0, z), C["cedar2"])
    floor_rect(0, 0, 6, 6, C["cedar1"])
    for i in range(1, 12):
        line3(iso(i / 2, 0), iso(i / 2, 6), C["cedar0"])  # すのこ
    # ひな壇（3 段。奥ほど高くて熱い）
    for k, (x0, h) in enumerate(((0, 30), (1.3, 20), (2.6, 10))):
        box(x0, 0.4, x0 + 1.3, 5.2, 0, h, C["cedar4"], C["cedar2"], C["cedar1"], C["cedar0"])
    # 12 分計と温度計
    cx, cy = iso(3.2, 0, 52)
    pyxel.circ(cx, cy, 6, C["towel0"])
    pyxel.circb(cx, cy, 6, C["line"])
    pyxel.line(cx, cy, cx, cy - 5, C["red"])
    pyxel.line(cx, cy, cx + 3, cy + 2, C["line"])
    tx, ty = iso(4.8, 0, 58)
    pyxel.rect(tx - 9, ty, 19, 12, C["line"])
    pyxel.text(tx - 7, ty + 1, "96℃", C["fire1"], font)
    # 照明（壁の上の暖かい光）
    lx, ly = iso(0, 3, 54)
    pyxel.rect(lx - 3, ly - 2, 7, 5, C["glow"])
    pyxel.circb(lx, ly, 7, C["cedar4"])
    # ストーブ（石を積んだもの）と木の柵
    box(4.4, 4.0, 5.6, 5.4, 0, 18, C["metal1"], C["metal0"], C["metal1"], C["metal0"])
    for i in range(9):
        sx, sy = iso(4.5 + (i % 3) * 0.38, 4.1 + (i // 3) * 0.42, 20 + (i * 7) % 4)
        pyxel.circ(sx, sy, 2, C["stone1" if i % 2 else "stone2"])
    fx, fy = iso(5.0, 5.4, 6)
    pyxel.rect(fx - 4, fy - 3, 8, 5, C["fire0"])
    pyxel.rect(fx - 2, fy - 2, 4, 3, C["fire1"])
    box(4.2, 5.55, 5.8, 5.7, 0, 12, C["cedar3"], C["cedar2"], C["cedar1"])
    f = pyxel.frame_count
    for i in range(10):  # ロウリュの湯気
        sx, sy = iso(5.0, 4.7, 26 + (i * 9 + f) % 40)
        pyxel.pset(sx + int(4 * math.sin(i + f / 7)), sy, C["towel0" if i % 3 else "stone2"])
    # 客（段に座る。ハットの人もいる）
    for x, y, h, sk, hr, tw, hat in ((0.6, 1.4, 30, "skin0", "hair0", "towel0", "felt1"),
                                     (0.6, 3.4, 30, "skin1", "hair1", "towel1", None),
                                     (1.9, 2.4, 20, "skin0", "hair2", "towel0", "hatred"),
                                     (3.2, 1.2, 10, "skin2", "hair0", "towel3", None),
                                     (1.9, 4.4, 20, "skin1", "hair0", "towel2", "felt0")):
        sx, sy = iso(x, y, h)
        person(sx, sy, sk, hr, tw, "sit", hat)
    # 汗のしずく
    sx, sy = iso(0.6, 1.4, 30)
    pyxel.pset(sx + 6, sy - 20, C["water2"])
    pyxel.pset(sx + 7, sy - 18, C["water2"])


def bath_room(font):
    wall_y(0, 6, 13, WALL_H, C["tile2"])
    for z in range(0, WALL_H, 8):
        line3(iso(6, 0, z), iso(13, 0, z), C["tile1"])
    for i in range(12, 26):
        line3(iso(i / 2, 0, 0), iso(i / 2, 0, WALL_H), C["tile1"])
    floor_rect(6, 0, 13, 6, C["tile1"])
    for i in range(13, 26):
        line3(iso(i / 2, 0), iso(i / 2, 6), C["tile0"])
    for j in range(1, 12):
        line3(iso(6, j / 2), iso(13, j / 2), C["tile0"])
    # シャワー（奥の壁）
    for x in (7.0, 8.6, 10.2, 11.8):
        hx, hy = iso(x, 0, 40)
        pyxel.rect(hx - 1, hy, 2, 14, C["metal2"])
        pyxel.rect(hx - 3, hy - 2, 6, 3, C["metal1"])
        mx, my = iso(x, 0, 28)
        pyxel.rect(mx - 4, my - 6, 8, 6, C["tile3"])  # 鏡
        pyxel.rectb(mx - 4, my - 6, 8, 6, C["tile0"])
        box(x - 0.3, 0.6, x + 0.3, 1.0, 0, 5, C["towel1"], C["noren0"], C["noren1"])  # 風呂いす
    # 水風呂（ふちの高い、タイル張り）
    box(7.0, 2.0, 11.6, 5.4, 0, 12, C["tile3"], C["tile1"], C["tile0"], C["tile0"])
    floor_rect(7.35, 2.35, 11.25, 5.05, C["water1"], 11)
    for i in range(6):
        a, b = iso(7.8 + i * 0.6, 2.8 + (i % 3) * 0.8, 11)
        pyxel.line(a, b, a + 7, b, C["water3"] if i % 2 else C["water2"])
    sx, sy = iso(11.0, 2.0, 30)  # 注ぎ口から落ちる水
    pyxel.rect(sx - 3, sy - 2, 7, 3, C["metal1"])
    for k in range(10):
        pyxel.pset(sx + (k % 2), sy + 2 + k * 2 - (pyxel.frame_count % 2), C["water3"])
    px, py = iso(8.4, 3.8, 11)
    person(px, py, "skin1", "hair0", pose="bath")
    px, py = iso(10.0, 4.4, 11)
    person(px, py, "skin0", "hair2", pose="bath")
    tx, ty = iso(9.4, 0, 52)  # 水温の札（奥の壁）
    pyxel.rect(tx - 11, ty, 23, 13, C["noren0"])
    pyxel.text(tx - 8, ty + 1, "14℃", C["water3"], font)


def deck(font):
    floor_rect(13, 0, GW, GD, C["deck1"])
    for i in range(27, GW * 2):
        line3(iso(i / 2, 0), iso(i / 2, GD), C["deck0"])
    # 低い木の柵（奥）
    for x in range(13, GW + 1):
        a = iso(x, 0, 0)
        pyxel.line(a[0], a[1], a[0], a[1] - 18, C["deck0"])
    line3(iso(13, 0, 18), iso(GW, 0, 18), C["deck2"])
    line3(iso(13, 0, 10), iso(GW, 0, 10), C["deck2"])
    for y in range(0, GD + 1):
        a = iso(GW, y, 0)
        pyxel.line(a[0], a[1], a[0], a[1] - 18, C["deck0"])
    line3(iso(GW, 0, 18), iso(GW, GD, 18), C["deck2"])
    # 鉢植え
    for x, y in ((14.0, 0.6), (19.2, 5.6)):
        box(x - 0.35, y - 0.35, x + 0.35, y + 0.35, 0, 8, C["pot"], C["cedar0"], C["pot"])
        sx, sy = iso(x, y, 8)
        pyxel.circ(sx, sy - 6, 6, C["plant0"])
        pyxel.circ(sx - 3, sy - 9, 4, C["plant1"])
    # ととのいイス（寝そべる）と客
    chairs = ((15.0, 1.6, "skin0", "hair0", "towel0"), (17.4, 1.6, "skin1", "hair1", "towel1"),
              (15.0, 4.2, None, None, None), (17.4, 4.2, "skin2", "hair0", "towel3"),
              (15.0, 6.8, "skin0", "hair2", "towel2"), (17.4, 6.8, None, None, None))
    for x, y, sk, hr, tw in chairs:
        box(x - 0.9, y - 0.3, x + 0.9, y + 0.3, 3, 2, C["towel0"], C["metal2"], C["metal1"])
        for lx in (x - 0.8, x + 0.8):
            a = iso(lx, y + 0.3, 0)
            pyxel.line(a[0], a[1], a[0], a[1] - 3, C["metal1"])
        a, b = iso(x + 0.9, y - 0.3, 5), iso(x + 1.5, y - 0.3, 14)  # 背もたれ
        pyxel.line(*a, *b, C["metal1"])
        if sk:
            sx, sy = iso(x - 0.1, y, 6)
            person(sx, sy, sk, hr, tw, "lie")
    sx, sy = iso(17.4, 1.6, 6)
    bubble(sx + 6, sy - 12, "ととのった！", font, "gold", "ui1")


def lobby(font):
    floor_rect(0, 6, 13, GD, C["floor1"])
    for i in range(1, 26):
        line3(iso(i / 2, 6), iso(i / 2, GD), C["floor0"])
    wall_x(0, 6, GD, WALL_H, C["wall2"])
    for z in (WALL_H - 1, 10):
        line3(iso(0, 6, z), iso(0, GD, z), C["wall0"])
    # 店の看板（左の壁）: ロゴ
    cx, cy = iso(0, 8.4, 60)  # 壁からつり下げた看板
    bw = font.text_width("THE SAUNA") + 30
    pyxel.line(cx - bw // 2 + 6, cy - 6, cx - bw // 2 + 6, cy, C["line"])
    pyxel.line(cx + bw // 2 - 6, cy - 6, cx + bw // 2 - 6, cy, C["line"])
    pyxel.rect(cx - bw // 2, cy, bw, 16, C["line"])
    pyxel.rectb(cx - bw // 2 + 1, cy + 1, bw - 2, 14, C["cedar1"])
    lx = cx - bw // 2 + 5
    pyxel.circ(lx + 7, cy + 7, 4, C["gold"])  # ロゴのハット
    pyxel.rect(lx + 3, cy + 7, 9, 3, C["gold"])
    pyxel.rect(lx + 1, cy + 9, 13, 2, C["gold"])
    pyxel.text(lx + 18, cy + 3, "THE SAUNA", C["gold"], font)
    # 下駄箱
    box(0, 6.4, 0.7, 8.6, 0, 30, C["cedar1"], C["cedar0"], C["cedar1"], C["line"])
    for r in range(4):
        for k in range(4):
            a = iso(0.7, 6.55 + k * 0.52, 5 + r * 7)
            pyxel.rect(a[0] - 4, a[1] - 5, 4, 5, C["cedar2"])
            pyxel.pset(a[0] - 2, a[1] - 3, C["gold"])
    # 冷蔵庫（オロポ）
    box(0, 9.3, 0.9, 10.6, 0, 34, C["fridge"], C["tile1"], C["fridge"], C["tile0"])
    for r in range(3):
        for k in range(3):
            a = iso(0.9, 9.5 + k * 0.35, 8 + r * 9)
            pyxel.rect(a[0] - 2, a[1] - 6, 2, 6, C["bottle0" if (r + k) % 2 else "bottle1"])
    # 受付カウンターとのれん
    box(5.5, 7.0, 9.5, 8.0, 0, 16, C["cedar3"], C["cedar1"], C["cedar2"], C["cedar0"])
    sx, sy = iso(7.6, 7.0, 16)
    staff(sx, sy - 2)
    box(6.0, 7.2, 6.8, 7.7, 16, 4, C["red"], C["fire0"], C["red"])  # お会計の箱
    # ソファ
    box(9.8, 9.4, 12.6, 10.4, 0, 8, C["sofa1"], C["sofa0"], C["sofa1"], C["line"])
    box(9.8, 10.1, 12.6, 10.4, 8, 8, C["sofa1"], C["sofa0"], C["sofa1"], C["line"])
    sx, sy = iso(11.0, 9.8, 8)
    person(sx, sy, "skin1", "hair1", "towel1", "sit", face=-1)
    # 客（受付にならぶ・歩く）
    for x, y, sk, hr, tw, face in ((7.2, 8.6, "skin0", "hair0", "towel0", -1),
                                   (8.6, 9.2, "skin2", "hair1", "towel2", -1),
                                   (3.2, 9.6, "skin1", "hair2", "towel3", 1),
                                   (11.6, 7.0, "skin0", "hair0", "towel1", 1)):
        sx, sy = iso(x, y)
        person(sx, sy, sk, hr, tw, "stand", face=face)
    sx, sy = iso(7.2, 8.6)
    bubble(sx, sy - 26, "+¥900", font, "gold", "ui1")


def building(font):
    # 建物の土台（地面からの厚み）
    quad(iso(0, GD), iso(13, GD), iso(13, GD, -8), iso(0, GD, -8), C["wall0"])
    quad(iso(GW, 0), iso(GW, GD), iso(GW, GD, -8), iso(GW, 0, -8), C["deck0"])
    quad(iso(13, GD), iso(GW, GD), iso(GW, GD, -8), iso(13, GD, -8), C["deck0"])
    # 奥の壁の上端
    line3(iso(0, 0, WALL_H), iso(13, 0, WALL_H), C["cap"])
    line3(iso(0, 0, WALL_H), iso(0, GD, WALL_H), C["cap"])
    sauna_room(font)
    cut_wall_x(6, 0, 6, gaps=((2.2, 3.4),), cols=("cap", "cedar2", "cedar1"))  # サウナと浴室のあいだ（扉）
    bath_room(font)
    cut_wall_x(13, 0, GD, gaps=((2.4, 3.6),))  # 浴室と外気浴のあいだ
    deck(font)
    cut_wall_y(6, 0, 13, gaps=((2.2, 3.4), (10.2, 11.9)))  # 奥の部屋とロビーのあいだ
    lobby(font)


# --- 画面の枠（HUD と操作バー）-------------------------------------------
def hud(font):
    pyxel.rect(0, 0, W, 22, C["ui0"])
    pyxel.line(0, 22, W, 22, C["ui2"])
    items = (("1年目 秋", "text"), ("資金 ¥146,080", "gold"), ("客 25", "text"), ("★4.2", "gold"),
             ("ムシュラン あと4回", "pink"))
    x = 8
    for text, col in items:
        pyxel.text(x, 5, text, C[col], font)
        x += font.text_width(text) + 22


def bar(font):
    y = H - 26
    pyxel.rect(0, y, W, 26, C["ui0"])
    pyxel.line(0, y, W, y, C["ui2"])
    x = 6
    for label in ("経営", "イベント", "建設", "1F"):
        w = font.text_width(label) + 16
        pyxel.rect(x, y + 4, w, 18, C["ui2"])
        pyxel.line(x, y + 4, x + w - 1, y + 4, C["ui3"])
        pyxel.text(x + 8, y + 7, label, C["text"], font)
        x += w + 6
    msg = "サウナ専門施設 人気 7位"
    pyxel.text(x + 30, y + 7, msg, C["lime"], font)
    pyxel.rect(W - 56, y + 4, 50, 18, C["ui2"])
    pyxel.tri(W - 48, y + 8, W - 48, y + 18, W - 40, y + 13, C["text"])
    pyxel.text(W - 34, y + 7, "×1", C["text"], font)


def main():
    pyxel.init(W, H)
    os.chdir(ROOT)
    setup_palette()
    font = pyxel.Font(str(ROOT / "sauna_inc" / "assets" / "umplus_j12r.bdf"))
    small = pyxel.Font(str(ROOT / "sauna_inc" / "assets" / "umplus_j10r.bdf"))
    pyxel.frame_count  # noqa: B018
    BACKGROUNDS[BG]()
    building(small)
    hud(font)
    bar(font)
    save(OUT)
    print(f"saved {OUT}  colors={len(pyxel.colors)}")


def save(path):
    from PIL import Image  # 見本づくり専用。ゲーム本体は Pillow を使わない
    pal = list(pyxel.colors)
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        for x in range(W):
            rgb = pal[pyxel.screen.pget(x, y)]
            px[x, y] = ((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    img.resize((W * 2, H * 2), Image.NEAREST).save(path.with_name(path.stem + "@2x.png"))


if __name__ == "__main__":
    main()
