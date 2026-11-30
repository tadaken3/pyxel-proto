"""奥行きのある断面図（アイソメトリック）で店を描く。

sim の「区画の間取り」（256×144 の座標の平面図）を、そのまま床の図面として斜めに描き起こす。
客の位置も平面図の座標なので、同じ式で画面に写せる。sim には手を入れない。

  平面図 (px, py) → タイル (x, y) = (px / PLAN_TILE, (py - PLAN_Y0) / PLAN_TILE)
  タイル (x, y, 高さ z) → 画面 (OX + (x - y)·TW, OY + (x + y)·TH − z)
"""

import math

import pyxel

import const as c
from sim import facilities as fa
from sim import world as w
from view.palette import C

PLAN_TILE = 10            # 平面図の 10 px を 1 タイルにする
PLAN_Y0 = 14              # 平面図の上端（HUD の下）
GW = 256 / PLAN_TILE      # 建物の広さ（タイル）: x 方向
GD = 116 / PLAN_TILE      #                     y 方向（区画の下端 126 ＋ 余白まで）
TW, TH = 10, 5            # タイル半分の幅・高さ（画面の px）
WALL_H = 36               # 奥の壁の高さ
CUT_H = 7                 # 区画の仕切り壁（低く切って中を見せる）
OY = 66

# 立地 → 背景
STAGE_BG = {"lake": "mountain", "station": "tokyo", "town": "city", "roadside": "city"}


class Iso:
    """画面の幅に合わせた投影。"""

    def __init__(self, screen_w, ox=None, oy=OY, tw=TW, th=TH):
        self.w = screen_w
        self.ox = screen_w // 2 - round((GW - GD) * TW / 2) if ox is None else ox
        self.oy, self.tw, self.th = oy, tw, th

    # --- 座標 ---------------------------------------------------------
    def p(self, x, y, z=0):
        return round(self.ox + (x - y) * self.tw), round(self.oy + (x + y) * self.th - z)

    @staticmethod
    def tile(px, py):
        return px / PLAN_TILE, (py - PLAN_Y0) / PLAN_TILE

    def plan(self, px, py, z=0):
        """平面図の点を画面へ。"""
        return self.p(*self.tile(px, py), z)

    def unplan(self, sx, sy):
        """画面の点（床の高さ）を平面図へ。"""
        a, b = (sx - self.ox) / self.tw, (sy - self.oy) / self.th
        x, y = (a + b) / 2, (b - a) / 2
        return x * PLAN_TILE, y * PLAN_TILE + PLAN_Y0

    # --- 図形 ---------------------------------------------------------
    @staticmethod
    def quad(a, b, c_, d, col):
        pyxel.tri(*a, *b, *c_, col)
        pyxel.tri(*a, *c_, *d, col)

    def floor(self, x0, y0, x1, y1, col, z=0):
        p = self.p
        self.quad(p(x0, y0, z), p(x1, y0, z), p(x1, y1, z), p(x0, y1, z), col)

    def box(self, x0, y0, x1, y1, z0, h, top, left, right, edge=None):
        """直方体の見える 3 面（上・左手前・右手前）。"""
        p, z1 = self.p, z0 + h
        if h > 0:
            self.quad(p(x0, y1, z0), p(x1, y1, z0), p(x1, y1, z1), p(x0, y1, z1), left)
            self.quad(p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), p(x1, y0, z1), right)
        self.quad(p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1), top)
        if edge is not None and h > 0:
            pyxel.line(*p(x0, y1, z1), *p(x1, y1, z1), edge)
            pyxel.line(*p(x1, y0, z1), *p(x1, y1, z1), edge)

    def wall_y(self, y, x0, x1, h, col, z0=0):
        p = self.p
        self.quad(p(x0, y, z0), p(x1, y, z0), p(x1, y, z0 + h), p(x0, y, z0 + h), col)

    def wall_x(self, x, y0, y1, h, col, z0=0):
        p = self.p
        self.quad(p(x, y0, z0), p(x, y1, z0), p(x, y1, z0 + h), p(x, y0, z0 + h), col)

    def pbox(self, px0, py0, px1, py1, z0, h, top, left, right, edge=None):
        """平面図の座標で直方体。"""
        x0, y0 = self.tile(px0, py0)
        x1, y1 = self.tile(px1, py1)
        self.box(x0, y0, x1, y1, z0, h, top, left, right, edge)

    def pfloor(self, px0, py0, px1, py1, col, z=0):
        x0, y0 = self.tile(px0, py0)
        x1, y1 = self.tile(px1, py1)
        self.floor(x0, y0, x1, y1, col, z)


