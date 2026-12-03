"""図面（青焼き）の絵: 紺の紙に方眼と白い線で、サウナ室の断面図（アイソメトリック）を描く。

アプリのアイコン（tools/make_ios_art.py）と同じ部屋を、Pyxel で実際の画面の解像度に描く。タイトル画面で使う。
"""

import math

import pyxel as px

from view.palette import C


def sheet(w, h, major=32, minor=8):
    """紺の紙と方眼。"""
    px.cls(C["bp0"])
    for k in range(0, max(w, h), minor):
        col = C["bp2"] if k % major == 0 else C["bp1"]
        if k < w:
            px.line(k, 0, k, h - 1, col)
        if k < h:
            px.line(0, k, w - 1, k, col)


class Drawing:
    """部屋の座標 (x, y, 高さ z) → 画面。x は右下、y は左下へのびる。"""

    def __init__(self, ox, oy, tw, th, zh):
        self.ox, self.oy, self.tw, self.th, self.zh = ox, oy, tw, th, zh
        self.ink, self.paper, self.thin = C["bpline"], C["bp0"], C["bp2"]

    def p(self, x, y, z=0):
        return round(self.ox + (x - y) * self.tw), round(self.oy + (x + y) * self.th - z * self.zh)

    def line(self, a, b, col=None):
        px.line(*self.p(*a), *self.p(*b), self.ink if col is None else col)

    def face(self, pts, fill=None, outline=True):
        """4 点の面: 塗って、ふちを線で描く。"""
        q = [self.p(*pt) for pt in pts]
        col = self.paper if fill is None else fill
        px.tri(*q[0], *q[1], *q[2], col)
        px.tri(*q[0], *q[2], *q[3], col)
        if outline:
            for i in range(4):
                px.line(*q[i], *q[(i + 1) % 4], self.ink)

    def box(self, x0, y0, z0, x1, y1, z1, top=None):
        self.face(((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)))
        self.face(((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)))
        self.face(((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), top)


def sauna_room(dr, frame=0):
    """アイコンと同じサウナ室: 3 段のひな壇・ストーブと石・ドア・温度計・ハット・ヴィヒタ・桶。"""
    W, D, H = 10, 10, 6.0
    dr.face(((0, D, 0), (W, D, 0), (W, D, -0.8), (0, D, -0.8)))         # 床の厚み
    dr.face(((W, 0, 0), (W, D, 0), (W, D, -0.8), (W, 0, -0.8)))
    dr.face(((0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)))                # 床
    for k in range(1, W):
        dr.line((k, 0, 0), (k, D, 0), dr.thin)
    dr.face(((0, 0, 0), (W, 0, 0), (W, 0, H), (0, 0, H)))                # 奥の壁
    dr.face(((0, 0, 0), (0, D, 0), (0, D, H), (0, 0, H)))
    for z in (1.5, 3, 4.5):
        dr.line((0, 0, z), (W, 0, z), dr.thin)
        dr.line((0, 0, z), (0, D, z), dr.thin)
    dr.face(((-0.5, -0.5, H), (W, -0.5, H), (W, 0, H), (0, 0, H)))       # 壁の厚み
    dr.face(((-0.5, -0.5, H), (0, 0, H), (0, D, H), (-0.5, D, H)))
    dr.face(((0, 6.2, 0), (0, 8.6, 0), (0, 8.6, 4.6), (0, 6.2, 4.6)))    # ドア
    dr.face(((0, 6.8, 2.4), (0, 8.0, 2.4), (0, 8.0, 3.9), (0, 6.8, 3.9)))
    dr.face(((2.0, 0, 3.4), (3.0, 0, 3.4), (3.0, 0, 5.4), (2.0, 0, 5.4)))  # 温度計
    dr.line((2.5, 0, 3.8), (2.5, 0, 5.0), C["fire0"])
    # ストーブと石
    dr.box(0.6, 0.6, 0, 3.0, 3.0, 2.4)
    dr.face(((1.0, 3.0, 0.6), (2.6, 3.0, 0.6), (2.6, 3.0, 1.6), (1.0, 3.0, 1.6)),
            C["fire1"] if (frame // 12) % 4 else C["fire0"])                # 火がゆらぐ
    r = max(2, round(dr.tw * 0.5))
    for x, y, z in ((1.1, 1.1, 2.6), (2.2, 1.0, 2.6), (1.0, 2.2, 2.6), (2.2, 2.2, 2.6),
                    (1.6, 1.6, 3.4), (1.1, 1.8, 3.2), (2.0, 1.4, 3.3), (1.6, 1.6, 4.1)):
        sx, sy = dr.p(x, y, z)
        px.elli(sx - r, sy - r * 4 // 5, r * 2, r * 8 // 5, dr.paper)
        px.ellib(sx - r, sy - r * 4 // 5, r * 2, r * 8 // 5, dr.ink)
    for k in range(6):  # 湯気
        sx, sy = dr.p(1.6, 1.6, 4.6)
        h = (frame // 2 + k * 9) % 54
        px.pset(sx + round(4 * math.sin(k + frame / 18)) + k - 3, sy - h, C["bpdim"] if h > 30 else dr.ink)
    # ひな壇（奥の高い段から）
    for y1, z in ((1.9, 4.2), (3.7, 2.8), (5.5, 1.4)):
        dr.box(3.8, y1 - 1.8, 0, 9.9, y1, z, C["cedar4"])
        for k in range(4, 10):
            dr.line((k, y1 - 1.8, z), (k, y1, z), C["cedar2"])
    # サウナハット・ヴィヒタ・桶
    hx, hy = dr.p(7.4, 1.0, 4.2)
    s = dr.tw / 5.9
    px.elli(round(hx - 8 * s), round(hy - 4 * s), round(16 * s), round(5 * s), C["felt0"])
    px.elli(round(hx - 5 * s), round(hy - 9 * s), round(10 * s), round(8 * s), C["felt1"])
    vx, vy = dr.p(6.6, 2.9, 2.8)
    px.line(vx + round(4 * s), vy - 1, vx + round(11 * s), vy + round(3 * s), C["cedar0"])
    for i, (dx, dy) in enumerate(((-5, -3), (-1, -5), (-4, 0), (1, -2), (-7, -1), (2, -5), (-2, 1))):
        px.elli(vx + round(dx * s) - 2, vy + round(dy * s) - 2, round(5 * s), round(4 * s),
                C[("tree1", "plant0", "plant1")[i % 3]])
    bx, by = dr.p(3.0, 6.4, 0)
    px.rect(bx - round(5 * s), by - round(7 * s), round(10 * s), round(7 * s), C["cedar4"])
    px.rectb(bx - round(5 * s), by - round(7 * s), round(10 * s), round(7 * s), dr.ink)
    px.line(bx + round(2 * s), by - round(8 * s), bx + round(8 * s), by - round(15 * s), dr.ink)


def dimension(dr, a, b, offset, label, font):
    """寸法線: 2 点のあいだに、ずらした線と端の印と寸法の数字。offset は線をずらす向き (dx, dy)。"""
    (ax, ay), (bx, by) = dr.p(*a), dr.p(*b)
    ox, oy = offset
    px.line(ax, ay, ax + ox, ay + oy, C["bpdim"])                       # 引き出し線
    px.line(bx, by, bx + ox, by + oy, C["bpdim"])
    px.line(ax + ox, ay + oy, bx + ox, by + oy, C["bpdim"])             # 寸法線
    for x, y in ((ax + ox, ay + oy), (bx + ox, by + oy)):
        px.line(x - 2, y + 2, x + 2, y - 2, C["bpline"])                # 端の斜線
    mx, my = (ax + bx) // 2 + ox, (ay + by) // 2 + oy
    tw = len(label) * 6
    px.rect(mx - tw // 2 - 2, my - 5, tw + 4, 11, C["bp0"])
    px.text(mx - tw // 2, my - 4, label, C["bpline"], font)


def title_block(x, y, w, rows, font):
    """図面の表題欄: 罫線の枠と、行ごとの文字。"""
    row = 15
    h = len(rows) * row + 1
    px.rect(x, y, w, h, C["bp0"])
    px.rectb(x, y, w, h, C["bpline"])
    for i, text in enumerate(rows):
        if i:
            px.line(x, y + i * row, x + w - 1, y + i * row, C["bp2"])
        px.text(x + 5, y + 2 + i * row, text, C["bpline"] if i == 0 else C["bpdim"], font)