# =========================================================================
# 背景（ステージごと）
# =========================================================================
def _bands(width, names, y0, y1):
    n = len(names)
    for y in range(y0, y1):
        t = (y - y0) * n / (y1 - y0)
        k = min(n - 1, int(t))
        col = names[k]
        if k < n - 1 and t - k > 0.8 and y % 2:
            col = names[k + 1]
        pyxel.line(0, y, width - 1, y, C[col])


def tree(x, y, s=1.0):
    pyxel.rect(x - 1, y - 4, 3, 6, C["cedar0"])
    step = int(7 * s)
    for k in range(4):
        hw = int((12 - k * 2.5) * s)
        ty = y - 4 - k * step
        pyxel.tri(x - hw, ty, x + hw, ty, x, ty - int(12 * s), C["tree0" if k % 2 else "tree1"])
    top = y - 4 - 3 * step
    pyxel.tri(x - 3, top, x + 1, top, x, top - 14, C["tree2"])


def background(iso, stage, height):
    W = iso.w
    horizon = 176
    if stage == "tokyo":  # 夕暮れのビル街。車道は奥のビルの前だけ
        _bands(W, ("night0", "night1", "night2", "night3", "dusk"), 0, horizon)
        x, i = 0, 0
        while x < W:
            bw, bh = 26 + (i * 17) % 28, 70 + (i * 41) % 90
            if not (iso.ox - 150 < x + bw and x < iso.ox + 120):  # 建物の真うしろは低いビルだけ
                top = horizon - bh
            else:
                top = horizon - 40 - (i * 13) % 20
            pyxel.rect(x, top, bw, horizon - top, C["bldg1" if i % 2 else "bldg0"])
            pyxel.line(x, top, x + bw - 1, top, C["bldg2"])
            for wy in range(top + 6, horizon - 4, 8):
                for wx in range(x + 4, x + bw - 4, 7):
                    if (wx * 7 + wy * 13 + i) % 5 < 2:
                        pyxel.rect(wx, wy, 3, 4, C["win0" if (wx + wy) % 3 else "win1"])
            x += bw + 2
            i += 1
        pyxel.rect(0, horizon, W, 8, C["asph0"])
        for x in range(0, W, 24):
            pyxel.line(x, horizon + 4, x + 10, horizon + 4, C["asph2"])
        _bands(W, ("asph2", "asph1"), horizon + 8, height)
        for y in range(horizon + 12, height, 8):
            for x in range((y // 8 % 2) * 8, W, 16):
                pyxel.line(x, y, x + 6, y, C["asph1"])
        return "asph0"
    if stage == "city":  # 昼の住宅地。家と道は店より奥
        _bands(W, ("day0", "day1", "day2"), 0, horizon)
        for i, x in enumerate(range(-10, W, 46)):
            if iso.ox - 190 < x < iso.ox + 150:
                continue
            top = horizon - 34 + (i * 7) % 12
            pyxel.rect(x, top, 38, horizon - top, C["house0" if i % 2 else "house1"])
            pyxel.tri(x - 4, top, x + 42, top, x + 19, top - 16, C["roof0" if i % 3 else "roof1"])
            pyxel.rect(x + 8, top + 8, 7, 6, C["win1"])
            pyxel.rect(x + 22, top + 8, 7, 6, C["win1"])
        poles = [x for x in (iso.ox + 200, iso.ox + 256) if x < W - 4]
        for x in poles:
            pyxel.rect(x, horizon - 66, 3, 70, C["stone0"])
            pyxel.rect(x - 8, horizon - 60, 19, 2, C["stone0"])
        if len(poles) == 2:
            pyxel.line(poles[0] + 1, horizon - 59, poles[1] + 1, horizon - 59, C["line"])
            pyxel.line(poles[0] + 1, horizon - 55, poles[1] + 1, horizon - 54, C["line"])
        pyxel.rect(0, horizon, W, 8, C["road"])
        _bands(W, ("field1", "field0"), horizon + 8, height)
        return "field0"
    # 山あい: かすんだ山。木は手前の草地にだけ
    _bands(W, ("sky1", "sky2", "sky3"), 0, horizon - 20)
    for x in range(W):
        h1 = 46 + 14 * math.sin(x / 53) + 6 * math.sin(x / 17 + 1)
        h2 = 30 + 10 * math.sin(x / 37 + 2) + 4 * math.sin(x / 11)
        top1 = horizon - 30 - h1
        pyxel.line(x, top1, x, horizon, C["haze0"])
        if h1 > 58:
            pyxel.line(x, top1, x, top1 + (h1 - 58) // 2, C["snow"])
        pyxel.line(x, horizon - 5 - h2, x, horizon, C["haze1"])
    _bands(W, ("meadow1", "meadow0"), horizon, height)
    left, right = iso.p(0, GD)[0], iso.p(GW, 0)[0]
    for x, y, s in ((left - 36, 196, 0.8), (left - 60, 222, 1.0), (right + 24, 196, 0.8), (right + 52, 228, 1.1)):
        if 10 < x < W - 10:
            tree(x, y, s)
    return "meadow0"


# =========================================================================
# 人
# =========================================================================
SKINS = ("skin0", "skin1", "skin0", "skin2")
HAIRS = ("hair0", "hair1", "hair2", "hair3", "hair0")
TOWELS = ("towel0", "towel1", "towel2", "towel3", "towel4")
HATS = ("felt1", "hatred", "felt0")


def person(sx, sy, look, pose="stand", hat=False, face=1):
    """足もとが (sx, sy)。pose: stand / walk / sit / lie / bath"""
    sk = C[SKINS[look % len(SKINS)]]
    hr = C[HAIRS[(look >> 3) % len(HAIRS)]]
    tw = C[TOWELS[(look >> 6) % len(TOWELS)]]
    hat_col = C[HATS[(look >> 9) % len(HATS)]] if hat else None
    if pose == "bath":  # 湯の中: 頭と肩だけ
        pyxel.rect(sx - 4, sy - 6, 9, 4, sk)
        pyxel.circ(sx, sy - 10, 4, sk)
        pyxel.rect(sx - 4, sy - 15, 9, 3, hr)
        pyxel.line(sx - 6, sy - 2, sx + 6, sy - 2, C["water3"])
        return
    if pose == "lie":  # 寝そべる（右上に頭）
        pyxel.line(sx - 10, sy, sx + 6, sy - 6, sk)
        pyxel.line(sx - 10, sy + 1, sx + 6, sy - 5, sk)
        pyxel.rect(sx - 4, sy - 5, 8, 4, tw)
        pyxel.circ(sx + 8, sy - 9, 4, sk)
        pyxel.rect(sx + 6, sy - 14, 7, 3, hr)
        return
    legs = 4 if pose == "sit" else 7
    top = sy - legs - 8
    if pose == "sit":
        pyxel.rect(sx - 3, sy - legs, 7, 2, sk)
        pyxel.rect(sx - 3 + 5 * (face > 0), sy - legs, 2, legs, sk)
    else:
        step = (pyxel.frame_count // 6 + look) % 2 if pose == "walk" else 0
        pyxel.rect(sx - 3, sy - legs + step, 2, legs - step, sk)
        pyxel.rect(sx + 1, sy - legs + 1 - step, 2, legs - 1 + step, sk)
    pyxel.rect(sx - 4, top, 9, 8, sk)
    pyxel.rect(sx - 4, sy - legs - 4, 9, 5, tw)
    pyxel.rect(sx - 6, top + 1, 2, 5, sk)
    pyxel.rect(sx + 5, top + 1, 2, 5, sk)
    pyxel.circ(sx, top - 4, 4, sk)
    pyxel.pset(sx + 2 * face, top - 4, C["line"])
    if hat_col is not None:
        pyxel.circ(sx, top - 8, 4, hat_col)
        pyxel.rect(sx - 4, top - 8, 9, 3, hat_col)
        pyxel.rect(sx - 6, top - 6, 13, 2, hat_col)
    else:
        pyxel.rect(sx - 4, top - 9, 9, 3, hr)
        pyxel.rect(sx - 4 if face > 0 else sx + 3, top - 7, 2, 3, hr)


def staff(sx, sy):
    pyxel.rect(sx - 4, sy - 16, 9, 9, C["staff"])
    pyxel.line(sx - 4, sy - 16, sx + 4, sy - 8, C["towel0"])
    pyxel.rect(sx - 6, sy - 15, 2, 5, C["skin0"])
    pyxel.rect(sx + 5, sy - 15, 2, 5, C["skin0"])
    pyxel.circ(sx, sy - 20, 4, C["skin0"])
    pyxel.rect(sx - 4, sy - 25, 9, 3, C["hair1"])
    pyxel.rect(sx - 5, sy - 21, 11, 2, C["towel0"])


# =========================================================================
# 建物と部屋（変わったときだけ描き直して、絵として取っておく）
# =========================================================================
WARM_WALL = {"sauna": "cedar3", "loyly": "cedar3"}
TILE_WALL = ("water", "bath", "soda", "jet")


def _lot_rect(lot):
    ox, oy = w.lot_origin(lot)
    return ox, oy, ox + c.LOT_W, oy + c.LOT_H


def _top_row(lot):
    return lot % c.LOTS_PER_FLOOR < c.LOT_COLS


def bench_z(dy):
    """サウナのひな壇の高さ（席の平面図での上下位置から）。奥ほど高い。"""
    return {3: 15, 15: 10, 27: 5}.get(dy, 5)


def _wall_color(kind):
    if kind in WARM_WALL:
        return "cedar3", "cedar2"
    if kind in TILE_WALL:
        return "tile2", "tile1"
    if kind == "open_bath":
        return "rock1", "rock0"
    return "wall2", "wall1"


def draw_building(iso, game, floor, font):
    """背景・建物・部屋（動かないもの）を描く。"""
    shadow = background(iso, STAGE_BG.get(game.location, "mountain"), c.SCREEN_H)
    p = iso.p
    # 地面の影と土台
    pts = [p(-0.6, -0.6), p(GW + 0.6, -0.6), p(GW + 0.6, GD + 0.6), p(-0.6, GD + 0.6)]
    iso.quad(*[(x, y + 5) for x, y in pts], C[shadow])
    iso.quad(p(0, GD), p(GW, GD), p(GW, GD, -6), p(0, GD, -6), C["wall0"])
    iso.quad(p(GW, 0), p(GW, GD), p(GW, GD, -6), p(GW, 0, -6), C["wall1"])
    # 床（区画のあいだはコンクリート、廊下は板張り）
    iso.floor(0, 0, GW, GD, C["concrete0"])
    cy0, cy1 = iso.tile(0, c.CORRIDOR_Y)[1], iso.tile(0, c.CORRIDOR_Y + c.CORRIDOR_H)[1]
    iso.floor(0, cy0, GW, cy1, C["floor1"])
    for i in range(1, int(GW * 2)):
        pyxel.line(*p(i / 2, cy0), *p(i / 2, cy1), C["floor0"])

    # 奥の壁（上段の区画のうしろは、その部屋の素材）
    iso.wall_y(0, 0, GW, WALL_H, C["wall2"])
    iso.wall_x(0, 0, GD, WALL_H, C["wall1"])
    first = floor * c.LOTS_PER_FLOOR
    for i in range(first, first + c.LOTS_PER_FLOOR):
        kind = game.lots[i]
        x0, y0, x1, y1 = _lot_rect(i)
        a, b = _wall_color(kind)
        if _top_row(i):
            tx0, tx1 = x0 / PLAN_TILE, x1 / PLAN_TILE
            iso.wall_y(0, tx0, tx1, WALL_H, C[a])
            if kind in WARM_WALL:
                for z in range(6, WALL_H, 6):
                    pyxel.line(*p(tx0, 0, z), *p(tx1, 0, z), C["cedar2"])
            elif kind in TILE_WALL:
                for z in range(0, WALL_H, 7):
                    pyxel.line(*p(tx0, 0, z), *p(tx1, 0, z), C["tile1"])
        if i % c.LOT_COLS == 0:
            ty0, ty1 = iso.tile(0, y0)[1], iso.tile(0, y1)[1]
            iso.wall_x(0, ty0, ty1, WALL_H, C[b])
    pyxel.line(*p(0, 0, WALL_H), *p(GW, 0, WALL_H), C["cap"])
    pyxel.line(*p(0, 0, WALL_H), *p(0, GD, WALL_H), C["cap"])
    # 入口（1 階の左の壁、廊下の高さ）にのれん
    for k in range(3 if floor == 0 else 0):
        a = p(0, cy0 + 0.4 + k * 0.6, 30)
        iso.quad(a, (a[0] - 6, a[1] + 3), (a[0] - 6, a[1] + 19), (a[0], a[1] + 16),
                 C["noren1" if k % 2 else "noren0"])
    if floor == 0:
        a = p(0, cy0 + 1.2, 30)
        pyxel.text(a[0] - 5, a[1] + 4, "ゆ", C["text"], font)
    if floor == 1 or game.has_2f:  # 階段（廊下の右端）
        sx = c.STAIRS_X
        for k in range(4):
            iso.pbox(sx + k * 3, c.CORRIDOR_Y + 2, sx + k * 3 + 3, c.CORRIDOR_Y + c.CORRIDOR_H - 2, 0,
                     4 + k * 4, C["deck2"], C["deck0"], C["deck1"])

    # 区画を奥から順に
    lots = sorted(range(first, first + c.LOTS_PER_FLOOR), key=lambda i: sum(_lot_rect(i)[:2]))
    for i in lots:
        fac = game.world.by_lot.get(i)
        _room(iso, game, i, fac, font)


def _cut_wall(iso, lot, side, door):
    """区画のふちの低い壁。side: 'front'（y の大きい側）/'back'/'right'/'left'。door は出入口を開けるか。"""
    x0, y0, x1, y1 = _lot_rect(lot)
    t = 2.5
    cols = (C["cap"], C["wall1"], C["wall0"], C["wall0"])
    if side in ("front", "back"):
        y = y1 if side == "front" else y0
        dx = w.door_x(lot)
        spans = [(x0, dx - 2), (dx + c.SPRITE + 2, x1)] if door else [(x0, x1)]
        for a, b in spans:
            iso.pbox(a, y - t, b, y, 0, CUT_H, *cols)
    else:
        x = x1 if side == "right" else x0
        iso.pbox(x - t, y0, x, y1, 0, CUT_H, *cols)


def _room(iso, game, lot, fac, font):
    x0, y0, x1, y1 = _lot_rect(lot)
    top = _top_row(lot)
    if fac is None:  # 空き区画: 点線のわく
        iso.pfloor(x0, y0, x1, y1, C["concrete1"])
        for k in range(0, c.LOT_W, 6):
            pyxel.pset(*iso.plan(x0 + k, y0), C["stone0"])
            pyxel.pset(*iso.plan(x0 + k, y1), C["stone0"])
        for k in range(0, c.LOT_H, 4):
            pyxel.pset(*iso.plan(x0, y0 + k), C["stone0"])
            pyxel.pset(*iso.plan(x1, y0 + k), C["stone0"])
        cx, cy = iso.plan((x0 + x1) / 2, (y0 + y1) / 2)
        pyxel.rect(cx - 5, cy - 1, 11, 3, C["stone1"])
        pyxel.rect(cx - 1, cy - 5, 3, 11, C["stone1"])
        return
    if not top:  # 下段は廊下側（奥）に出入口
        _cut_wall(iso, lot, "back", True)
    if lot % c.LOT_COLS:
        _cut_wall(iso, lot, "left", False)
    DRAW_ROOM[fac.kind](iso, game, fac, x0, y0, x1, y1, font)
    _cut_wall(iso, lot, "front", top)
    _cut_wall(iso, lot, "right", False)


def _slats(iso, x0, y0, x1, y1, col, step=5):
    for x in range(int(x0) + step, int(x1), step):
        pyxel.line(*iso.plan(x, y0), *iso.plan(x, y1), col)


def _sign(iso, px, py, z, text, font, fg, bg):
    sx, sy = iso.plan(px, py, z)
    tw = font.text_width(text)
    pyxel.rect(sx - tw // 2 - 3, sy, tw + 6, 12, C[bg])
    pyxel.text(sx - tw // 2, sy + 1, text, C[fg], font)


def _warm(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["cedar1"])
    _slats(iso, x0, y0, x1, y1, C["cedar0"])
    rows = sorted({dy for _, dy in fa.spots(fac.kind, fac.level)})
    for dy in rows:  # 奥の段から順に
        z = bench_z(dy)
        iso.pbox(x0 + 2, y0 + dy - 1, x0 + 44, y0 + dy + 9, 0, z, C["cedar4"], C["cedar2"], C["cedar1"], C["cedar0"])
    # ストーブ
    sx0, sy0 = x1 - 13, y0 + (c.LOT_H - 12) // 2
    if fac.kind == "loyly":
        iso.pbox(sx0, sy0, sx0 + 10, sy0 + 12, 0, 12, C["metal1"], C["metal0"], C["metal1"], C["metal0"])
        for k in range(8):
            a = iso.plan(sx0 + 2 + (k % 3) * 3, sy0 + 2 + (k // 3) * 4, 13 + k % 2)
            pyxel.circ(*a, 2, C["stone1" if k % 2 else "stone2"])
        iso.pbox(x1 - 15, sy0 + 13, x1 - 2, sy0 + 15, 0, 9, C["cedar3"], C["cedar2"], C["cedar1"])  # 柵
    else:
        iso.pbox(sx0, sy0, sx0 + 10, sy0 + 10, 0, 14, C["metal2"], C["metal1"], C["metal2"], C["metal0"])
        pyxel.rect(*iso.plan(sx0 + 10, sy0 + 5, 7), 2, 2, C["red"])
    if _top_row(fac.lot):
        _sign(iso, x0 + 40, y0, 26, f"{game.sauna_temp}℃", font, "fire1", "line")


def _pool(iso, x0, y0, x1, y1, edge, water, light):
    iso.pbox(x0, y0, x1, y1, 0, 7, C[edge[0]], C[edge[1]], C[edge[2]], C[edge[2]])
    iso.pfloor(x0 + 2, y0 + 2, x1 - 2, y1 - 2, C[water], 6)
    for k in range(4):
        a = iso.plan(x0 + 8 + k * 9, y0 + 6 + (k % 2) * 12, 6)
        pyxel.line(*a, a[0] + 6, a[1], C[light])


def _water(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["tile1"])
    _slats(iso, x0, y0, x1, y1, C["tile0"], 6)
    _pool(iso, x0 + 5, y0 + 5, x1 - 5, y1 - 5, ("tile3", "tile1", "tile0"), "water1", "water3")
    if _top_row(fac.lot):
        _sign(iso, x0 + 34, y0, 26, f"{game.water_temp}℃", font, "water3", "noren0")


def _bath(iso, game, fac, x0, y0, x1, y1, font):
    kind = fac.kind
    if kind == "open_bath":
        iso.pfloor(x0, y0, x1, y1, C["rock0"])
        for k in range(10):
            pyxel.circ(*iso.plan(x0 + 4 + (k * 13) % 50, y0 + 3 + (k * 7) % 34), 2, C["rock1"])
        _pool(iso, x0 + 5, y0 + 5, x1 - 5, y1 - 5, ("rock1", "rock0", "rock0"), "water1", "water3")
        iso.pbox(x1 - 10, y0 + 2, x1 - 3, y0 + 8, 0, 18, C["plant1"], C["plant0"], C["plant0"])
        return
    iso.pfloor(x0, y0, x1, y1, C["tile1"])
    if kind == "soda":
        _pool(iso, x0 + 5, y0 + 5, x1 - 5, y1 - 5, ("tile3", "tile1", "tile0"), "soda0", "soda1")
        for k in range(12):
            pyxel.pset(*iso.plan(x0 + 9 + (k * 11) % 38, y0 + 8 + (k * 5) % 22, 6), C["soda1"])
    elif kind == "jet":
        _pool(iso, x0 + 5, y0 + 5, x1 - 5, y1 - 5, ("tile3", "tile1", "tile0"), "water1", "towel0")
        for k in range(3):
            pyxel.circ(*iso.plan(x0 + 14 + k * 14, y0 + 20, 6), 3, C["water3"])
    else:  # 内湯: 木のふち
        _pool(iso, x0 + 5, y0 + 5, x1 - 5, y1 - 5, ("cedar4", "cedar2", "cedar1"), "water2", "water3")


def _rest(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["deck1"])
    _slats(iso, x0, y0, x1, y1, C["deck0"], 4)
    for sx, sy in fac.spots:  # ととのいイス
        iso.pbox(sx - 1, sy + 3, sx + 13, sy + 9, 2, 2, C["towel0"], C["metal2"], C["metal1"])
    iso.pbox(x1 - 7, y0 + 2, x1 - 2, y0 + 7, 0, 6, C["pot"], C["cedar0"], C["pot"])
    a = iso.plan(x1 - 4, y0 + 4, 6)
    pyxel.circ(a[0], a[1] - 5, 5, C["plant0"])
    pyxel.circ(a[0] - 2, a[1] - 8, 3, C["plant1"])


def _lounge(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["carpet1"])
    iso.pfloor(x0 + 4, y0 + 4, x1 - 4, y1 - 4, C["carpet0"])
    for sx, sy in fac.spots:
        iso.pbox(sx - 1, sy + 3, sx + 10, sy + 9, 0, 4, C["sofa1"], C["sofa0"], C["sofa1"], C["line"])
    iso.pbox(x0 + 22, y0 + 2, x0 + 36, y0 + 4, 8, 9, C["metal0"], C["metal0"], C["metal1"])  # テレビ


def _restaurant(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["floor2"])
    _slats(iso, x0, y0, x1, y1, C["floor1"], 6)
    iso.pbox(x0 + 3, y0 + 15, x1 - 6, y0 + 22, 0, 7, C["cedar3"], C["cedar1"], C["cedar2"], C["cedar0"])
    for k in range(4):  # 皿
        a = iso.plan(x0 + 9 + k * 11, y0 + 18, 7)
        pyxel.circ(*a, 2, C["cloth"])
        pyxel.pset(*a, C["fire1"])
    if _top_row(fac.lot):
        _sign(iso, x0 + 30, y0, 24, "サ飯", font, "text", "noren0")


def _shop(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["floor2"])
    iso.pbox(x0 + 3, y0 + 2, x1 - 14, y0 + 7, 0, 16, C["cedar2"], C["cedar1"], C["cedar2"], C["cedar0"])
    for k in range(9):
        a = iso.plan(x0 + 6 + k * 4, y0 + 7, 4 + (k % 3) * 5)
        pyxel.rect(a[0] - 1, a[1] - 3, 3, 3, C[("bottle0", "hatred", "towel1")[k % 3]])
    iso.pbox(x1 - 11, y0 + 2, x1 - 3, y0 + 9, 0, 20, C["fridge"], C["tile1"], C["fridge"], C["tile0"])
    a = iso.plan(x1 - 3, y0 + 4, 14)
    for k in range(3):
        pyxel.rect(a[0] - 3 + k * 2, a[1], 1, 5, C["bottle1" if k % 2 else "bottle0"])


def _reception(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["floor2"])
    _slats(iso, x0, y0, x1, y1, C["floor1"], 6)
    iso.pbox(x0 + 6, y0 + 4, x0 + 46, y0 + 9, 0, 9, C["cedar3"], C["cedar1"], C["cedar2"], C["cedar0"])
    if game.staff["front"]:
        staff(*iso.plan(x0 + 26, y0 + 2))
    for k in range(fac.level - 1):  # 券売機
        iso.pbox(x1 - 9 - k * 0, y0 + 14 + k * 10, x1 - 3, y0 + 20 + k * 10, 0, 14,
                 C["tile3"], C["tile1"], C["tile2"], C["tile0"])
    iso.pbox(x0 + 2, y1 - 9, x0 + 9, y1 - 3, 0, 18, C["cedar1"], C["cedar0"], C["cedar1"], C["line"])  # 下駄箱


DRAW_ROOM = {"sauna": _warm, "loyly": _warm, "water": _water, "bath": _bath, "open_bath": _bath,
             "soda": _bath, "jet": _bath, "rest": _rest, "lounge": _lounge, "restaurant": _restaurant,
             "shop": _shop, "reception": _reception}


# =========================================================================
# 動くもの（毎フレーム）
# =========================================================================
_POSES = {"warm": "sit", "water": "bath", "bath": "bath", "rest": "lie", "lounge": "sit",
          "restaurant": "sit"}


def customer_pose(cu):
    """(姿勢, 高さ z, ハットをかぶるか)。"""
    fac = cu.facility
    if cu.state == "use" and fac is not None and not cu.path:
        pose = _POSES.get(fac.group, "stand")
        z = 0
        if fac.group == "warm":
            z = bench_z(round(cu.y) - w.lot_origin(fac.lot)[1])
        elif pose == "bath":
            z = 4
        elif pose == "lie":
            z = 4
        elif pose == "sit":
            z = 4
        return pose, z, fac.group == "warm" and cu.skill == 2
    return ("walk" if cu.path else "stand"), 0, False


def feet(cu):
    """客の足もと（平面図）。客の座標は 8×8 の絵の左上。"""
    return cu.x + c.SPRITE / 2, cu.y + c.SPRITE - 1


def steam(iso, game, floor):
    f = pyxel.frame_count
    first = floor * c.LOTS_PER_FLOOR
    for lot in range(first, first + c.LOTS_PER_FLOOR):
        if game.lots[lot] != "loyly":
            continue
        x0, y0, x1, _ = _lot_rect(lot)
        sx, sy = iso.plan(x1 - 8, y0 + (c.LOT_H - 12) // 2 + 6, 16)
        for i in range(8):
            h = (i * 7 + f // 2) % 26
            pyxel.pset(sx + int(3 * math.sin(i + f / 9)), sy - h, C["towel0" if i % 3 else "stone2"])
