"""奥行きのある断面図（アイソメトリック）で店を描く。

sim の「区画の間取り」（256×144 の座標の平面図）を、そのまま床の図面として斜めに描き起こす。
客の位置も平面図の座標なので、同じ式で画面に写せる。sim には手を入れない。

  平面図 (px, py) → タイル (x, y) = (px / PLAN_TILE, (py - PLAN_Y0) / PLAN_TILE)
  タイル (x, y, 高さ z) → 画面 (OX + (x - y)·TW, OY + (x + y)·TH − z)
"""

import math

import pyxel

import const as c
import text_ja as t
from sim import facilities as fa
from sim import location as loc
from view.palette import C

PLAN_TILE = c.CELL        # 床の 1 マスが 1 タイル
PLAN_Y0 = 0
GW, GD = c.GRID_W, c.GRID_H  # 建物の広さ（タイル）
TW, TH = 10, 5            # タイル半分の幅・高さ（画面の px）
WALL_H = 36               # 奥の壁の高さ
CUT_H = 7                 # 区画の仕切り壁（低く切って中を見せる）
OY = 66



class Iso:
    """画面の幅に合わせた投影。"""

    def __init__(self, screen_w, ox=None, oy=OY, tw=TW, th=TH, gw=GW):
        self.w = screen_w
        self.gw = gw  # 建物の幅（ステージで変わる）
        self.ox = screen_w // 2 - round((gw - GD) * TW / 2) if ox is None else ox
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

    shade_next = False  # 次に敷く床（部屋の床）の、奥と左の壁ぎわに影を落とす

    def pfloor(self, px0, py0, px1, py1, col, z=0):
        x0, y0 = self.tile(px0, py0)
        x1, y1 = self.tile(px1, py1)
        self.floor(x0, y0, x1, y1, col, z)
        if self.shade_next:  # 壁ぎわの影: 床がのっぺり見えないように
            self.shade_next = False
            width = 3 / PLAN_TILE
            pyxel.dither(0.5)  # きれいな市松（半端な濃さの網点は、拡大するとざらつく）
            self.floor(x0, y0, x1, y0 + width, C["line"], z)   # 奥の壁ぎわ
            self.floor(x0, y0, x0 + width, y1, C["line"], z)   # 左の壁ぎわ
            pyxel.dither(1.0)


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


def tree(x, y, s=1.0, snow=False):
    pyxel.rect(x - 1, y - 4, 3, 6, C["cedar0"])
    step = int(7 * s)
    for k in range(4):
        hw = int((12 - k * 2.5) * s)
        ty = y - 4 - k * step
        pyxel.tri(x - hw, ty, x + hw, ty, x, ty - int(12 * s), C["tree0" if k % 2 else "tree1"])
        if snow:  # 枝に積もった雪
            pyxel.tri(x - hw // 2, ty - int(6 * s), x + hw // 2, ty - int(6 * s), x, ty - int(12 * s), C["snow"])
    top = y - 4 - 3 * step
    pyxel.tri(x - 3, top, x + 1, top, x, top - 14, C["snow" if snow else "tree2"])


def birch(x, y, s=1.0, snow=False):
    """白樺: 白い幹に黒い節、明るい葉（冬は枝だけに雪）。"""
    h = int(34 * s)
    pyxel.rect(x - 1, y - h, 3, h, C["towel0"])
    for k in range(4, h, 7):
        pyxel.line(x - 1, y - k, x, y - k, C["metal0"])
    if snow:
        for k, dx in ((h - 4, -6), (h - 10, 6), (h - 16, -5)):
            pyxel.line(x, y - k, x + dx, y - k - 4, C["stone2"])
            pyxel.pset(x + dx, y - k - 5, C["snow"])
        return
    for dx, dy, r in ((0, h + 2, 7), (-5, h - 4, 5), (5, h - 6, 5), (0, h - 10, 5)):
        pyxel.circ(x + dx, y - dy, int(r * s), C["meadow1" if dx else "plant1"])


BG_SHORE = 150      # 山あいの背景の、湖の対岸の高さ（いつもの場所）
LAKE_H = 26         # 山あいの背景の湖の、たての幅（対岸から手前の岸まで）
PIER_LAKE = (-1.0, 8.2)  # 湖の桟橋があるとき、湖におさめる範囲（庭の手前のふちの、桟橋のところからのマス。奥・手前）


def pier_lake(iso, game):
    """湖の桟橋がある店の、背景の湖の置き方: (手前の岸の y, たての幅)。お店の絵の等倍の px。桟橋がなければ None。

    湖は背景の絵で、建物といっしょには動かない。桟橋の先が湖に入るように、背景のほうを桟橋に合わせる。
    """
    room = next((r for r in game.rooms if r["kind"] == "pier"), None)
    if room is None:
        return None
    mid = room["x"] + (fa.PIER[0] + fa.PIER[1]) / 2
    return iso.p(mid, GD + PIER_LAKE[1])[1], iso.p(mid, GD + PIER_LAKE[1])[1] - iso.p(mid, GD + PIER_LAKE[0])[1]


def background(iso, stage, height, winter=False, lake=None):
    """背景を描いて、地面の影の色の名前を返す。lake: 山あいの湖の (手前の岸の y, たての幅)。なければ、いつもの場所。"""
    W = iso.w
    horizon = 176
    stage = loc.STAGES[stage].get("scene", stage)  # 追加ステージは、どの景色の描き方を使うかを scene で指す
    if stage == "tokyo":  # 都心（渋谷のイメージ）: 夕暮れのビル街、大型ビジョン、ネオン、スクランブル交差点
        _bands(W, ("night0", "night1", "night2", "night3", "dusk"), 0, horizon)
        x, i = 0, 0
        while x < W:
            bw, bh = 26 + (i * 17) % 28, 70 + (i * 41) % 90
            behind = iso.ox - 150 < x + bw and x < iso.ox + 120  # 建物の真うしろは低いビルだけ
            top = horizon - 40 - (i * 13) % 20 if behind else horizon - bh
            pyxel.rect(x, top, bw, horizon - top, C["bldg1" if i % 2 else "bldg0"])
            pyxel.line(x, top, x + bw - 1, top, C["bldg2"])
            for wy in range(top + 6, horizon - 4, 8):
                for wx in range(x + 4, x + bw - 4, 7):
                    if (wx * 7 + wy * 13 + i) % 5 < 2:
                        pyxel.rect(wx, wy, 3, 4, C["win0" if (wx + wy) % 3 else "win1"])
            if not behind and i % 3 == 0 and bh > 90:  # 大型ビジョン（壁いっぱいの画面）
                sy, sh = top + 10, 30
                pyxel.rect(x + 3, sy, bw - 6, sh, C["metal0"])
                pyxel.rect(x + 4, sy + 1, bw - 8, sh - 2, C["win1"])
                pyxel.rect(x + 4, sy + sh // 2, bw - 8, sh // 2 - 1, C["neon0" if i % 2 else "sofa1"])
                pyxel.circ(x + bw // 2, sy + sh // 2, 5, C["glow"])
            elif not behind and i % 3 == 1:  # 縦のネオン看板
                col = C["neon0" if i % 2 else "neon1"]
                pyxel.rect(x + bw - 5, top + 8, 4, min(44, horizon - top - 16), C["metal0"])
                for ny in range(top + 10, top + 6 + min(44, horizon - top - 16), 6):
                    pyxel.rect(x + bw - 4, ny, 2, 4, col)
            x += bw + 2
            i += 1
        # 円筒のファッションビル（交差点の角。左のはし）
        tx, tw_, th_ = max(8, iso.ox - 250), 34, 120
        if tx + tw_ < iso.ox - 150:
            pyxel.rect(tx, horizon - th_, tw_, th_, C["stone2"])
            pyxel.rect(tx, horizon - th_, 5, th_, C["stone1"])
            pyxel.rect(tx + tw_ - 5, horizon - th_, 5, th_, C["stone1"])
            pyxel.rect(tx + 2, horizon - th_ - 3, tw_ - 4, 3, C["stone1"])
            for ny in range(horizon - th_ + 26, horizon - 6, 9):
                pyxel.line(tx + 6, ny, tx + tw_ - 7, ny, C["stone1"])
            pyxel.rect(tx + 7, horizon - th_ + 6, tw_ - 14, 14, C["neon0"])  # 上の看板（字はない）
            pyxel.rect(tx + 9, horizon - th_ + 8, tw_ - 18, 10, C["cap"])
        # 高架を走る電車（緑の帯）
        ey = horizon - 16
        pyxel.rect(0, ey + 9, W, 3, C["asph1"])
        for px_ in range(10, W, 46):
            pyxel.rect(px_, ey + 12, 3, 4, C["asph0"])
        ex = min(W - 150, iso.ox + 130)
        if ex > iso.ox + 110:
            for k in range(3):
                cx_ = ex + k * 46
                pyxel.rect(cx_, ey, 44, 9, C["metal2"])
                pyxel.rect(cx_, ey + 5, 44, 2, C["plant1"])
                for wx in range(cx_ + 4, cx_ + 40, 9):
                    pyxel.rect(wx, ey + 1, 6, 3, C["win0"])
        pyxel.rect(0, horizon, W, 8, C["asph0"])
        _bands(W, ("asph2", "asph1"), horizon + 8, height)
        # スクランブル交差点: 横・ななめの横断歩道
        for x in range(0, W, 9):  # 奥の横断歩道（横一列のしま）
            pyxel.rect(x, horizon + 10, 5, 6, C["cap"])
        for k in range(0, 40):  # ななめの横断歩道（左下から右上へ、2 本）
            for base in (40, W - 200):
                sx = base + k * 6
                sy = height - 6 - k * 2
                if horizon + 20 < sy < height - 2 and 0 <= sx < W:
                    pyxel.line(sx, sy, sx + 3, sy - 6, C["cap"])
                    pyxel.line(sx + 1, sy, sx + 4, sy - 6, C["cap"])
        return "asph0"
    if stage == "city":  # 地方都市（川越のイメージ）: 黒い蔵造りの町並みと鐘つき堂。店より奥
        _bands(W, ("day0", "day1", "day2"), 0, horizon)
        for i, x in enumerate(range(-14, W, 50)):
            if iso.ox - 190 < x < iso.ox + 150:
                continue
            top = horizon - 36 + (i * 7) % 10
            bw = 44
            pyxel.rect(x, top, bw, horizon - top, C["sumi0" if i % 2 else "sumi1"])  # 黒しっくいの壁
            pyxel.rect(x - 4, top - 4, bw + 8, 5, C["metal0"])                       # 重い瓦の軒
            pyxel.tri(x - 5, top - 4, x + bw + 5, top - 4, x + bw // 2, top - 20, C["metal1"])  # 大きな瓦屋根
            pyxel.line(x - 5, top - 4, x + bw // 2, top - 20, C["metal0"])
            pyxel.rect(x + bw // 2 - 3, top - 23, 6, 4, C["metal0"])                 # 鬼瓦
            for wx in (x + 6, x + bw - 16):                                          # 観音開きの窓
                pyxel.rect(wx, top + 6, 10, 9, C["metal0"])
                pyxel.rect(wx + 2, top + 8, 6, 5, C["win0"])
            pyxel.rect(x + 2, horizon - 12, bw - 4, 2, C["cedar0"])                  # のれん掛け
            for k in range(3):
                pyxel.rect(x + 6 + k * 12, horizon - 10, 9, 7, C["noren0" if (i + k) % 2 else "rred0"])
        bx = iso.ox + 190 if iso.ox + 220 < W else max(10, iso.ox - 240)  # 鐘つき堂（三層の木の塔）
        if 0 < bx < W - 30:
            pyxel.rect(bx + 4, horizon - 78, 16, 78, C["cedar0"])
            for k, (zy, hw) in enumerate(((78, 15), (56, 14), (34, 13))):
                pyxel.rect(bx + 12 - hw, horizon - zy - 3, hw * 2, 3, C["metal0"])
                pyxel.rect(bx + 6, horizon - zy + 2, 12, 8, C["deck0"])
            pyxel.tri(bx - 4, horizon - 81, bx + 28, horizon - 81, bx + 12, horizon - 96, C["metal1"])
            pyxel.circ(bx + 12, horizon - 68, 3, C["gold"])  # 鐘
            for z in range(horizon - 30, horizon, 6):
                pyxel.line(bx + 4, z, bx + 19, z, C["deck0"])
        pyxel.rect(0, horizon, W, 8, C["road"])
        for x in range(0, W, 12):  # 石だたみ
            pyxel.pset(x, horizon + 3, C["stone1"])
            pyxel.pset(x + 6, horizon + 6, C["stone1"])
        _bands(W, ("field1", "field0"), horizon + 8, height)
        return "field0"
    # 山あい（長野の湖畔の森のイメージ）: 大きな山、湖、対岸の森、白樺と針葉樹
    if lake is not None:
        horizon = round(lake[0])
    shore = horizon - (LAKE_H if lake is None else round(lake[1]))  # 湖の対岸の高さ
    _bands(W, ("sky1", "sky2", "sky3"), 0, shore + 6)
    drop = horizon - 176  # 手前の草地のものは、岸といっしょに下がる
    peak = W * 0.62
    for x in range(W):
        d = abs(x - peak)
        big = max(0.0, 78 - d * 0.42) + 5 * math.sin(x / 9) * (d < 60) + 6 * math.exp(-((x - peak - 34) / 22) ** 2)  # 二つ頭の火山
        ridge = 24 + 9 * math.sin(x / 41 + 1) + 4 * math.sin(x / 13)
        top = shore - max(big, 0)
        if big > 0:
            pyxel.line(x, top, x, shore, C["haze0"])
            snowline = 14 if winter else 62
            if big > snowline:
                pyxel.line(x, top, x, top + (big - snowline) * (0.9 if winter else 0.5), C["snow"])
        pyxel.line(x, shore - ridge, x, shore, C["haze1"])
    for x in range(0, W, 5):  # 対岸の森（針葉樹のぎざぎざ）
        h = 7 + (x * 7) % 5
        pyxel.tri(x - 3, shore, x + 3, shore, x, shore - h, C["tree0" if (x // 5) % 2 else "tree1"])
        if winter:
            pyxel.pset(x, shore - h, C["snow"])
    lake = ("sky3", "tile2") if winter else ("water2", "water1")  # 冬は薄氷
    _bands(W, lake, shore, horizon)
    for k in range(40):  # 湖面のきらめき
        lx, ly = (k * 53) % W, shore + 3 + (k * 7) % max(1, horizon - shore - 5)
        pyxel.line(lx, ly, lx + 5 + k % 4, ly, C["snow" if winter else "water3"])
    for x in range(int(peak) - 60, int(peak) + 60, 3):  # 山の映りこみ
        pyxel.line(x, shore + 1, x, shore + 5 - abs(x - peak) // 14, C["tile1" if winter else "water0"])
    _bands(W, ("snow", "sky3") if winter else ("meadow1", "meadow0"), horizon, height)
    left, right = iso.p(0, GD)[0], iso.p(iso.gw, 0)[0]
    jx = min(W - 70, right + 30)  # 湖へのびる木の桟橋
    if jx > right:
        pyxel.rect(jx, horizon - 6, 44, 3, C["deck1"])
        for k in range(0, 44, 10):
            pyxel.rect(jx + k, horizon - 3, 2, 5, C["deck0"])
    spots = ((left - 30, 198, 0.8, 0), (left - 58, 224, 1.0, 1), (left - 96, 206, 0.9, 0), (left - 130, 236, 1.1, 1),
             (left - 170, 212, 0.9, 0), (right + 20, 200, 0.8, 1), (right + 50, 232, 1.1, 0), (right + 92, 210, 0.9, 1),
             (right + 130, 240, 1.1, 0), (right + 170, 214, 0.9, 1))
    for x, y, sc, kind in sorted(spots, key=lambda k: k[1]):
        if 6 < x < W - 6:
            (birch if kind else tree)(x, y + drop, sc, winter)
    return "sky3" if winter else "meadow0"


# =========================================================================
# 人
# =========================================================================
SKINS = ("skin0", "skin1", "skin0", "skin2")
HAIRS = ("hair0", "hair1", "hair2", "hair3", "hair0")
TOWELS = ("towel0", "towel1", "towel2", "towel3", "towel4")
SHIRTS = ("noren0", "accent0", "plant0", "sofa0", "metal1", "roof1", "hatred")  # 着替える前の服
PANTS = ("metal0", "floor0", "noren1", "bldg1")
HATS = ("felt1", "hatred", "felt0")


# 客層ごとの見た目（kind = customer.ctype）。なければ、ふつうの見た目
KIND_HAIR = {"bather": ("hair2", "hair2", "hair0", "hair1", "hair2")}                  # 風呂好きは年配が多め
KIND_SHIRT = {"sauner": ("plant0", "hatred", "accent0", "roof1"), "family": ("towel4", "towel2", "towel1", "towel3"),
              "bather": ("house1", "metal2", "stone1", "roof1"), "worker": ("bldg1", "metal0", "bldg1", "metal1")}


def person(sx, sy, look, pose="stand", hat=False, face=1, clothed=False, kind=None, mood=None, own=None):
    """足もとが (sx, sy)。pose: stand / walk / sit / lie / bath。clothed: 着替える前（服を着ている）。

    own: 店のグッズ {"hat": 色, "tshirt": (地の色, マークの色), "towel": 色}（ある分だけ。その色で身につける）。

    kind: 客層（sauner / bather / family / worker）で見た目が変わる。
    mood: 表情（sweat 汗 / cold 水風呂 / relax お風呂 / totonou ととのう / sad 不満）。
    """
    sk = C[SKINS[look % len(SKINS)]]
    hairs = KIND_HAIR.get(kind, HAIRS)
    hr = C[hairs[(look >> 3) % len(hairs)]]
    tw = C[TOWELS[(look >> 6) % len(TOWELS)]]
    own = own or {}
    hat_col = C[HATS[(look >> 9) % len(HATS)]] if hat else None
    if hat and own.get("hat") is not None:
        hat_col = own["hat"]
    if own.get("towel") is not None:
        tw = own["towel"]
    child = kind == "family" and (look >> 12) % 2 == 0   # 家族連れの半分は子ども（背が低い）
    if pose == "bath":  # 湯の中: 頭と肩だけ
        pyxel.rect(sx - 4, sy - 6, 9, 4, sk)
        pyxel.circ(sx, sy - 10, 4, sk)
        pyxel.rect(sx - 4, sy - 15, 9, 3, hr)
        if kind == "bather":  # 風呂好きは、頭に手ぬぐい
            pyxel.rect(sx - 3, sy - 17, 7, 2, C["towel0"])
        pyxel.line(sx - 6, sy - 2, sx + 6, sy - 2, C["water3"])
        _face(sx, sy - 10, face, mood)
        return
    if pose == "lie":  # 寝そべる（右上に頭）
        pyxel.line(sx - 10, sy, sx + 6, sy - 6, sk)
        pyxel.line(sx - 10, sy + 1, sx + 6, sy - 5, sk)
        pyxel.rect(sx - 4, sy - 5, 8, 4, tw)
        pyxel.circ(sx + 8, sy - 9, 4, sk)
        pyxel.rect(sx + 6, sy - 14, 7, 3, hr)
        _face(sx + 8, sy - 9, 1, mood)
        return
    legs = 4 if pose == "sit" else (4 if child else 7)
    body = 6 if child else 8
    top = sy - legs - body
    step = (pyxel.frame_count // 6 + look) % 2 if pose == "walk" else 0
    if pose == "sit":
        pyxel.rect(sx - 3, sy - legs, 7, 2, sk)
        pyxel.rect(sx - 3 + 5 * (face > 0), sy - legs, 2, legs, sk)
    else:
        pyxel.rect(sx - 3, sy - legs + step, 2, legs - step, sk)
        pyxel.rect(sx + 1, sy - legs + 1 - step, 2, legs - 1 + step, sk)
    pyxel.rect(sx - 4, top, 9, body, sk)
    pyxel.rect(sx - 4, sy - legs - 4, 9, 5, tw)
    pyxel.rect(sx - 6, top + 1, 2, body - 3, sk)
    pyxel.rect(sx + 5, top + 1, 2, body - 3, sk)
    if clothed:  # 服: シャツ（長そで）とズボン。客層で色と形が変わる
        shirts = KIND_SHIRT.get(kind, SHIRTS)
        shirt, pants = C[shirts[(look >> 4) % len(shirts)]], C[PANTS[(look >> 11) % len(PANTS)]]
        if own.get("tshirt") is not None and kind != "worker":  # 店の T シャツ（胸にマークの色）
            shirt = own["tshirt"][0]
        pyxel.rect(sx - 4, top, 9, body, shirt)
        pyxel.rect(sx - 6, top + 1, 2, body - 3, shirt)
        pyxel.rect(sx + 5, top + 1, 2, body - 3, shirt)
        if kind == "worker":  # 仕事帰り: スーツに白いえりとネクタイ
            pants = shirt
            pyxel.rect(sx - 1, top, 3, 2, C["towel0"])
            pyxel.line(sx, top + 1, sx, top + 4, C["hatred" if (look >> 5) % 2 else "noren1"])
        elif kind == "sauner":  # サウナー: 半そで（うでが出る）
            pyxel.rect(sx - 6, top + 3, 2, body - 5, sk)
            pyxel.rect(sx + 5, top + 3, 2, body - 5, sk)
        if pose != "sit":
            short = 2 if kind in ("sauner", "family") else 0  # 半ズボン
            pyxel.rect(sx - 3, sy - legs + step, 2, max(1, legs - step - 1 - short), pants)
            pyxel.rect(sx + 1, sy - legs + 1 - step, 2, max(1, legs - 2 + step - short), pants)
        else:
            pyxel.rect(sx - 3, sy - legs, 7, 2, pants)
    if clothed and own.get("tshirt") is not None and kind != "worker":
        pyxel.rect(sx - 1, top + 2, 3, 3, own["tshirt"][1])
    if clothed:
        pass
    elif kind == "sauner" and pose != "sit":  # サウナー: 首にタオル
        pyxel.rect(sx - 4, top, 9, 2, C["towel0"])
        pyxel.rect(sx - 4, top + 2, 2, 3, C["towel0"])
        pyxel.rect(sx + 3, top + 2, 2, 3, C["towel0"])
    pyxel.circ(sx, top - 4, 4, sk)
    if hat_col is not None:
        pyxel.circ(sx, top - 8, 4, hat_col)
        pyxel.rect(sx - 4, top - 8, 9, 3, hat_col)
        pyxel.rect(sx - 6, top - 6, 13, 2, hat_col)
    else:
        pyxel.rect(sx - 4, top - 9, 9, 3, hr)
        pyxel.rect(sx - 4 if face > 0 else sx + 3, top - 7, 2, 3, hr)
        if child:  # 子ども: 前髪をそろえる
            pyxel.rect(sx - 3, top - 7, 7, 1, hr)
        elif kind == "worker":  # 仕事帰り: 七三分け（分け目のすき間と、流した前髪）
            px = sx - 2 if face > 0 else sx + 2
            pyxel.pset(px, top - 7, sk)
            pyxel.rect(px + 1 if face > 0 else px - 4, top - 6, 4, 1, hr)
    _face(sx, top - 4, face, mood)


def _face(cx, cy, face, mood):
    """顔: 目を 2 つと、気分の印。cx, cy は頭の真ん中。"""
    line = C["line"]
    lx, rx = (cx - 1, cx + 2) if face > 0 else (cx - 2, cx + 1)  # 向いているほうへ寄せる
    if mood in ("cold", "relax", "totonou"):  # 目を閉じる（横に 2 つ）
        pyxel.line(lx - 1, cy, lx, cy, line)
        pyxel.line(rx, cy, rx + 1, cy, line)
    else:
        pyxel.pset(lx, cy, line)
        pyxel.pset(rx, cy, line)
    if mood in ("sweat", "totonou", "relax"):  # ほてり
        pyxel.pset(lx - 1, cy + 2, C["pink"])
        pyxel.pset(rx + 1, cy + 2, C["pink"])
    if mood == "sweat":  # 汗のしずく
        pyxel.pset(cx + 5, cy - 2, C["water3"])
        pyxel.rect(cx + 5, cy - 1, 1, 2, C["water2"])
    elif mood == "cold":  # ぶるっ
        pyxel.pset(cx - 6, cy - 1, C["water3"])
        pyxel.pset(cx + 6, cy + 1, C["water3"])
    elif mood == "totonou":  # にっこり・ほわほわ
        mx = (lx + rx) // 2
        pyxel.line(mx, cy + 2, mx + 1, cy + 2, line)  # 口は 2px（長いと、ひげに見える）
        k = (pyxel.frame_count // 12) % 3
        for i, (dx, dy) in enumerate(((-3, -8), (2, -10), (5, -7))):
            pyxel.pset(cx + dx, cy + dy - (i == k), C["towel0"])
    elif mood == "relax":
        pyxel.pset((lx + rx) // 2, cy + 2, line)
    elif mood == "sad":  # まゆが下がる・への字
        pyxel.pset(lx - 1, cy - 2, line)
        pyxel.pset(rx + 1, cy - 2, line)
        mx = (lx + rx) // 2
        pyxel.line(mx, cy + 3, mx + 1, cy + 3, line)


def staff(sx, sy, band=True):
    """スタッフ（足もとが sx, sy）。band: 頭に白いはちまき（熱波師）。受付は、はちまきの代わりに首に金のスカーフ。"""
    pyxel.rect(sx - 4, sy - 16, 9, 9, C["staff"])
    pyxel.line(sx - 4, sy - 16, sx + 4, sy - 8, C["towel0"])
    pyxel.rect(sx - 6, sy - 15, 2, 5, C["skin0"])
    pyxel.rect(sx + 5, sy - 15, 2, 5, C["skin0"])
    pyxel.circ(sx, sy - 20, 4, C["skin0"])
    pyxel.rect(sx - 4, sy - 25, 9, 3, C["hair1"])
    if band:
        pyxel.rect(sx - 5, sy - 21, 11, 2, C["towel0"])
    else:
        pyxel.rect(sx - 4, sy - 16, 9, 2, C["gold"])
    pyxel.pset(sx - 1, sy - 19, C["line"])  # 目（はちまきの下）
    pyxel.pset(sx + 2, sy - 19, C["line"])


# 熱波師の見た目（text_ja.MASTER_NAMES と同じ順）。hair: short / long / bun / spiky / none / pony、
# band: はちまきの色、hat: サウナハットの色、extra: beard（ひげ）/ ears（クマ耳のフード）/ cheek（ほほ）/ calm（目を閉じる）
MASTER_LOOKS = (
    dict(skin="skin1", hair="short", hair_col="hair1", shirt="red", band="towel0", wide=True),            # 猪上マサ
    dict(skin="skin0", hair="long", hair_col="hair0", shirt="pink", neck="towel0", extra=("cheek",)),      # 鱒山みなみ
    dict(skin="skin0", hair="bun", hair_col="hair1", shirt="noren1", band="gold", extra=("cheek",)),       # 六塔あつ子
    dict(skin="skin0", hair="spiky", hair_col="hair0", shirt="water2", band="towel0"),                     # 箸置サトル
    dict(skin="skin1", hair="none", hair_col="hair1", shirt="plant1", hat="felt1", extra=("calm",)),       # 林ねつろう
    dict(skin="skin1", hair="short", hair_col="hair0", shirt="fire1", band="red", wide=True, extra=("beard",)),  # バーン足立
    dict(skin="skin0", hair="pony", hair_col="hair3", shirt="gold", band="water2"),                        # マッキー山上
    dict(skin="skin1", hair="short", hair_col="hair2", shirt="noren0", neck="towel0", extra=("beard",)),   # 伝説のユウ
    dict(skin="skin0", hair="none", hair_col="hair0", shirt="sky2", extra=("ears", "cheek")),              # 熱クマ
)


def master_look(who):
    return MASTER_LOOKS[who % len(MASTER_LOOKS)]


# 受付・清掃・調理の顔: 番号から肌・髪・小物を決める。役職ごとに服の色と、かぶり物が決まっている
_STAFF_HAIR = ("short", "long", "bun", "pony", "short", "spiky", "long", "short")
_STAFF_HAIR_COL = ("hair1", "hair0", "hair2", "hair3")
_STAFF_EXTRA = ((), ("cheek",), (), ("cheek",), ("calm",), (), ("beard",), ())
_ROLE_LOOK = {"front": dict(shirt="noren1", neck="gold"), "clean": dict(shirt="water2", band="towel0"),
              "cook": dict(shirt="towel0", chef=True)}


def staff_look(role, who):
    """受付・清掃・調理のスタッフの見た目（master_portrait と同じ形）。"""
    look = dict(skin=("skin0", "skin1")[(who // 2) % 2], hair=_STAFF_HAIR[who % len(_STAFF_HAIR)],
                hair_col=_STAFF_HAIR_COL[(who * 3 + len(role)) % len(_STAFF_HAIR_COL)],
                extra=_STAFF_EXTRA[who % len(_STAFF_EXTRA)])
    look.update(_ROLE_LOOK.get(role, {}))
    return look


def staff_portrait(x, y, role, who, u=3):
    """受付・清掃・調理の顔の絵。"""
    master_portrait(x, y, who, u, staff_look(role, who))


def master_portrait(x, y, who, u=3, look=None):
    """熱波師の顔の絵（16×16 マス。1 マス u px。左上が x, y）。応募者の札に出す。look を渡すと、その見た目で描く。"""
    look = look or master_look(who)
    extra = look.get("extra", ())

    def box(cx, cy, w, h, col):
        pyxel.rect(x + cx * u, y + cy * u, w * u, h * u, C[col])
    sk, hr = look["skin"], look["hair_col"]
    box(0, 0, 16, 16, "ui1")
    wide = 2 if look.get("wide") else 0
    box(3 - wide // 2, 12, 10 + wide, 4, look["shirt"])   # 肩と胸
    box(2 - wide // 2, 13, 12 + wide, 3, look["shirt"])
    box(6, 10, 4, 2, sk)                                  # 首
    if look.get("neck"):                                  # 首のタオル
        box(4, 12, 8, 1, look["neck"])
        box(4, 13, 2, 2, look["neck"])
        box(10, 13, 2, 2, look["neck"])
    if "ears" in extra:                                   # クマ耳のフード
        box(2, 1, 3, 3, "hair0")
        box(11, 1, 3, 3, "hair0")
        box(3, 2, 10, 9, "hair0")
        box(3, 2, 1, 1, "skin2")
        box(12, 2, 1, 1, "skin2")
    if look["hair"] == "long":                            # うしろ髪は顔より先に
        box(3, 3, 10, 9, hr)
    elif look["hair"] == "pony":
        box(12, 5, 2, 6, hr)
    box(4, 3, 8, 8, sk)                                   # 顔
    if look["hair"] in ("short", "long", "bun", "pony"):
        box(4, 2, 8, 2, hr)
        box(4, 4, 1, 2, hr)
        box(11, 4, 1, 2, hr)
    elif look["hair"] == "spiky":
        box(4, 3, 8, 1, hr)
        for cx in (4, 6, 8, 10):
            box(cx, 1, 1, 2, hr)
        box(5, 2, 6, 1, hr)
    if look["hair"] == "bun":                             # おだんご
        box(7, 0, 3, 2, hr)
    if look.get("hat"):                                   # サウナハット
        box(5, 0, 6, 2, look["hat"])
        box(4, 2, 8, 2, look["hat"])
        box(3, 4, 10, 1, look["hat"])
    if look.get("chef"):                                  # コック帽
        box(4, 0, 8, 3, "towel0")
        box(5, 3, 6, 1, "towel0")
        box(4, 3, 8, 1, "tile0")
    if look.get("band"):                                  # はちまき
        box(4, 4, 8, 1, look["band"])
        box(12, 4, 1, 2, look["band"])
    if "calm" in extra:                                   # 目を閉じる
        box(5, 7, 2, 1, "line")
        box(9, 7, 2, 1, "line")
    else:
        box(6, 6, 1, 2, "line")
        box(9, 6, 1, 2, "line")
    if "cheek" in extra:
        box(5, 8, 1, 1, "pink")
        box(10, 8, 1, 1, "pink")
    if "beard" in extra:                                  # ひげ
        box(4, 9, 8, 2, hr)
        box(5, 8, 1, 1, hr)
        box(10, 8, 1, 1, hr)
        box(7, 9, 2, 1, sk)
    else:
        box(7, 9, 2, 1, "line")                           # 口


def _master(sx, sy, move, who=None):
    """熱波師。得意技でかかげる物が変わる（タオル / うちわ / 演舞の旗）。who: 名前のある人の見た目。"""
    staff(sx, sy)
    pyxel.rect(sx - 5, sy - 21, 11, 2, C["red"])  # 赤いはちまき
    if who is not None:  # その人の服・肌・髪・はちまきの色に
        look = master_look(who)
        sk = C[look["skin"]]
        pyxel.rect(sx - 4, sy - 16, 9, 9, C[look["shirt"]])
        pyxel.rect(sx - 6, sy - 15, 2, 5, sk)
        pyxel.rect(sx + 5, sy - 15, 2, 5, sk)
        pyxel.circ(sx, sy - 20, 4, sk)
        top = look.get("hat") or ("hair0" if "ears" in look.get("extra", ()) else None)
        if top:  # サウナハット・フード
            pyxel.rect(sx - 4, sy - 25, 9, 4, C[top])
        elif look["hair"] != "none":
            pyxel.rect(sx - 4, sy - 25, 9, 3, C[look["hair_col"]])
        if look["hair"] in ("long", "pony"):
            pyxel.rect(sx + 4, sy - 23, 2, 6, C[look["hair_col"]])
        elif look["hair"] == "bun":
            pyxel.rect(sx - 1, sy - 27, 3, 2, C[look["hair_col"]])
        band = look.get("band") or look.get("neck")
        if look.get("band"):
            pyxel.rect(sx - 5, sy - 21, 11, 2, C[band])
        elif look.get("neck"):
            pyxel.rect(sx - 4, sy - 16, 9, 2, C[band])
        pyxel.pset(sx - 1, sy - 19, C["line"])
        pyxel.pset(sx + 2, sy - 19, C["line"])
    if move == "fan":  # 大うちわ
        pyxel.line(sx + 6, sy - 14, sx + 9, sy - 26, C["cedar0"])
        pyxel.circ(sx + 10, sy - 29, 5, C["fire1"])
    elif move == "show":  # 両手に旗
        for d in (-1, 1):
            pyxel.line(sx + 6 * d, sy - 14, sx + 8 * d, sy - 30, C["metal1"])
            pyxel.rect(min(sx + 8 * d, sx + 8 * d + 6 * d), sy - 30, 6, 4, C["fire1" if d > 0 else "water2"])
    elif move == "calm":  # 胸の前で静かに
        pyxel.rect(sx - 6, sy - 14, 13, 3, C["towel0"])
    else:  # タオル回し
        pyxel.line(sx + 6, sy - 14, sx + 7, sy - 24, C["skin0"])
        pyxel.rect(sx + 4, sy - 31, 10, 7, C["towel0"])


# =========================================================================
# 建物と部屋（変わったときだけ描き直して、絵として取っておく）
# =========================================================================
WARM_WALL = {"sauna": "cedar3", "loyly": "cedar3", "tent": "felt1"}
TILE_WALL = ("water", "single", "wash", "bath", "soda", "jet", "steam", "salt")


def room_rect(room):
    """部屋の範囲（平面図の px）。room は game.rooms の 1 件か Facility。"""
    get = room.get if isinstance(room, dict) else lambda k: getattr(room, k)
    x, y, w, d = get("x"), get("y"), get("w"), get("d")
    return x * c.CELL, y * c.CELL, (x + w) * c.CELL, (y + d) * c.CELL


# 内装のテーマ: 建物の色の名前 → テーマの色の名前
THEMES = {
    "wa": dict(wall2="sumi1", wall1="sumi0", wall0="sumi0", cap="hinoki0", floor1="hinoki1", floor0="deck1",
               concrete0="sumi2", concrete1="stone1"),
    "nordic": dict(wall2="white0", wall1="white1", wall0="white2", cap="white0", floor1="birch0", floor0="birch1",
                   concrete0="white2", concrete1="white1", noren0="tile0", noren1="tile1"),
    "retro": dict(wall2="rtile2", wall1="rtile1", wall0="rtile0", cap="tile3", floor1="tile1", floor0="tile0",
                  concrete0="tile2", concrete1="tile3", noren0="rred0", noren1="rred1"),
    "industrial": dict(wall2="conc2", wall1="conc1", wall0="conc0", cap="steel1", floor1="steel0", floor0="metal0",
                       concrete0="conc0", concrete1="conc1", noren0="metal0", noren1="steel1"),
    "cabin": dict(wall2="log2", wall1="log1", wall0="log0", cap="cedar4", floor1="deck1", floor0="deck0",
                  concrete0="deck2", concrete1="deck1", noren0="plant0", noren1="tree1"),
}
_THEME = {}  # いま描いているテーマ（draw_building が決める）


def T(name):
    """テーマに合わせた色（テーマがなければそのまま）。"""
    return C[_THEME.get(name, name)]


def _wall_color(kind):
    if kind in WARM_WALL:
        return "cedar3", "cedar2"
    if kind in TILE_WALL:
        return "tile2", "tile1"
    if kind == "open_bath":
        return "rock1", "rock0"
    return _THEME.get("wall2", "wall2"), _THEME.get("wall1", "wall1")


def draw_building(iso, game, floor, font, look=None, clear=None):
    """背景・建物・部屋（動かないもの）を描く。look: ためしに見る (テーマ, 外観)。
    clear に色の番号を渡すと、背景は描かずにその色でぬる（メイン画面が背景を別に描いて重ねる）。"""
    theme, facade = look or (getattr(game, "theme", "standard"), getattr(game, "facade", "standard"))
    _THEME.clear()
    _THEME.update(THEMES.get(theme, {}))
    # 屋外の列: 1 階は更衣室より右の手前（山あいは森の庭、地方都市は坪庭）。2 階は手前がぜんぶベランダ。
    # ビルの中の店（都心）: 1 階に屋外はなく、2 階は屋上（奥も手前もデッキで、壁は低い立ち上がりだけ）
    roof = bool(game.stage.get("rooftop"))
    yx = game.gate[1] if floor == 0 else 0
    if roof and floor == 0:
        yx = game.width
    deck = roof and floor > 0
    wall_h = 8 if deck else WALL_H
    scene = loc.STAGES[game.location].get("scene", game.location)
    yard = "forest" if game.stage.get("outdoor") and floor == 0 else ("garden" if scene == "city" and floor == 0 else "terrace")
    winter = yard == "forest" and game.season == 3
    shadow = background(iso, game.location, c.SCREEN_H, winter, pier_lake(iso, game) if clear is None else None)
    if clear is not None:
        pyxel.cls(clear)
    p, GW = iso.p, game.width
    # 地面の影と土台
    pts = [p(-0.6, -0.6), p(GW + 0.6, -0.6), p(GW + 0.6, GD + 0.6), p(-0.6, GD + 0.6)]
    night = scene == "tokyo"  # 夜の街: 店の明かりが地面にもれる
    if night:
        for grow, col in ((2.6, "lit0"), (1.4, "lit1")):  # べた塗りの 2 段（網点だと、拡大したときにざらつく）
            g2 = [p(-grow, -grow), p(GW + grow, -grow), p(GW + grow, GD + grow), p(-grow, GD + grow)]
            iso.quad(*[(x, y + 5) for x, y in g2], C[col])
    iso.quad(*[(x, y + 5) for x, y in pts], C[shadow])
    cy0, cy1 = c.ZONES["up"][1], c.ZONES["down"][0]
    side0, side1 = {"forest": ("deck0", "deck1"), "garden": ("stone0", "stone1"), "terrace": ("metal1", "metal2")}[yard]
    iso.quad(p(0, GD), p(yx, GD), p(yx, GD, -6), p(0, GD, -6), C["wall0"])
    iso.quad(p(yx, GD), p(GW, GD), p(GW, GD, -6), p(yx, GD, -6), C[side0])  # 屋外の列の土台の断面
    iso.quad(p(GW, cy1), p(GW, GD), p(GW, GD, -6), p(GW, cy1, -6), C[side1])
    iso.quad(p(GW, 0), p(GW, cy1), p(GW, cy1, -6), p(GW, 0, -6), C["wall1"])
    # 床（部屋を置けるところはコンクリート、ロビーの廊下は板張り、浴場の通路はタイル。屋外の列は草地・砂利・デッキ）
    iso.floor(0, 0, GW, GD, T("concrete0"))
    _yard_ground(iso, yard, yx, 0 if deck else cy1, GW, winter)
    spots = game.spots() if floor == 0 else []
    for spot in spots:
        _spot_ground(iso, spot, winter)
    bx = game.gate[0] if floor == 0 else 0  # ここから右は浴場の通路
    iso.floor(0, cy0, bx, cy1, T("floor1"))
    for i in range(1, bx * 2):
        pyxel.line(*p(i / 2, cy0), *p(i / 2, cy1), T("floor0"))
    iso.floor(bx, cy0, GW, cy1, C["tile2"])
    for i in range(bx * 2, GW * 2):
        pyxel.line(*p(i / 2, cy0), *p(i / 2, cy1), C["tile1"])
    for k in (1, 2, 3):
        pyxel.line(*p(bx, cy0 + k / 2), *p(GW, cy0 + k / 2), C["tile1"])
    hall = game.hall if floor == 0 else None  # 右どなりの名物の部屋は、建物を描いたあとに描く
    rooms = [r for r in game.rooms if r["floor"] == floor and r is not hall]
    taken = {(cx, cy) for r in rooms for cx in range(r["x"], r["x"] + r["w"]) for cy in range(r["y"], r["y"] + r["d"])}
    decor = [d for d in getattr(game, "decor", ()) if d["floor"] == floor]
    taken |= {(d["x"], cy) for d in decor for cy in range(*c.ZONES[d["side"]])}
    for side in ("up", "down"):  # 空いているマスに目印（ここに建てられる）
        for cy in range(*c.ZONES[side]):
            for cx in range(GW):
                if (cx, cy) not in taken:
                    if any(sd == side and x0 <= cx < x1 for _, sd, x0, x1 in spots):
                        continue  # 地形（ボイラー室・川・森）: 建てられない
                    if deck or (side == "down" and cx >= yx):
                        pyxel.pset(*p(cx + 0.5, cy + 0.5), C["stone1" if winter else YARD_DOT[yard]])
                    else:
                        pyxel.pset(*p(cx + 0.5, cy + 0.5), T("concrete1"))

    # 奥の壁（奥の壁に接する部屋のうしろは、その部屋の素材）
    if deck:  # 屋上: 奥のふちの向こうに看板と給水タンク。立ち上がりはコンクリート
        _roof_back(iso, GW)
    iso.wall_y(0, 0, GW, wall_h, C["conc2"] if deck else T("wall2"))
    wall_end = 0 if deck else (cy1 if yx == 0 else GD)  # 屋外の列には壁がない（2 階のベランダ・屋上）
    iso.wall_x(0, 0, wall_end, wall_h, T("wall1"))
    if theme == "cabin":  # 丸太の段
        for z in range(5, wall_h, 5):
            pyxel.line(*p(0, 0, z), *p(GW, 0, z), C["log0"])
            pyxel.line(*p(0, 0, z), *p(0, wall_end, z), C["log0"])
    elif theme == "retro":  # タイルの目地
        for z in range(4, wall_h, 4):
            pyxel.line(*p(0, 0, z), *p(GW, 0, z), C["rtile1"])
    if yx == 0:  # ベランダの左の手すり
        _fence_x(iso, yard, 0, 0 if deck else cy1, GD)
    for r in rooms:
        a, b = _wall_color(r["kind"])
        if r["y"] == 0:
            tx0, tx1 = r["x"], r["x"] + r["w"]
            iso.wall_y(0, tx0, tx1, wall_h, C[a])
            if r["kind"] in WARM_WALL:
                for z in range(6, wall_h, 6):
                    pyxel.line(*p(tx0, 0, z), *p(tx1, 0, z), C["cedar2"])
            elif r["kind"] in TILE_WALL:
                for z in range(0, wall_h, 7):
                    pyxel.line(*p(tx0, 0, z), *p(tx1, 0, z), C["tile1"])
        if r["x"] == 0 and r["y"] < wall_end:
            iso.wall_x(0, r["y"], r["y"] + r["d"], wall_h, C[b])
    for z, col in ((2, "wall0"), (3, "wall0"), (wall_h - 4, "wall1")):  # 巾木と、天井ぎわの回り縁
        pyxel.line(*p(0, 0, z), *p(GW, 0, z), T(col))
        pyxel.line(*p(0, 0, z), *p(0, wall_end, z), T("wall0"))
    if deck:  # コンクリートの立ち上がりに、目地と笠木
        pyxel.line(*p(0, 0, 3), *p(GW, 0, 3), C["conc1"])
        pyxel.line(*p(0, 0, wall_h - 1), *p(GW, 0, wall_h - 1), C["conc1"])
        pyxel.line(*p(0, 0, wall_h), *p(GW, 0, wall_h), C["steel0"])
    else:
        pyxel.line(*p(0, 0, wall_h), *p(GW, 0, wall_h), T("cap"))
        pyxel.line(*p(0, 0, wall_h), *p(0, wall_end, wall_h), T("cap"))
    # 入口（1 階の左の壁、廊下の高さ）に外観とのれん
    if floor == 0:
        _facade(iso, facade, cy0, cy1, wall_end)
        if facade == "sento":  # 破風の屋根の上に看板をあげる
            _sento_roof(iso, cy0, cy1)
            _store_sign(iso, game, p(0, cy0 - 1.2, wall_h + 20), font)
        else:
            _store_sign(iso, game, p(0, cy0 - 1.2, wall_h - 2), font)
        for k in range(3):
            a = p(0, cy0 + 0.3 + k * 0.5, 30)
            iso.quad(a, (a[0] - 5, a[1] + 3), (a[0] - 5, a[1] + 19), (a[0], a[1] + 16),
                     T("noren1" if k % 2 else "noren0"))
        a = p(0, cy0 + 1.0, 30)
        label(_draw_text, a[0] - 5, a[1] + 4, "ゆ", "text", font)
    if deck:  # 屋上の階段は、塔屋（出入口の小屋）の中。とびらは手前の面
        x0, y0, y1 = GW - 1.3, cy0 + 0.15, cy1 - 0.15
        iso.box(x0, y0, GW, y1, 0, 20, C["conc2"], C["conc1"], C["conc0"], C["steel0"])
        iso.quad(p(x0 + 0.35, y1, 0), p(x0 + 0.95, y1, 0), p(x0 + 0.95, y1, 14), p(x0 + 0.35, y1, 14), C["glow"])
        pyxel.line(*p(x0 + 0.65, y1, 0), *p(x0 + 0.65, y1, 14), C["fire1"])
    elif game.has_2f:  # 階段（廊下の右端）
        sx = loc.stairs_x(game.width)
        # 右どなりに名物の部屋があるときは、入口をふさがないように、廊下の奥がわに寄せる
        near = c.CORRIDOR_Y + (c.CORRIDOR_H // 2 if hall is not None else c.CORRIDOR_H - 2)
        for k in range(4):
            iso.pbox(sx + k * 2.5, c.CORRIDOR_Y + 2, sx + k * 2.5 + 2.5, near, 0,
                     4 + k * 4, C["deck2"], C["deck0"], C["deck1"])

    things = [(r["x"] + r["y"], r["x"], 0, r) for r in rooms] + \
             [(d["x"] + c.ZONES[d["side"]][0], d["x"], 1, d) for d in decor] + \
             [(sp[2] + c.ZONES[sp[1]][0], sp[2], 2, sp) for sp in spots if sp[0] != "river"]
    for *_, thing in sorted(things, key=lambda k: k[:3]):  # 奥から順に
        if isinstance(thing, tuple):
            _spot(iso, thing, winter)
        elif "kind" in thing and "id" in thing:
            _room(iso, game, thing, game.world.by_id[thing["id"]], font)
        else:
            _decor(iso, thing)
    _yard_edge(iso, yard, yx, cy1, GW, rooms, winter)
    for r in rooms:  # 湖の桟橋: 庭のふちの外へのびる。庭の木のあとに描く
        if r["kind"] == "pier":
            _pier_out(iso, r["x"], font)
    if hall is not None:
        _hall(iso, game, hall, game.world.by_id[hall["id"]], font, shadow)


def _roof_back(iso, width):
    """屋上の奥のふちの向こう: ネオンの看板（温泉マーク）と給水タンク。"""
    p, y = iso.p, -0.2
    x0, x1 = 2.0, 7.5
    for x in (x0 + 0.3, (x0 + x1) / 2, x1 - 0.3):  # 鉄骨の脚
        pyxel.line(*p(x, y, 0), *p(x, y, 22), C["steel1"])
    iso.quad(p(x0, y, 22), p(x1, y, 22), p(x1, y, 50), p(x0, y, 50), C["night0"])
    for z in (22, 50):
        pyxel.line(*p(x0, y, z), *p(x1, y, z), C["neon0"])
    for x in (x0, x1):
        pyxel.line(*p(x, y, 22), *p(x, y, 50), C["neon0"])
    mx = (x0 + x1) / 2
    for k in (-1, 0, 1):  # 湯気 3 本
        for z in range(34, 45):
            pyxel.pset(*p(mx + k * 0.55 + 0.12 * math.sin(z / 1.6), y, z), C["neon1"])
    for t in range(-10, 11):  # 湯ぶねの弧
        pyxel.pset(*p(mx + t * 0.11, y, 27 + t * t / 18), C["neon1"])
    # 給水タンク: 右奥に、鉄の台と丸い胴
    cx, base = p(width - 3.0, y - 0.6, 0)
    for dx in (-7, 0, 6):
        pyxel.line(cx + dx, base, cx + dx, base - 16, C["steel1"])
    pyxel.line(cx - 7, base - 8, cx + 6, base - 14, C["steel0"])
    pyxel.line(cx - 7, base - 14, cx + 6, base - 8, C["steel0"])
    top = base - 36
    pyxel.rect(cx - 9, top, 19, 22, C["conc2"])
    pyxel.rect(cx + 4, top, 6, 22, C["conc1"])   # 右は影
    pyxel.elli(cx - 9, base - 18, 19, 7, C["conc1"])
    pyxel.elli(cx - 9, top - 3, 19, 7, C["concrete1"])
    for z in (top + 6, top + 14):  # たが
        pyxel.line(cx - 9, z, cx + 9, z, C["steel1"])


def _spot_ground(iso, spot, winter):
    """地形の地面: 川は庭を横切って手前へ流れる。森は草地（冬は雪）。"""
    art, side, x0, x1 = spot
    y0, y1 = c.ZONES[side]
    p = iso.p
    if x1 <= x0:
        return
    if art == "river":
        iso.floor(x0, y0, x1, GD, C["water1"])
        iso.floor(x0 + 0.4, y0, x1 - 0.4, GD, C["water2"])
        for k in range((x1 - x0) * 5):  # 流れのすじ
            a = p(x0 + 0.5 + (k * 0.73) % max(0.1, x1 - x0 - 1), y0 + 0.2 + (k * 0.41) % (GD - y0 - 0.4))
            pyxel.line(a[0] - 2, a[1], a[0] + 2, a[1], C["water3"])
        for xx in (x0, x1):  # 岸の石
            for k in range(6):
                a = p(xx, y0 + 0.25 + k * 0.5)
                pyxel.elli(a[0] - 3, a[1] - 2, 7, 4, C["rock1" if k % 2 else "rock0"])
    elif art == "forest":
        iso.floor(x0, y0, x1, y1, C["snow" if winter else "meadow0"])


def _spot(iso, spot, winter):
    """地形の立っているもの: ボイラー室（瓦屋根の低い小屋と薪。煙突は scenery が客のあとに描く）、森の木。"""
    art, side, x0, x1 = spot
    y0, y1 = c.ZONES[side]
    p = iso.p
    if x1 <= x0:
        return
    if art == "boiler":
        h = 10
        iso.box(x0, y0, x1, y1, 0, h, C["roof1"], C["house1"], C["house0"], C["steel0"])
        for k in range(x0 * 2 + 1, x1 * 2):  # 瓦の目
            pyxel.line(*p(k / 2, y0, h), *p(k / 2, y1, h), C["steel0"])
        iso.quad(p(x1, y0 + 1, 0), p(x1, y0 + 1.8, 0), p(x1, y0 + 1.8, 8), p(x1, y0 + 1, 8), C["cedar0"])  # 戸
        for k in range(4):  # 屋根の上の薪
            iso.box(x1 - 1.9 + k * 0.4, y1 - 1.0, x1 - 1.6 + k * 0.4, y1 - 0.3, h, 3, C["cedar2"], C["cedar1"], C["cedar0"])
    elif art == "forest":
        for k in range((x1 - x0) * 2):
            tree(*p(x0 + 0.4 + k / 2, y0 + 0.6 + (k * 1.3) % max(0.1, y1 - y0 - 1)), 0.75 + 0.15 * (k % 3), winter)


CHIMNEY_H = 36  # 煙突のてっぺんの高さ


def chimney_at(spot):
    """ボイラー室の煙突の立つマス（x, y）。建物の外がわの角に寄せる（真ん中に立てると、奥の廊下や部屋をかくす）。"""
    _, side, x0, x1 = spot
    y0, y1 = c.ZONES[side]
    return x0 + 0.7, (y1 - 0.7 if side == "down" else y0 + 0.7)


YARD_DOT = {"forest": "meadow1", "garden": "stone1", "terrace": "deck0"}


def _yard_ground(iso, yard, x0, y0, x1, winter):
    """屋外の列の地面: 森の庭は草地（冬は雪）、坪庭は砂利と飛び石、テラスはウッドデッキ。"""
    if x1 <= x0:
        return
    p = iso.p
    if yard == "forest":
        ground, tuft = ("snow", "sky3") if winter else ("meadow0", "meadow1")
        iso.floor(x0, y0, x1, GD, C[ground])
        for k in range((x1 - x0) * 5):  # 草むら（雪なら吹きだまり）
            a = p(x0 + (k * 7.3) % (x1 - x0), y0 + 0.3 + (k * 3.7) % (GD - y0 - 0.6))
            pyxel.line(a[0] - 1, a[1], a[0] + 1, a[1] - 1, C[tuft])
    elif yard == "garden":
        iso.floor(x0, y0, x1, GD, C["stone2"])
        for k in range((x1 - x0) * 9):  # 砂利のつぶ
            pyxel.pset(*p(x0 + (k * 7.3) % (x1 - x0), y0 + 0.1 + (k * 3.7) % (GD - y0 - 0.2)), C["stone1"])
        for k in range((x1 - x0) * 2):  # 通路ぞいの飛び石
            a = p(x0 + 0.3 + k / 2, y0 + 0.35 + 0.12 * (k % 2))
            pyxel.elli(a[0] - 3, a[1] - 1, 7, 3, C["rock1"])
    else:
        iso.floor(x0, y0, x1, GD, C["deck2"])
        for i in range(x0 * 3 + 1, x1 * 3):  # デッキの板の目
            pyxel.line(*p(i / 3, y0), *p(i / 3, GD), C["deck1"])


def _fence_x(iso, yard, x, y0, y1):
    """屋外の列の左右のはしの柵（低く、向こうが透ける）。"""
    post, rail = {"forest": ("deck0", "deck1"), "garden": ("hinoki1", "deck1"), "terrace": ("metal1", "metal2")}[yard]
    for k in range(y0 * 2, y1 * 2 + 1):
        pyxel.line(*iso.p(x, k / 2), *iso.p(x, k / 2, 10), C[post])
    for z in (4, 9):
        pyxel.line(*iso.p(x, y0, z), *iso.p(x, y1, z), C[rail])


def _yard_edge(iso, yard, x0, y0, x1, rooms, winter):
    """屋外の列の手前と右のはし: 森は低い木、坪庭は竹垣と松、テラスは手すりと植えこみ。部屋のあとに描く。"""
    if x1 <= x0:
        return
    p = iso.p
    if yard == "forest":
        for k in range(3):
            gx = x0 + (x1 - x0) * (0.15 + 0.35 * k)
            if not any(r["x"] <= gx < r["x"] + r["w"] and r["y"] + r["d"] >= GD for r in rooms):
                tree(*p(gx, GD + 0.4), 0.45, winter)
        return
    post, rail = (("hinoki1", "deck1") if yard == "garden" else ("metal1", "metal2"))
    for k in range(x0 * 2, x1 * 2 + 1):  # 手前の柵（細い線だけ。中が見える）
        pyxel.line(*p(k / 2, GD), *p(k / 2, GD, 9), C[post])
    for z in (4, 9):
        pyxel.line(*p(x0, GD, z), *p(x1, GD, z), C[rail])
    for k in range(y0 * 2, GD * 2 + 1):  # 右の柵
        pyxel.line(*p(x1, k / 2), *p(x1, k / 2, 9), C[post])
    for z in (4, 9):
        pyxel.line(*p(x1, y0, z), *p(x1, GD, z), C[rail])
    free = [cx for cx in range(x0, x1) if not any(r["x"] <= cx < r["x"] + r["w"] and r["y"] >= y0 for r in rooms)]
    for cx in free[::3]:  # 空いているところに、松（坪庭）か植えこみ（テラス）
        a = p(cx + 0.5, GD - 0.5)
        if yard == "garden":
            pyxel.rect(a[0] - 1, a[1] - 9, 2, 9, C["cedar0"])
            for dx, dy, r in ((-4, -10, 4), (3, -13, 4), (0, -17, 3)):
                pyxel.elli(a[0] + dx - r, a[1] + dy - 2, r * 2 + 1, 5, C["tree1"])
                pyxel.line(a[0] + dx - r + 1, a[1] + dy - 2, a[0] + dx + r - 1, a[1] + dy - 2, C["tree2"])
        else:
            iso.box(cx + 0.25, GD - 0.75, cx + 0.75, GD - 0.25, 0, 5, C["conc2"], C["conc0"], C["conc1"])
            pyxel.circ(a[0], a[1] - 9, 4, C["plant0"])
            pyxel.circ(a[0] - 1, a[1] - 11, 2, C["plant1"])


def _facade(iso, facade, cy0, cy1, wall_end):
    """入口のある左の壁の外観。"""
    p = iso.p
    if facade == "sento":  # 銭湯: 壁の上に瓦のひさし（破風は看板のあとに描く）
        for z, col in ((WALL_H - 1, "roof1"), (WALL_H - 3, "metal1")):
            pyxel.line(*p(0, 0.2, z), *p(0, wall_end - 0.2, z), C[col])
    elif facade == "glass":  # ガラス張り（入口のほかの壁）
        for y0, y1 in ((0.2, cy0 - 0.2), (cy1 + 0.2, wall_end - 0.2)):
            if y1 - y0 < 0.5:
                continue
            iso.quad(p(0, y0, 4), p(0, y1, 4), p(0, y1, WALL_H - 6), p(0, y0, WALL_H - 6), C["win1"])
            k = y0
            while k <= y1:
                pyxel.line(*p(0, k, 4), *p(0, k, WALL_H - 6), C["metal1"])
                k += 1.0
            pyxel.line(*p(0, y0, 4), *p(0, y1, 4), C["metal1"])
            pyxel.line(*p(0, y0, WALL_H - 6), *p(0, y1, WALL_H - 6), C["metal1"])
    elif facade == "lattice":  # 木の格子
        k = 0.15
        while k < wall_end:
            if not cy0 - 0.1 < k < cy1 + 0.1:
                pyxel.line(*p(0, k, 2), *p(0, k, WALL_H - 3), C["cedar1"])
            k += 0.3
        pyxel.line(*p(0, 0, WALL_H - 4), *p(0, wall_end, WALL_H - 4), C["cedar0"])
    elif facade == "neon":  # ネオン看板（入口の上の壁に光る線）
        for z, col in ((WALL_H - 3, "neon0"), (WALL_H - 6, "neon1")):
            pyxel.line(*p(0, 0.3, z), *p(0, wall_end - 0.3, z), C[col])
        # 看板は壁の向きに合わせて、ななめの枠にする（まっすぐの四角だと、壁から浮いて見える）。字も 1 字ずつ壁にそわせる
        y0, y1, z0, z1 = cy1 + 0.3, cy1 + 2.9, 7, 19
        corners = [p(0, y1, z0), p(0, y0, z0), p(0, y0, z1), p(0, y1, z1)]
        for k in range(4):
            pyxel.line(*corners[k], *corners[(k + 1) % 4], C["neon0"])
        a = p(0, y1 - 0.3, z1 - 3)
        for i, ch in enumerate("SAUNA"):
            pyxel.text(a[0] + i * 4, a[1] - i * 2, ch, C["neon1"])


def _sento_roof(iso, cy0, cy1):
    """銭湯の破風: 入口の上に、壁から張り出した大きな三角の屋根。"""
    p = iso.p
    mid = (cy0 + cy1) / 2
    a, b, top = p(0, cy0 - 0.9, 28), p(0, cy1 + 0.9, 28), p(0, mid, 46)
    dx = -8  # 壁から外へ
    pyxel.tri(a[0] + dx, a[1], b[0] + dx, b[1], top[0] + dx, top[1], C["roof1"])
    pyxel.tri(a[0] + dx + 3, a[1] - 1, b[0] + dx - 3, b[1] - 1, top[0] + dx, top[1] + 5, C["cedar2"])
    for k in (0, 1):
        pyxel.line(a[0] + dx, a[1] + k, top[0] + dx, top[1] + k, C["metal0"])
        pyxel.line(b[0] + dx, b[1] + k, top[0] + dx, top[1] + k, C["metal0"])
    pyxel.circ(top[0] + dx, top[1] + 9, 2, C["gold"])


def _sauna_hat(x, y, col):
    """置いてあるサウナハット（すその真ん中が x, y）。とんがりと、すその影、てっぺんのひも。"""
    pyxel.tri(x - 3, y, x + 3, y, x, y - 6, col)
    pyxel.rect(x - 1, y - 6, 3, 2, col)
    pyxel.line(x - 3, y, x + 3, y, C["felt0"] if col != C["felt0"] else C["deck1"])
    pyxel.pset(x, y - 7, C["text"])


def _decor(iso, d):
    """飾り（1 列）。奥行きの真ん中に置く。"""
    top, bottom = c.ZONES[d["side"]]
    px, py = (d["x"] + 0.5) * c.CELL, (top + bottom) / 2 * c.CELL
    iso.pfloor(px - 4, py - 12, px + 4, py + 12, C["stone1"])
    kind = d["kind"]
    sx, sy = iso.plan(px, py)
    if kind == "plant":
        iso.pbox(px - 3, py - 3, px + 3, py + 3, 0, 6, C["pot"], C["cedar0"], C["deck0"])
        pyxel.circ(sx, sy - 12, 5, C["plant0"])
        pyxel.circ(sx - 3, sy - 15, 3, C["plant1"])
        pyxel.circ(sx + 3, sy - 16, 3, C["plant1"])
    elif kind == "bench":
        iso.pbox(px - 3, py - 10, px + 3, py + 10, 0, 5, C["deck2"], C["deck0"], C["deck1"])
    elif kind == "lantern":  # 石灯籠＋ちょうちん
        iso.pbox(px - 2, py - 2, px + 2, py + 2, 0, 10, C["stone2"], C["stone1"], C["stone0"])
        pyxel.rect(sx - 3, sy - 21, 7, 9, C["red"])
        pyxel.line(sx - 3, sy - 17, sx + 3, sy - 17, C["glow"])
        pyxel.line(sx, sy - 23, sx, sy - 21, C["metal0"])
    elif kind == "jar":
        pyxel.circ(sx, sy - 4, 5, C["stone1"])
        pyxel.circ(sx, sy - 6, 4, C["stone2"])
        pyxel.line(sx - 3, sy - 8, sx + 3, sy - 8, C["water2"])
        pyxel.line(sx + 2, sy - 9, sx + 6, sy - 14, C["cedar1"])  # ひしゃく
    elif kind == "hats":
        # ハットかけ: 浴場に置く。客がお風呂のあいだ、自分のサウナハットをかけておく板。フックが 2 段、あいているフックもある
        iso.pbox(px - 3, py - 9, px - 2, py - 8, 0, 6, C["deck0"], C["deck0"], C["deck0"])     # 脚
        iso.pbox(px - 3, py + 8, px - 2, py + 9, 0, 6, C["deck0"], C["deck0"], C["deck0"])
        iso.pbox(px - 3, py - 9, px - 2, py + 9, 6, 20, C["cedar3"], C["cedar0"], C["cedar2"])  # 板
        hung = {(0, 0): "felt1", (0, 2): "hatred", (1, 0): "staff", (1, 1): "felt1"}           # (段, 何番目): 色
        for row, z in ((0, 19), (1, 10)):
            for k in range(3):
                hx, hy = iso.plan(px - 1.5, py - 6 + k * 6, z)
                pyxel.pset(hx, hy - 6, C["deck0"])                                              # フック
                if (row, k) in hung:
                    _sauna_hat(hx, hy, C[hung[row, k]])
    elif kind == "fan":  # 背の高い扇風機: 台、支柱、ガードの中に羽根
        iso.pbox(px - 3, py - 3, px + 3, py + 3, 0, 2, C["tile2"], C["tile0"], C["tile1"])
        pyxel.rect(sx, sy - 16, 2, 14, C["metal2"])
        pyxel.circ(sx + 1, sy - 21, 7, C["tile3"])
        pyxel.circb(sx + 1, sy - 21, 7, C["metal2"])
        for dx, dy in ((0, -5), (5, 2), (-5, 2)):  # 羽根 3 枚
            pyxel.line(sx + 1, sy - 21, sx + 1 + dx, sy - 21 + dy, C["water2"])
            pyxel.line(sx + 2, sy - 21, sx + 2 + dx, sy - 21 + dy, C["water1"])
        pyxel.rect(sx, sy - 22, 3, 3, C["metal1"])
    elif kind == "scale":  # 昔ながらの体重計: 台と、支柱の上の丸い目盛り
        iso.pbox(px - 4, py - 5, px + 4, py + 5, 0, 3, C["tile3"], C["metal1"], C["metal2"])
        iso.pbox(px - 4, py - 1, px - 2, py + 1, 3, 15, C["metal2"], C["metal1"], C["metal2"])
        gx, gy = iso.plan(px - 3, py, 23)
        pyxel.circ(gx, gy, 5, C["metal1"])
        pyxel.circ(gx, gy, 4, C["text"])
        pyxel.line(gx, gy, gx + 2, gy - 3, C["red"])
        pyxel.pset(gx, gy, C["metal0"])
    elif kind == "milk":  # 牛乳の自販機: 白い箱の正面がガラスで、びんが 2 段にならぶ。上に赤い帯
        iso.pbox(px - 4, py - 8, px + 3, py + 8, 0, 26, C["fridge"], C["tile1"], C["tile2"])
        face = [iso.plan(px + 3, py - 7, 5), iso.plan(px + 3, py + 7, 5), iso.plan(px + 3, py + 7, 20), iso.plan(px + 3, py - 7, 20)]
        iso.quad(*face, C["water3"])
        iso.quad(iso.plan(px + 3, py - 7, 21), iso.plan(px + 3, py + 7, 21), iso.plan(px + 3, py + 7, 25), iso.plan(px + 3, py - 7, 25), C["rred1"])
        for z, caps in ((13, ("red", "noren1", "bottle0")), (6, ("bottle0", "red", "noren1"))):
            a, b = iso.plan(px + 3, py - 7, z - 1), iso.plan(px + 3, py + 7, z - 1)
            pyxel.line(*a, *b, C["tile1"])  # 棚
            for k, cap in enumerate(caps):
                bx, by = iso.plan(px + 3, py - 4.5 + k * 4.5, z)
                pyxel.rect(bx - 1, by - 4, 3, 5, C["text"])
                pyxel.rect(bx - 1, by - 6, 3, 2, C[cap])
    elif kind == "massage":  # マッサージチェア: 黒い大きなイス。背もたれと、ひじかけ、足のせ
        iso.pbox(px - 4, py - 5, px - 1, py + 5, 0, 24, C["carpet1"], C["floor0"], C["floor2"])  # 背もたれ
        iso.pbox(px - 1, py - 5, px + 3, py + 5, 0, 8, C["carpet1"], C["floor0"], C["floor1"])   # 座面
        iso.pbox(px + 3, py - 4, px + 5, py + 4, 0, 5, C["carpet0"], C["floor0"], C["floor1"])   # 足のせ
        iso.pbox(px - 1, py - 7, px + 3, py - 5, 0, 13, C["metal2"], C["metal0"], C["metal1"])   # ひじかけ（奥）
        iso.pbox(px - 1, py + 5, px + 3, py + 7, 0, 13, C["metal2"], C["metal0"], C["metal1"])   # ひじかけ（手前）
        hx, hy = iso.plan(px - 1, py, 21)
        pyxel.rect(hx - 3, hy - 2, 6, 4, C["cloth"])    # まくら
        for z in (10, 14):                              # 背中のもみ玉
            mx, my = iso.plan(px - 1, py, z)
            pyxel.rect(mx - 1, my - 1, 3, 2, C["floor0"])
        cx, cy = iso.plan(px + 2, py + 6, 13)
        pyxel.rect(cx - 1, cy - 2, 2, 2, C["lime"])     # ひじかけのボタン
    elif kind == "vihta":  # ヴィヒタ: 白樺の枝の束を、さおに 3 つ吊るして干している
        for q in (py - 9, py + 9):
            pyxel.line(*iso.plan(px, q, 0), *iso.plan(px, q, 26), C["birch1"])
        pyxel.line(*iso.plan(px, py - 9, 26), *iso.plan(px, py + 9, 26), C["birch0"])
        for k in range(3):
            vx, vy = iso.plan(px, py - 6 + k * 6, 26)
            pyxel.rect(vx, vy, 2, 5, C["cedar1"])                 # たばねた枝（上が柄）
            pyxel.tri(vx - 4, vy + 14, vx + 5, vy + 14, vx, vy + 4, C["plant0"])
            pyxel.tri(vx - 2, vy + 12, vx + 4, vy + 12, vx + 1, vy + 5, C["plant1"])
            pyxel.circ(vx - 2, vy + 15, 2, C["plant0"])           # 葉先のふくらみ
            pyxel.circ(vx + 3, vy + 15, 2, C["plant1"])
            pyxel.line(vx, vy + 5, vx + 1, vy + 5, C["cloth"])    # ひも
    else:  # のぼり
        pyxel.line(sx - 3, sy, sx - 3, sy - 28, C["metal1"])
        pyxel.rect(sx - 2, sy - 27, 5, 18, C["noren1"])
        pyxel.rect(sx, sy - 24, 1, 12, C["text"])  # 白い字の帯


def store_name(game):
    """お店の名前: 自分で入力した名前、なければ店名の部品（前 ＋ 後）。"""
    import text_ja as t
    return game.shop_name or t.NAME_A[game.brand["name_a"]] + t.NAME_B[game.brand["name_b"]]


def _store_sign(iso, game, at, font):
    """入口の上にかかる看板: 店のロゴと店名。"""
    label(_draw_store_sign, at[0], at[1], store_name(game), dict(game.brand), font)


def _draw_store_sign(ax, ay, name, brand, font):
    from view import uikit
    tw = font.text_width(name)
    x, y = ax - tw - 16, ay  # 左の壁から外へ張り出す（奥の壁の札とかさならないように）
    pyxel.rect(x - 2, y - 2, tw + 22, 16, C["line"])
    pyxel.rectb(x - 2, y - 2, tw + 22, 16, C["cedar1"])
    uikit.logo(x, y, 12, brand)
    pyxel.text(x + 15, y + 1, name, C["gold"], font)


def _cut_wall(iso, fac, side, door, cols=None):
    """部屋のふちの低い壁。side: 'front'（y の大きい側）/'back'/'right'/'left'。door は出入口を開けるか。"""
    x0, y0, x1, y1 = room_rect(fac)
    t = 2.5
    cols = cols or (T("cap"), T("wall1"), T("wall0"), T("wall0"))
    if side in ("front", "back"):
        y = y1 if side == "front" else y0 + t
        dx = fac.door_x
        spans = [(x0, dx - 2), (dx + c.SPRITE + 2, x1)] if door else [(x0, x1)]
        for a, b in spans:
            if b - a > 0.5:
                iso.pbox(a, y - t, b, y, 0, CUT_H, *cols)
    else:
        x = x1 if side == "right" else x0 + t
        iso.pbox(x - t, y0, x, y1, 0, CUT_H, *cols)


OPEN_AIR = ("rest", "water", "bath", "open_bath", "soda", "jet", "pier")  # 屋外では壁を立てない（外気浴・川の水風呂・露天）
LOG = (C["cedar4"], C["cedar1"], C["cedar0"], C["cedar0"])      # 屋外の小屋（受付・食堂など）の丸太の壁
CANVAS = (C["cloth"], C["felt1"], C["felt0"], C["felt0"])       # テントの布


def _room(iso, game, room, fac, font):
    x0, y0, x1, y1 = room_rect(room)
    up = fac.side == "up"
    if fac.side == "full":
        return _gate_room(iso, game, fac, x0, y0, x1, y1, font)
    if fac.open and fac.kind in OPEN_AIR:  # 屋外: 壁を立てない
        draw = DRAW_OUTDOOR.get(fac.kind) if fac.outdoor else None  # 森の庭には専用の絵
        (draw or DRAW_ROOM[fac.kind])(iso, game, fac, x0, y0, x1, y1, font)
        _items(iso, game, fac, x0, y0, x1, y1)
        return
    cols = CANVAS if fac.kind == "tent" else (LOG if fac.outdoor else None)
    if fac.kind == "tent":
        _tent_back(iso, x0, y0, x1)
    _cut_wall(iso, fac, "back", not up, cols)  # 下の部屋は廊下側（奥）に出入口
    if room["x"] > 0 or fac.outdoor:
        _cut_wall(iso, fac, "left", False, cols)
    iso.shade_next = True
    DRAW_ROOM[fac.kind](iso, game, fac, x0, y0, x1, y1, font)
    iso.shade_next = False
    _items(iso, game, fac, x0, y0, x1, y1)
    _cut_wall(iso, fac, "front", up, cols)
    _cut_wall(iso, fac, "right", False, cols)


def _gate_room(iso, game, fac, x0, y0, x1, y1, font):
    """更衣室: 奥から手前まで建物を横切る。左右の壁は通路のところだけ開いていて、のれんをくぐって通り抜ける。"""
    t, ya, yb = 2.5, c.CORRIDOR_Y, c.CORRIDOR_Y + c.CORRIDOR_H
    cols = (T("cap"), T("wall1"), T("wall0"), T("wall0"))
    iso.pbox(x0, y0, x1, y0 + t, 0, CUT_H, *cols)
    for a, b in ((y0, ya), (yb, y1)):
        iso.pbox(x0, a, x0 + t, b, 0, CUT_H, *cols)
    _noren(iso, x0 + 1, ya, yb, "noren0", "noren1")
    iso.shade_next = True
    _locker(iso, game, fac, x0, y0, x1, y1, font)
    iso.shade_next = False
    _items(iso, game, fac, x0, y0, x1, y1)
    iso.pbox(x0, y1 - t, x1, y1, 0, CUT_H, *cols)
    for a, b in ((y0, ya), (yb, y1)):
        iso.pbox(x1 - t, a, x1, b, 0, CUT_H, *cols)
    _noren(iso, x1 - 1, ya, yb, "rred0", "rred1")


class _Off:
    """建物の x0 列めを原点にした投影（名物の大きな部屋は、部屋の左奥からのマスで描く）。"""

    def __init__(self, base, x0):
        self.b, self.x0 = base, x0

    def p(self, x, y, z=0):
        return self.b.p(x + self.x0, y, z)

    def floor(self, x0, y0, x1, y1, col, z=0):
        self.b.floor(x0 + self.x0, y0, x1 + self.x0, y1, col, z)

    def box(self, x0, y0, x1, y1, *rest):
        self.b.box(x0 + self.x0, y0, x1 + self.x0, y1, *rest)

    def wall_x(self, x, *rest):
        self.b.wall_x(x + self.x0, *rest)

    def wall_y(self, y, x0, x1, *rest):
        self.b.wall_y(y, x0 + self.x0, x1 + self.x0, *rest)

    quad = staticmethod(Iso.quad)


HALL_H = 50  # 名物の大きな部屋の、奥の壁の高さ（建物の壁より高い）
HALL_DOOR = (c.ZONES["up"][1], c.ZONES["down"][0])  # 入口: 廊下の高さ


def _hall(iso, game, room, fac, font, shadow):
    """建物の右どなりの、名物の大きな部屋（7-187）。土台と床を敷いて、種類ごとの絵を描く。"""
    o, w, d = _Off(iso, room["x"]), room["w"], room["d"]
    p = o.p
    o.quad(*[(x, y + 5) for x, y in (p(0, -0.6), p(w + 0.6, -0.6), p(w + 0.6, d + 0.6), p(0, d + 0.6))], C[shadow])
    o.quad(p(0, d), p(w, d), p(w, d, -6), p(0, d, -6), C["wall0"])  # 土台の断面
    o.quad(p(w, 0), p(w, d), p(w, d, -6), p(w, 0, -6), C["wall1"])
    DRAW_HALL[fac.kind](o, game, fac, w, d, font)


def _hall_pool(o, x0, y0, x1, y1, water, light, rim=("tile3", "tile1", "tile0")):
    o.box(x0, y0, x1, y1, 0, 7, C[rim[0]], C[rim[1]], C[rim[2]], C[rim[2]])
    o.floor(x0 + 0.18, y0 + 0.18, x1 - 0.18, y1 - 0.18, C[water], 6)
    for k in range(int((x1 - x0) * (y1 - y0) * 2.2) + 2):
        q = o.p(x0 + 0.4 + (k * 1.31) % max(0.1, x1 - x0 - 0.9), y0 + 0.4 + (k * 0.73) % max(0.1, y1 - y0 - 0.8), 6)
        pyxel.line(q[0], q[1], q[0] + 4, q[1], C[light])


def _mural(o, w, z0, z1):
    """奥の壁のペンキ絵: 青い空、雪をかぶった富士、手前に湖と松。"""
    p = o.p
    n = int(w * 20)
    peak = w * 0.5
    flat = 27 - 13.5 * 0.28 ** 0.82  # 頂は平ら
    for k in range(n + 1):
        x = w * k / n

        def col(za, zb, name):
            a, b = p(x, 0, za), p(x, 0, zb)
            pyxel.line(a[0], a[1], b[0], b[1], C[name])
        col(z0, z1, "sky1")  # 空
        col(z1 - 9, z1, "sky0")
        dist = abs(x - peak)
        top = z0 + 6 + (max(0.0, 27 - 13.5 * dist ** 0.82) if dist > 0.28 else flat)
        col(z0 + 6, top, "water0")  # 富士
        snowline = z0 + 25 + 2.2 * math.sin(x * 9.0)  # 雪のぎざぎざ
        if top > snowline:
            col(snowline, top, "snow")
        col(z0 + 6, z0 + 9.5 + 2.5 * math.sin(x * 2.3 + 1.0) + 1.2 * math.sin(x * 6.1), "tree1")  # 手前の山なみ
        col(z0, z0 + 6, "water1")  # 湖
    for k in range(14):  # 湖のさざ波
        q = p(0.4 + (k * 0.47) % (w - 0.8), 0, z0 + 1 + (k * 2) % 5)
        pyxel.line(q[0], q[1], q[0] + 3, q[1] + 1, C["water3"])
    for cx, cz, r in ((1.2, z1 - 9, 5), (1.6, z1 - 8, 4), (w - 1.1, z1 - 13, 5), (w - 0.7, z1 - 12, 3)):  # 雲
        q = p(cx, 0, cz)
        pyxel.elli(q[0] - r, q[1] - 2, r * 2 + 1, 5, C["snow"])
    base = p(0.75, 0, z0)  # 松（左の手前）: まがった幹と、3 段の葉
    pyxel.line(base[0], base[1], base[0] + 2, base[1] - 16, C["deck0"])
    pyxel.line(base[0] + 1, base[1], base[0] + 3, base[1] - 16, C["deck0"])
    for dx, dy, r in ((-4, -15, 6), (7, -19, 6), (1, -25, 5)):
        pyxel.elli(base[0] + dx - r, base[1] + dy - 2, r * 2, 6, C["tree0"])
        pyxel.line(base[0] + dx - r + 2, base[1] + dy - 2, base[0] + dx + r - 3, base[1] + dy - 2, C["tree2"])
    for z in (z0, z1):
        pyxel.line(*p(0, 0, z), *p(w, 0, z), C["tile0"])


def _grand_bath(o, game, fac, w, d, font):
    """地方都市の名物: ペンキ絵の大浴場。奥に大きな湯ぶねと電気風呂、手前の左に薬湯、右に洗い場。

    入口がわ（左）は、廊下の高さだけあいた低い壁。銭湯の浴場は、とびらものれんもなく、そのまま入る。
    """
    p = o.p
    o.floor(0, 0, w, d, C["tile2"])  # 水色のタイルの床
    for i in range(1, int(w * 2)):
        pyxel.line(*p(i / 2, 0), *p(i / 2, d), C["tile1"])
    for j in range(1, int(d * 2)):
        pyxel.line(*p(0, j / 2), *p(w, j / 2), C["tile1"])
    for ya, yb in ((0, HALL_DOOR[0]), (HALL_DOOR[1], d)):
        o.box(-0.15, ya, 0, yb, 0, 6, C["cap"], C["wall1"], C["wall0"])
    o.wall_y(0, 0, w, 13, C["tile3"])  # 奥の壁: 下は白いタイル、上はペンキ絵
    for z in (4, 8, 13):
        pyxel.line(*p(0, 0, z), *p(w, 0, z), C["tile1"])
    _mural(o, w, 13, HALL_H)
    (main, _), (denki, _), (herb, _) = fa.GRAND_BATH_TUBS
    _hall_pool(o, *main, "water2", "water3")
    _hall_pool(o, *denki, "water1", "glow")
    q = p((denki[0] + denki[2]) / 2, 0.05, 20)  # 電気風呂の札（いなずま）
    pyxel.rect(q[0] - 7, q[1] - 6, 15, 11, C["gold"])
    pyxel.line(q[0] + 2, q[1] - 5, q[0] - 2, q[1], C["line"])
    pyxel.line(q[0] - 2, q[1], q[0] + 2, q[1], C["line"])
    pyxel.line(q[0] + 2, q[1], q[0] - 2, q[1] + 4, C["line"])
    lion = p(0.35, 1.4, 13)  # 湯口
    pyxel.rect(lion[0] - 2, lion[1] - 3, 6, 5, C["stone1"])
    for k in range(1, 8):
        pyxel.pset(lion[0] + 3 + k // 2, lion[1] + k, C["water3"])
    _hall_pool(o, *herb, "tree2", "meadow1", ("cedar4", "cedar2", "cedar1"))  # 薬湯（緑の湯）と、木の札
    q = p(herb[2] + 0.2, herb[1] + 0.2, 0)
    pyxel.rect(q[0], q[1] - 12, 2, 12, C["deck0"])
    pyxel.rect(q[0] - 3, q[1] - 19, 8, 9, C["cedar3"])
    pyxel.line(q[0] + 1, q[1] - 17, q[0] + 1, q[1] - 12, C["line"])
    ix0, ix1, iy = 3.3, w - 0.5, 5.6  # 洗い場: 真ん中の島（鏡とカラン）、両がわにいすと黄色いおけ
    for x in (3.7, 4.7, 5.7):
        _stool(p(x, iy - 0.55, 0), p(x + 0.45, iy - 0.75, 0))
    o.box(ix0, iy, ix1, iy + 0.3, 0, 12, C["tile3"], C["tile1"], C["tile0"], C["tile0"])
    for x in (3.7, 4.7, 5.7):
        m = p(x, iy + 0.3, 5)
        pyxel.rect(m[0] - 3, m[1] - 5, 6, 6, C["sky2"])
        pyxel.pset(m[0], m[1] + 3, C["metal2"])
        pyxel.pset(m[0] + 1, m[1] + 4, C["metal2"])
    for x in (3.9, 4.9, 5.9):
        _stool(p(x, iy + 1.0, 0), p(x + 0.5, iy + 1.2, 0))
    for dx, dz in ((0, 0), (0.35, 0), (0.7, 0), (0.17, 4), (0.52, 4), (0.35, 8)):  # 入口のわき: 黄色いおけの山
        b = p(0.5 + dx, 2.75, dz)
        pyxel.rect(b[0] - 2, b[1] - 4, 5, 4, C["gold"])
        pyxel.line(b[0] - 2, b[1] - 4, b[0] + 2, b[1] - 4, C["glow"])
    o.box(0, d, w + 0.15, d + 0.15, 0, 6, C["cap"], C["wall1"], C["wall0"])  # 手前と右の低い壁（切り口）
    o.box(w, 0, w + 0.15, d, 0, 6, C["cap"], C["wall1"], C["wall0"])
    at = p(w / 2, 0, HALL_H + 14)
    label(_draw_sign, at[0], at[1], t.FACILITIES[fac.kind][0], font, "gold", "noren0")
    at = p((main[0] + main[2]) / 2, 0, 12)
    label(_draw_sign, at[0], at[1], f"{game.bath_temp}℃", font, "fire1", "line")


THEATER_H = 44      # シアターの壁の高さ
THEATER_DOOR_H = 22  # ガラスのとびらの高さ


def _speaker(s):
    pyxel.rect(s[0] - 3, s[1] - 9, 7, 11, C["metal1"])
    pyxel.circb(s[0], s[1] - 5, 2, C["metal2"])
    pyxel.pset(s[0], s[1], C["metal2"])


def _theater(o, game, fac, w, d, font):
    """都心の名物: サウナシアター。真ん中に石を積んだ塔のストーブ、奥と左の壁ぞいに 3 段のベンチ、足もとに青い明かり。

    天井の円盤から塔へ水が落ちる（オートロウリュ）。左の壁は廊下の突き当たりで、ガラスのとびらがある。
    """
    p, H = o.p, THEATER_H
    cx, cy = fa.THEATER_STOVE
    tiers = fa.theater_tiers(w, d)
    e = tiers[-1][1]  # いちばん下の段の、床がわのふち
    o.floor(0, 0, w, d, C["cedar1"])  # 床: すのこ。真ん中はストーブの明かりであたたかい色
    o.floor(e + 0.4, e + 0.4, w, d, C["cedar3"])
    pyxel.dither(0.5)
    o.floor(cx - 1.5, cy - 1.5, min(w, cx + 1.5), min(d, cy + 1.5), C["cap"])
    pyxel.dither(1.0)
    for i in range(1, int(w * 4)):
        pyxel.line(*p(i / 4, 0), *p(i / 4, d), C["cedar0"])
    o.wall_y(0, 0, w, H, C["log0"])  # 壁: 黒っぽい板張り
    o.wall_x(0, 0, d, H, C["deck0"])
    for k in range(1, 8):
        z = k * H / 8
        pyxel.line(*p(0, 0, z), *p(w, 0, z), C["deck0"])
        pyxel.line(*p(0, 0, z), *p(0, d, z), C["log0"])
    ya, yb = HALL_DOOR  # ガラスのとびら（廊下の突き当たり）
    o.quad(p(0, ya, 0), p(0, yb, 0), p(0, yb, THEATER_DOOR_H), p(0, ya, THEATER_DOOR_H), C["night2"])
    for y in (ya, (ya + yb) / 2, yb):
        pyxel.line(*p(0, y, 0), *p(0, y, THEATER_DOOR_H), C["metal2"])
    pyxel.line(*p(0, ya, THEATER_DOOR_H), *p(0, yb, THEATER_DOOR_H), C["metal2"])
    pyxel.line(*p(0, ya, H), *p(0, d, H), C["cap"])
    pyxel.line(*p(0, 0, H), *p(0, ya, H), C["cap"])
    o.quad(p(1.2, 0, 26), p(3.4, 0, 26), p(3.4, 0, 36), p(1.2, 0, 36), C["night0"])  # 奥の壁: 黒いモニターと 12 分計
    pyxel.line(*p(1.2, 0, 26), *p(3.4, 0, 26), C["metal2"])
    k = p(5.6, 0, 31)
    pyxel.circ(k[0], k[1], 4, C["snow"])
    pyxel.circb(k[0], k[1], 4, C["metal2"])
    pyxel.line(k[0], k[1], k[0], k[1] - 3, C["red"])
    pyxel.line(k[0], k[1], k[0] + 2, k[1] + 1, C["metal0"])
    for x in (2.1, 5.1):
        _speaker(p(x, 0.05, H - 14))
    for x in (0.6, 3.6, 6.5):
        _speaker(p(x, 0.05, H - 2))
    for y in (1.2, 6.6):
        _speaker(p(0.05, y, H - 8))
    o.box(0.0, 0.0, w, 0.3, H + 1, 3, C["metal2"], C["tile1"], C["tile0"], C["metal1"])  # 換気のダクト
    for x in (1.5, 3.5, 5.5):
        v = p(x, 0.3, H + 2)
        pyxel.rect(v[0] - 3, v[1], 6, 2, C["metal0"])
    step = fa.THEATER_TIER_H
    for a0, a1, h, segs in tiers:  # ベンチ: 壁に近いほど高い
        cols = (C["cedar2"], C["cedar0"], C["cedar1"], C["cedar0"])
        o.box(a0, a0, w - 0.3, a1, 0, h, *cols)
        for y0, y1 in segs:
            o.box(a0, y0, a1, y1, 0, h, *cols)
        lights = [(p(a1, a1, h - step + 1), p(w - 0.3, a1, h - step + 1))]
        lights += [(p(a1, y0, h - step + 1), p(a1, y1, h - step + 1)) for y0, y1 in segs]
        for q0, q1 in lights:  # 足もとの青い明かり
            pyxel.line(q0[0], q0[1], q1[0], q1[1], C["water2"])
            pyxel.line(q0[0], q0[1] + 1, q1[0], q1[1] + 1, C["water1"])
    pyxel.dither(0.5)  # 青い明かりが床にこぼれる
    o.floor(e, e, w - 0.3, e + 0.35, C["water1"])
    for y0, y1 in tiers[-1][3]:
        o.floor(e, max(e, y0), e + 0.35, y1, C["water1"])
    pyxel.dither(1.0)
    R = 0.95  # 真ん中: 八角形の木の囲いと、石を積んだ塔のストーブ
    pts = [(cx + R * math.cos(math.pi / 8 + k * math.pi / 4), cy + R * math.sin(math.pi / 8 + k * math.pi / 4))
           for k in range(8)]

    def fence(i):
        (xa, ya_), (xb, yb_) = pts[i], pts[(i + 1) % 8]
        for k in range(7):
            b = p(xa + (xb - xa) * k / 6, ya_ + (yb_ - ya_) * k / 6, 0)
            pyxel.line(b[0], b[1], b[0], b[1] - 11, C["log1"] if k % 2 else C["log0"])
        for z in (11, 12):
            pyxel.line(*p(xa, ya_, z), *p(xb, yb_, z), C["log2"])
    for i in (4, 5, 6, 3):  # 奥がわの柵
        fence(i)
    s = p(cx, cy, 0)  # 塔: 金網の筒に石
    pyxel.rect(s[0] - 6, s[1] - 34, 13, 34, C["stone0"])
    for zz in range(2, 34, 3):
        for dx in (-5, -2, 1, 4):
            pyxel.circ(s[0] + dx + (zz // 3) % 2, s[1] - zz, 1, C["stone2" if (dx + zz) % 2 else "stone1"])
    for zz in range(0, 35, 6):
        pyxel.line(s[0] - 6, s[1] - zz, s[0] + 6, s[1] - zz, C["metal2"])
    pyxel.line(s[0] - 7, s[1] - 34, s[0] - 7, s[1], C["metal2"])
    pyxel.line(s[0] + 7, s[1] - 34, s[0] + 7, s[1], C["metal2"])
    pyxel.elli(s[0] - 7, s[1] - 38, 15, 7, C["stone1"])
    for dx, dy in ((-4, -37), (0, -38), (4, -37), (-2, -35), (3, -35)):
        pyxel.circ(s[0] + dx, s[1] + dy, 1, C["stone2"])
    pyxel.dither(0.5)  # 足もとの火の色
    pyxel.elli(s[0] - 9, s[1] - 3, 19, 8, C["fire1"])
    pyxel.dither(1.0)
    for i in (7, 0, 1, 2):  # 手前がわの柵
        fence(i)
    top = p(cx, cy, H + 34)  # 天井のオートロウリュ: 丸い円盤
    pyxel.line(top[0], top[1] - 10, top[0], top[1], C["metal1"])
    pyxel.elli(top[0] - 12, top[1] - 3, 25, 9, C["metal1"])
    pyxel.elli(top[0] - 12, top[1] - 5, 25, 9, C["metal2"])
    pyxel.rect(top[0] - 1, top[1] + 4, 3, 3, C["metal0"])
    if getattr(game, "staff", {}).get("aufguss"):  # 熱波師（塔のわきでタオルをふる）
        m = p(cx - 1.7, cy + 0.2, 0)
        _master(m[0], m[1], "towel", game.staff["aufguss"].get("nick"))
    o.box(w - 0.9, 2.85, w - 0.2, 3.5, 0, 9, C["metal1"], C["metal0"], C["metal0"], C["metal2"])  # ウーハー
    o.box(0, d, w + 0.15, d + 0.15, 0, 6, C["cap"], C["wall1"], C["wall0"])  # 手前と右の低い壁（切り口）
    o.box(w, 0, w + 0.15, d, 0, 6, C["cap"], C["wall1"], C["wall0"])
    at = p(w / 2, 0, H + 14)
    label(_draw_sign, at[0], at[1], t.FACILITIES[fac.kind][0], font, "glow", "night1")
    at = p(w - 0.8, 0, H - 16)
    label(_draw_sign, at[0], at[1], f"{fac.temp}℃", font, "fire1", "line")


def behind_hall(game, px, py):
    """平面図の点（建物の中）が、右どなりの名物の部屋の高い壁のかげか。シアターの左の壁は高く、ガラスのとびらだけ透ける。"""
    hall = game.hall
    if hall is None or hall["kind"] != "theater":
        return False
    gx, gy = px / c.CELL, py / c.CELL
    gap = hall["x"] - gx  # 壁までの列数
    if gap <= 0 or gap * 2 * TH > THEATER_H:
        return False
    wy = gy + gap  # 画面で同じ横の位置になる、壁の上の行
    if not 0 <= wy <= hall["d"]:
        return False
    return not (HALL_DOOR[0] <= wy <= HALL_DOOR[1] and gap * 2 * TH < THEATER_DOOR_H)


def _stool(seat, pail):
    """洗い場のいすと、黄色いおけ。"""
    pyxel.rect(seat[0] - 2, seat[1] - 3, 5, 3, C["towel0"])
    pyxel.rect(pail[0] - 2, pail[1] - 3, 5, 4, C["gold"])


def _noren(iso, px, py0, py1, col0, col1):
    """通路にかかるのれん（上から下がる 4 枚の布と、さお）。"""
    n = 4
    step = (py1 - py0 - 2) / n
    for k in range(n):
        a, b = py0 + 1 + k * step, py0 + 1 + (k + 1) * step - 0.6
        iso.quad(iso.plan(px, a, 17), iso.plan(px, b, 17), iso.plan(px, b, 28), iso.plan(px, a, 28), C[col1 if k % 2 else col0])
    pyxel.line(*iso.plan(px, py0, 28), *iso.plan(px, py1, 28), C["cedar0"])
    for py in (py0, py1):  # さおを支える柱
        pyxel.line(*iso.plan(px, py, 0), *iso.plan(px, py, 28), C["cedar1"])


def _items(iso, game, fac, x0, y0, x1, y1):
    """買った小物を、部屋の左のすみに小さく置く（色の小箱）。"""
    owned = [k for k in getattr(game, "items", []) if fac.kind in c.ITEMS[k]["rooms"]]
    near = y0 + 3 if fac.side == "up" else y1 - 7  # 出入口から遠い側
    for i, key in enumerate(owned):
        px0 = x0 + 3 + i * 6
        if px0 + 4 > x1 - 2:
            break
        col = C[c.ITEMS[key]["color"]]
        iso.pbox(px0, near, px0 + 4, near + 4, 0, 5, col, C["line"], col, C["line"])


def _tent_back(iso, x0, y0, x1):
    """テントの奥の面（三角）と煙突。"""
    mid = (x0 + x1) / 2
    a, b, top = iso.plan(x0, y0 + 1), iso.plan(x1, y0 + 1), iso.plan(mid, y0 + 1, 34)
    pyxel.tri(*a, *b, *top, C["felt1"])
    for k in range(1, 4):  # 布の縫い目
        pyxel.line(*iso.plan(x0 + (mid - x0) * k / 4, y0 + 1, 34 * k / 4), *iso.plan(x1 - (x1 - mid) * k / 4, y0 + 1, 34 * k / 4), C["cloth"])
    pyxel.line(*a, *top, C["felt0"])
    pyxel.line(*b, *top, C["felt0"])
    cx, cy = iso.plan(x1 - 6, y0 + 4, 26)
    pyxel.rect(cx, cy - 12, 2, 14, C["metal1"])  # 煙突
    pyxel.pset(cx, cy - 15, C["stone2"])
    pyxel.pset(cx + 2, cy - 18, C["stone2"])


def draw_extension(iso, x0, step, text, font):
    """建物の右どなりの、増築できる区画: 点線の枠と札。"""
    col = C["gold"] if (pyxel.frame_count // 20) % 2 else C["cap"]
    corners = [iso.p(x0, 0), iso.p(x0 + step, 0), iso.p(x0 + step, GD), iso.p(x0, GD)]
    for k in range(4):
        (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 4]
        n = max(1, int(math.hypot(bx - ax, by - ay) // 4))
        for i in range(0, n, 2):  # 点線
            pyxel.line(round(ax + (bx - ax) * i / n), round(ay + (by - ay) * i / n),
                       round(ax + (bx - ax) * (i + 1) / n), round(ay + (by - ay) * (i + 1) / n), col)
    sx, sy = iso.p(x0 + step / 2, GD / 2)
    label(_draw_extension_sign, sx, sy, text, font, col)


def _draw_extension_sign(sx, sy, text, font, col):
    tw = font.text_width(text)
    pyxel.rect(sx - tw // 2 - 3, sy - 6, tw + 6, 12, C["line"])
    pyxel.rectb(sx - tw // 2 - 3, sy - 6, tw + 6, 12, col)
    pyxel.text(sx - tw // 2, sy - 5, text, C["gold"], font)


def draw_zone_hint(iso, game, floor, kind, ignore=None):
    """その種類を置けない場所（ロビー / 浴場の屋内 / 屋外のちがい）を暗くする。建てる枠・動かす枠の下に描く。"""
    if fa.zone(kind) == "gate":
        return
    tall = [(sd, x0, x1) for art, sd, x0, x1 in (game.spots() if floor == 0 else ()) if art != "river"]
    pyxel.dither(0.5)
    for side, (top, bottom) in c.ZONES.items():
        x = 0
        while x < game.width:
            # ボイラー室・森は、見れば建てられないとわかる（暗くすると、平たくつぶれて見える）
            if game.zone_ok(kind, floor, x, side, 1, ignore) or any(sd == side and x0 <= x < x1 for sd, x0, x1 in tall):
                x += 1
                continue
            x0 = x
            while x < game.width and not game.zone_ok(kind, floor, x, side, 1, ignore) \
                    and not any(sd == side and a <= x < b for sd, a, b in tall):
                x += 1
            iso.floor(x0, top, x, bottom, C["line"], 1)
    pyxel.dither(1.0)


def draw_ghost(iso, x, y, w, d, ok):
    """建てる前の完成予想の枠。置けるなら緑、置けないなら赤。"""
    col = C["lime"] if ok else C["red"]
    for cy in range(y, y + d):  # 1 マスおきに塗って、下が透けて見えるようにする
        for cx in range(x, x + w):
            if (cx + cy) % 2 == 0:
                iso.floor(cx + 0.15, cy + 0.15, cx + 0.85, cy + 0.85, col, 1)
    corners = [iso.p(x, y, 1), iso.p(x + w, y, 1), iso.p(x + w, y + d, 1), iso.p(x, y + d, 1)]
    blink = (pyxel.frame_count // 10) % 2
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        pyxel.line(*a, *b, C["text"] if blink else col)


def draw_flow_path(iso, from_x, from_side, to_x, to_side, col):
    """動線の道すじ: 部屋の出入口から廊下を通って次の出入口まで、点を並べる。x は出入口の真ん中（平面図の px）。"""
    mid = c.CORRIDOR_Y + c.CORRIDOR_H / 2
    step = c.CELL / 2
    pts = [(from_x + step * k * (1 if to_x >= from_x else -1), mid) for k in range(int(abs(to_x - from_x) / step) + 1)]
    for x, side in ((from_x, from_side), (to_x, to_side)):  # 廊下から出入口まで（更衣室は廊下がそのまま通る）
        if side != "full":
            pts += [(x, mid + (-k if side == "up" else k) * step) for k in (1, 2)]
    for x, y in pts:
        sx, sy = iso.plan(x, y, 1)
        pyxel.rect(sx - 1, sy - 1, 3, 2, C[col])


def _slats(iso, x0, y0, x1, y1, col, step=5):
    for x in range(int(x0) + step, int(x1), step):
        pyxel.line(*iso.plan(x, y0), *iso.plan(x, y1), col)


# 字のある札は、拡大した絵に焼きこむとにじむので、あとから画面に等倍で描く。
# LABELS が list のあいだは、札を描かずに (描く関数, x, y, 引数) をためる（メイン画面が拡大のあとで描く）
LABELS = None


def label(fn, x, y, *args):
    if LABELS is None:
        fn(round(x), round(y), *args)
    else:
        LABELS.append((fn, x, y, args))


def _draw_text(sx, sy, text, col, font):
    if font is None:
        pyxel.text(sx, sy, text, C[col])
    else:
        pyxel.text(sx, sy, text, C[col], font)


def _draw_sign(sx, sy, text, font, fg, bg):
    tw = font.text_width(text)
    pyxel.rect(sx - tw // 2 - 3, sy, tw + 6, 12, C[bg])
    pyxel.text(sx - tw // 2, sy + 1, text, C[fg], font)


def _sign(iso, px, py, z, text, font, fg, bg):
    sx, sy = iso.plan(px, py, z)
    label(_draw_sign, sx, sy, text, font, fg, bg)


def _far_edge(fac, y0, y1):
    """出入口から遠いほうの辺の y（平面図）。"""
    return y0 if fac.side == "up" else y1


WOODS = {  # 木のこだわり: (床, 床の目地, ベンチの上, 左, 右, ふち)
    "sugi": ("cedar1", "cedar0", "cedar4", "cedar2", "cedar1", "cedar0"),
    "hinoki": ("cedar3", "cedar2", "cap", "wall1", "wall0", "cedar2"),
    "kelo": ("stone1", "stone0", "stone2", "stone1", "stone0", "metal1"),
}


def _style(game, fac):
    return game.style(fac.id) if hasattr(game, "style") and fac.kind in c.STYLE_SETS else {}


def _warm(iso, game, fac, x0, y0, x1, y1, font):
    st = _style(game, fac)
    floor, joint, top, left, right, edge = WOODS[st.get("wood", "sugi")]
    if st.get("light") == "dim":  # 暗め: 床もベンチも一段暗く
        floor, top, left = "cedar0", left, right
    iso.pfloor(x0, y0, x1, y1, C[floor])
    _slats(iso, x0, y0, x1, y1, C[joint])
    bench_x1 = x1 - fa.STOVE_W
    rows = sorted({(sy, h) for (_, sy), h in zip(fac.spots, fac.heights)})
    for sy, h in rows:  # 段ごとのベンチ（奥から順に描く）
        feet_y = sy + c.SPRITE - 1
        iso.pbox(x0 + 1, feet_y - 7, bench_x1, feet_y + 2, 0, h, C[top], C[left], C[right], C[edge])
    _stove(iso, fac.stove, x1 - fa.STOVE_W + 1, (y0 + y1) / 2 - 5)  # 右のはし、真ん中
    _warm_extras(iso, st, fac, x0, y0, x1, y1)
    if fac.kind == "loyly" and getattr(game, "staff", {}).get("aufguss"):  # 熱波師（ストーブの前でタオルをかかげる）
        _master(*iso.plan(x1 - fa.STOVE_W - 2, (y0 + y1) / 2 + 3), _style(game, fac).get("move", "towel"),
                game.staff["aufguss"].get("nick"))
    if fac.side == "up":  # 奥の壁に温度の札（ストーブの上。左の入口の看板とかさならないように）。手前の部屋は手前の低い壁に
        _sign(iso, max((x0 + x1) / 2, x1 - fa.STOVE_W), y0, 22 + 5 * fac.d, f"{fac.temp}℃", font, "fire1", "line")
    else:
        _sign(iso, (x0 + x1) / 2, y1, 16, f"{fac.temp}℃", font, "fire1", "line")


def _mild(iso, game, fac, x0, y0, x1, y1, font):
    """スチームサウナ・塩サウナ: 壁ぞいにコの字のベンチ（1 段）。まん中に蒸気の吹き出し口（スチーム）か、塩の山（塩）。"""
    salt = fac.kind == "salt"  # 塩サウナは生成りの石、スチームは水色のタイル
    floor, joint, top, left, right = (("hinoki0", "hinoki1", "cap", "wall1", "wall0") if salt
                                      else ("tile2", "tile1", "tile3", "tile1", "tile0"))
    iso.pfloor(x0, y0, x1, y1, C[floor])
    _slats(iso, x0, y0, x1, y1, C[joint])
    ys = sorted({sy for _, sy in fac.spots})  # コの字のベンチ: 奥（出入口から遠い壁）と、左右の壁ぞい
    back = ys[0] if fac.side == "up" else ys[-1]
    sides = [y for y in ys if y != back]
    h = fac.heights[0]

    def bench(bx0, by0, bx1, by1):
        iso.pbox(bx0, by0, bx1, by1, 0, h, C[top], C[left], C[right], C[right])

    def back_bench():
        bench(x0 + 1, back + c.SPRITE - 8, x1 - 1, back + c.SPRITE + 1)

    def middle():  # まん中の床に、蒸気の吹き出し口（スチーム）か、塩の山（塩）
        sx0 = (x0 + x1) / 2 - 4.5
        sy0 = (sides[0] + sides[-1]) / 2 + c.SPRITE / 2 - 4.5 if sides else (y0 + y1) / 2 - 4.5
        if salt:  # 石の台に、白い塩の山
            iso.pbox(sx0, sy0, sx0 + 9, sy0 + 9, 0, 6, C["stone2"], C["stone1"], C["stone0"], C["stone0"])
            mx, my = iso.plan(sx0 + 4.5, sy0 + 4.5, 6)
            pyxel.tri(mx - 6, my + 1, mx + 6, my + 1, mx, my - 7, C["snow"])
            pyxel.line(mx, my - 7, mx + 5, my, C["tile1"])
            pyxel.elli(mx - 6, my - 1, 13, 5, C["snow"])
        else:  # 蒸気の吹き出し口（銀色の箱）
            iso.pbox(sx0, sy0 + 1, sx0 + 8, sy0 + 8, 0, 7, C["metal2"], C["metal1"], C["metal2"], C["metal0"])
            pyxel.rect(*iso.plan(sx0 + 8, sy0 + 3, 5), 3, 2, C["water3"])

    if fac.side == "up":  # 奥から手前へ、順に描く
        back_bench()
    if sides:
        sy0, sy1 = sides[0] + c.SPRITE - 8, sides[-1] + c.SPRITE + 1
        bench(x0 + 1, sy0, x0 + 11, sy1)
        middle()
        bench(x1 - 11, sy0, x1 - 1, sy1)
    else:
        middle()
    if fac.side != "up":
        back_bench()
    if fac.side == "up":
        _sign(iso, max((x0 + x1) / 2, x1 - fa.STOVE_W), y0, 22 + 5 * fac.d, f"{fac.temp}℃", font, "water3", "noren0")
    else:
        _sign(iso, (x0 + x1) / 2, y1, 16, f"{fac.temp}℃", font, "water3", "noren0")


def _wall_spot(fac, x0, y0, x1, y1, high=26):
    """壁かけの小物を置く (y, 高さ)。奥の部屋は奥の壁、手前の部屋は手前の低い壁の上。"""
    return (y0 + 1, high) if fac.side == "up" else (y1 - 1, CUT_H + 9)


def _warm_extras(iso, st, fac, x0, y0, x1, y1):
    """サウナ室のこだわりの小物: テレビ・スピーカー・窓・香りのびん。"""
    fy, z = _wall_spot(fac, x0, y0, x1, y1)
    tx = x0 + 4  # テレビ・スピーカーは左（右は温度の札）
    if st.get("sound") == "tv":  # 壁かけのテレビ
        ax, ay = iso.plan(tx, fy, z)
        pyxel.rect(ax, ay - 8, 14, 9, C["metal0"])
        pyxel.rect(ax + 1, ay - 7, 12, 7, C["water2"] if (pyxel.frame_count // 30) % 2 else C["water1"])
    elif st.get("sound") == "bgm":  # スピーカー
        ax, ay = iso.plan(tx, fy, z - 2)
        pyxel.rect(ax, ay - 7, 6, 8, C["metal0"])
        pyxel.circ(ax + 3, ay - 2, 1, C["metal2"])
    if st.get("light") == "window":  # 窓（外が見える）
        ax, ay = iso.plan(x0 + 6, fy, z + (9 if fac.side == "up" else 2))  # テレビの上
        pyxel.rect(ax - 6, ay - 9, 13, 9, C["sky2"])
        pyxel.line(ax, ay - 9, ax, ay - 1, C["cedar0"])
    if st.get("aroma") in ("birch", "mint"):  # 香りのびん（ストーブのそば）
        bx, by = iso.plan(x1 - fa.STOVE_W - 3, (y0 + y1) / 2, 0)
        pyxel.rect(bx - 1, by - 6, 3, 6, C["plant1" if st["aroma"] == "birch" else "soda1"])


def _stones(iso, sx0, sy0, z, n=6):
    for k in range(n):
        a = iso.plan(sx0 + 2 + (k % 3) * 3, sy0 + 2 + (k // 3) * 4, z + k % 2)
        pyxel.circ(*a, 2, C["stone1" if k % 2 else "stone2"])


def _stove(iso, kind, sx0, sy0):
    """ストーブの絵（種類ごと）。まわりの床と壁に、火のあかりがにじむ。"""
    gx, gy = iso.plan(sx0 + 4, sy0 + 4, 4)
    radius = 10
    pyxel.dither(0.5)
    pyxel.elli(gx - radius, gy - radius // 2 - 2, radius * 2, radius + 4, C["fire1" if kind != "gas" else "water2"])
    pyxel.dither(1.0)
    if kind == "gas":  # 黒い箱に青い炎の窓
        iso.pbox(sx0, sy0, sx0 + 9, sy0 + 9, 0, 13, C["metal0"], C["metal0"], C["metal1"], C["line"])
        pyxel.rect(*iso.plan(sx0 + 9, sy0 + 3, 7), 3, 3, C["water2"])
    elif kind == "wood":  # 鉄のストーブ、オレンジの火の窓、横に薪
        iso.pbox(sx0, sy0, sx0 + 9, sy0 + 9, 0, 10, C["metal1"], C["metal0"], C["metal0"], C["line"])
        _stones(iso, sx0, sy0, 11, 3)
        fx, fy = iso.plan(sx0 + 9, sy0 + 3, 5)
        pyxel.rect(fx, fy - 1, 4, 3, C["fire0"])
        pyxel.pset(fx + 1, fy, C["fire1"])
        pyxel.rect(*iso.plan(sx0 + 1, sy0 + 12, 2), 6, 2, C["cedar0"])  # 薪
    elif kind == "stone":  # 石を高く積んだ塔
        iso.pbox(sx0, sy0, sx0 + 10, sy0 + 10, 0, 8, C["metal1"], C["metal0"], C["metal1"], C["metal0"])
        for layer in range(3):
            _stones(iso, sx0, sy0, 9 + layer * 4)
    else:  # 電気: 銀色の箱に赤いランプ、上に石
        iso.pbox(sx0, sy0, sx0 + 9, sy0 + 9, 0, 12, C["metal2"], C["metal1"], C["metal2"], C["metal0"])
        _stones(iso, sx0, sy0, 13)
        pyxel.rect(*iso.plan(sx0 + 9, sy0 + 4, 6), 2, 2, C["red"])


def _pool(iso, x0, y0, x1, y1, edge, water, light):
    iso.pbox(x0, y0, x1, y1, 0, 7, C[edge[0]], C[edge[1]], C[edge[2]], C[edge[2]])
    iso.pfloor(x0 + 2, y0 + 2, x1 - 2, y1 - 2, C[water], 6)
    for k in range(int((x1 - x0) * (y1 - y0) / 300) + 2):
        a = iso.plan(x0 + 6 + (k * 13) % max(1, int(x1 - x0 - 12)), y0 + 5 + (k * 7) % max(1, int(y1 - y0 - 10)), 6)
        pyxel.line(*a, a[0] + 5, a[1], C[light])


WATER_DEPTH = {"normal": "water1", "deep": "water0", "shallow": "water2"}


def _water(iso, game, fac, x0, y0, x1, y1, font):
    st = _style(game, fac)
    iso.pfloor(x0, y0, x1, y1, C["tile1"])
    _slats(iso, x0, y0, x1, y1, C["tile0"], 6)
    rim = ("rock1", "rock0", "rock0") if st.get("source") == "well" else ("tile3", "tile1", "tile0")
    _pool(iso, x0 + 3, y0 + 3, x1 - 3, y1 - 3, rim, WATER_DEPTH[st.get("depth", "normal")], "water3")
    if st.get("flow") == "kakenagashi":  # かけ流し: 湯口から水がざあざあ落ちる
        ax, ay = iso.plan(x0 + 4, y0 + 4, 14)
        pyxel.rect(ax - 1, ay - 2, 6, 3, C["metal1"])  # 湯口
        step = (pyxel.frame_count // 3) % 3
        for k in range(1, 11):
            pyxel.line(ax + 1, ay + k, ax + 2, ay + k, C["water3" if (k + step) % 3 else "water2"])
        pyxel.circb(ax + 2, ay + 12, 2 + step % 2, C["water3"])  # しぶき
    if fac.side == "up":
        _sign(iso, (x0 + x1) / 2, y0, 22, f"{game.water_temp_of(fac.id)}℃", font, "water3", "noren0")


def _bath(iso, game, fac, x0, y0, x1, y1, font):
    kind = fac.kind
    if kind == "open_bath":
        iso.pfloor(x0, y0, x1, y1, C["rock0"])
        for k in range(int((x1 - x0) * (y1 - y0) / 120)):
            pyxel.circ(*iso.plan(x0 + 3 + (k * 13) % int(x1 - x0 - 4), y0 + 3 + (k * 7) % int(y1 - y0 - 4)), 2,
                       C["rock1"])
        _pool(iso, x0 + 3, y0 + 3, x1 - 3, y1 - 3, ("rock1", "rock0", "rock0"), "water1", "water3")
        iso.pbox(x1 - 8, y0 + 1, x1 - 2, y0 + 7, 0, 18, C["plant1"], C["plant0"], C["plant0"])
        return
    iso.pfloor(x0, y0, x1, y1, C["tile1"])
    if kind == "soda":
        _pool(iso, x0 + 3, y0 + 3, x1 - 3, y1 - 3, ("tile3", "tile1", "tile0"), "soda0", "soda1")
        for k in range(int((x1 - x0) * (y1 - y0) / 60)):
            pyxel.pset(*iso.plan(x0 + 6 + (k * 11) % int(x1 - x0 - 12), y0 + 6 + (k * 5) % int(y1 - y0 - 12), 6),
                       C["soda1"])
    elif kind == "jet":
        _pool(iso, x0 + 3, y0 + 3, x1 - 3, y1 - 3, ("tile3", "tile1", "tile0"), "water1", "towel0")
        for sx, sy in fac.spots:
            pyxel.circ(*iso.plan(sx + 4, sy + 6, 6), 3, C["water3"])
    else:  # 内湯: 木のふち
        _pool(iso, x0 + 3, y0 + 3, x1 - 3, y1 - 3, ("cedar4", "cedar2", "cedar1"), "water2", "water3")


CHAIRS = {"totonoi": ("towel0", "metal2", "metal1"), "infinity": ("metal1", "metal0", "metal0"),
          "lounger": ("towel3", "deck0", "deck0")}


def rest_chair(iso, sx, sy, style, cols=None):
    """ととのいイス 1 脚（sx, sy は席の位置）。寝る客は頭を奥（y の小さいほう）に向けるので、イスも奥へ長い。

    totonoi: 白いリクライニングチェア（4 本脚、座面と、奥で起き上がる背もたれ。すじが入る）
    infinity: 金属の枠に布を張ったゼログラビティチェア（頭と足が上がり、腰が沈む。枠は A の字の脚）
    lounger: 低い木の寝台にタオル（頭の側に、まくら）
    """
    top, left, right = (C[k] for k in (cols or CHAIRS[style]))
    x0, x1 = sx - 2, sx + 4                  # 幅（寝た体の下）
    yb, ys, yf = sy - 1, sy + 3, sy + 8      # 頭の端・背もたれの折れ目・足の端
    P = iso.plan
    Q = iso.quad
    if style == "infinity":
        hip, zh, zb, zf = sy + 4, 3, 9, 6    # 腰が沈み、頭と足が上がる
        frame = C["metal2"]
        for x in (x0, x1):                   # A の字の脚（奥の枠から先に）
            pyxel.line(*P(x, yb + 2, 0), *P(x, hip, zh), right)
            pyxel.line(*P(x, yf, 0), *P(x, hip, zh), right)
        Q(P(x0, yb, zb), P(x1, yb, zb), P(x1, hip, zh), P(x0, hip, zh), left)   # 布: 背中
        Q(P(x0, hip, zh), P(x1, hip, zh), P(x1, yf, zf), P(x0, yf, zf), top)    # 布: 足
        for x in (x0, x1):                   # 枠（布のふち）
            pyxel.line(*P(x, yb, zb), *P(x, hip, zh), frame)
            pyxel.line(*P(x, hip, zh), *P(x, yf, zf), frame)
        pyxel.line(*P(x0, yb, zb), *P(x1, yb, zb), frame)      # 頭の上の横棒
        return
    if style == "lounger":
        iso.pbox(x0, yb, x1, yf, 0, 2, left, left, right)       # 低い木の台
        for y in range(yb + 2, yf, 2):                          # 側面の板目
            pyxel.pset(*P(x1, y, 1), left)
        iso.pbox(x0 + 0.5, yb + 2, x1 - 0.5, yf - 0.5, 2, 1, top, top, top)   # タオル
        iso.pbox(x0 + 0.5, yb, x1 - 0.5, yb + 2, 2, 2, C["towel0"], C["towel1"], C["towel1"])  # まくら
        return
    zs, zb = 3, 8                            # 座面の高さ・背もたれの上の高さ
    for x, y in ((x0, yb + 1), (x1, yb + 1), (x0, yf), (x1, yf)):   # 4 本の脚（奥から）
        pyxel.line(*P(x, y, 0), *P(x, y, zs), right)
    Q(P(x1, ys, zs - 1), P(x1, ys, zs), P(x1, yb, zb), P(x1, yb, zb - 1), right)   # 背もたれの厚み
    Q(P(x0, yb, zb), P(x1, yb, zb), P(x1, ys, zs), P(x0, ys, zs), top)              # 背もたれ
    iso.pbox(x0, ys, x1, yf, zs - 1, 1, top, left, right)                         # 座面
    for y in (yb + 1.5, ys - 1.2, ys + 1.5, ys + 3.5):                           # すじ（すのこ状の座面）
        z = zs if y >= ys else zs + (zb - zs) * (ys - y) / (ys - yb)
        pyxel.line(*P(x0 + 1, y, z), *P(x1 - 1, y, z), left)


def _rest(iso, game, fac, x0, y0, x1, y1, font):
    st = _style(game, fac)
    iso.pfloor(x0, y0, x1, y1, C["deck1"])
    _slats(iso, x0, y0, x1, y1, C["deck0"], 4)
    view = st.get("view")
    fy = y0 + 1 if fac.side == "up" else y1 - 1
    if view == "night":  # 夜景の見える大きなガラス窓（床から立つ）
        wy = y0 + 0.5 if fac.side == "up" else y1 - 2.5
        iso.pbox(x0 + 6, wy, x0 + 26, wy + 2, 0, 20, C["metal1"], C["night1"], C["night0"])
        for k in range(16):  # 遠くのビルの灯り（ガラスの面の上に散らす）
            px, py = iso.plan(x0 + 7 + (k * 7) % 18, wy + 2, 3 + (k * 5) % 14)
            pyxel.pset(px, py, C["win0" if k % 3 else "win1"])
    for sx, sy in fac.spots:  # ととのいイス
        rest_chair(iso, sx, sy, st.get("chair", "totonoi"))
    if view in ("garden", "forest"):  # 坪庭（石と植木）/ 森（木）
        gx, gy = x0 + 3, (fy + 3 if fac.side == "up" else fy - 9)
        pyxel.circ(*iso.plan(gx + 2, gy + 3, 1), 2, C["stone1"])
        tree(*iso.plan(gx + 6, gy + 4), 0.35 if view == "forest" else 0.25)
    fy = _far_edge(fac, y0, y1)
    py = fy + 1 if fac.side == "up" else fy - 6
    iso.pbox(x1 - 6, py, x1 - 1, py + 5, 0, 6, C["pot"], C["cedar0"], C["pot"])
    a = iso.plan(x1 - 3, py + 2, 6)
    pyxel.circ(a[0], a[1] - 5, 5, C["plant0"])
    pyxel.circ(a[0] - 2, a[1] - 8, 3, C["plant1"])


def _lounge(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["carpet1"])
    iso.pfloor(x0 + 3, y0 + 3, x1 - 3, y1 - 3, C["carpet0"])
    for sx, sy in fac.spots:
        iso.pbox(sx - 1, sy + 3, sx + 9, sy + 9, 0, 4, C["sofa1"], C["sofa0"], C["sofa1"], C["line"])


def _restaurant(iso, game, fac, x0, y0, x1, y1, font):
    iso.pfloor(x0, y0, x1, y1, C["floor2"])
    _slats(iso, x0, y0, x1, y1, C["floor1"], 6)
    for sx, sy in fac.spots:  # 1 人に 1 つの小さなテーブル
        iso.pbox(sx + 7, sy + 2, sx + 12, sy + 8, 0, 6, C["cedar3"], C["cedar1"], C["cedar2"], C["cedar0"])
        a = iso.plan(sx + 9, sy + 5, 6)
        pyxel.pset(*a, C["fire1"])
    if fac.side == "up":
        _sign(iso, (x0 + x1) / 2, y0, 22, "サ飯", font, "text", "noren0")


def _shop(iso, game, fac, x0, y0, x1, y1, font):
    """売店: 棚にならぶ品は、在庫のあるグッズだけ（店の色）。多いほどたくさん並び、何もなければ空の棚。"""
    iso.pfloor(x0, y0, x1, y1, C["floor2"])
    fy = _far_edge(fac, y0, y1)
    sy0 = fy + 1 if fac.side == "up" else fy - 6
    iso.pbox(x0 + 2, sy0, x1 - 10, sy0 + 5, 0, 16, C["cedar2"], C["cedar1"], C["cedar2"], C["cedar0"])
    bg, fg = brand_colors(game)
    slots = int((x1 - x0 - 12) / 4)
    items = game.in_stock()
    for k in range(slots):
        if not items:
            break
        item = items[k % len(items)]
        rows = 1 + (game.stock[item] >= c.GOODS[item]["lot"] // 2) + (game.stock[item] >= c.GOODS[item]["lot"] * 2)
        for row in range(rows):  # 在庫が多いほど、上の段まで並ぶ
            a = iso.plan(x0 + 4 + k * 4, sy0 + 5, 4 + row * 5)
            if item == "hat":
                pyxel.rect(a[0] - 1, a[1] - 3, 3, 2, fg)
                pyxel.line(a[0] - 2, a[1] - 1, a[0] + 2, a[1] - 1, fg)
            elif item == "tshirt":
                pyxel.rect(a[0] - 1, a[1] - 3, 3, 3, bg)
                pyxel.pset(a[0], a[1] - 2, fg)
            elif item == "towel":
                pyxel.rect(a[0] - 1, a[1] - 3, 3, 3, C["towel0"])
                pyxel.line(a[0] - 1, a[1] - 2, a[0] + 1, a[1] - 2, fg)
            else:
                pyxel.rect(a[0], a[1] - 4, 2, 4, C["bottle0"])
    iso.pbox(x1 - 9, sy0, x1 - 2, sy0 + 6, 0, 20, C["fridge"], C["tile1"], C["fridge"], C["tile0"])
    if not items:  # 棚に何も置いていない: からっぽの札
        a = iso.plan((x0 + x1) / 2 - 4, sy0 + 5, 12)
        pyxel.rect(a[0] - 7, a[1] - 4, 15, 7, C["towel0"])
        pyxel.rectb(a[0] - 7, a[1] - 4, 15, 7, C["hatred"])
        pyxel.line(a[0] - 4, a[1] - 1, a[0] + 4, a[1] - 1, C["hatred"])


def _reception(iso, game, fac, x0, y0, x1, y1, font):
    """受付（ロビー）: 石の床、白いカウンター、券売機、靴箱。サウナの木と見分けがつくように。"""
    iso.pfloor(x0, y0, x1, y1, C["stone1"])
    for k in range(int(x0) + 10, int(x1), 10):  # 床の目地
        pyxel.line(*iso.plan(k, y0), *iso.plan(k, y1), C["stone0"])
    fy = _far_edge(fac, y0, y1)
    cy0 = fy + 3 if fac.side == "up" else fy - 9
    iso.pbox(x0 + 8, cy0, x1 - 8, cy0 + 5, 0, 9, C["tile3"], C["tile1"], C["tile2"], C["tile0"])  # カウンター
    if game.staff["front"]:
        staff(*iso.plan((x0 + x1) / 2, cy0 + (-1 if fac.side == "up" else 7)), band=False)
    for k in range(fac.level):  # 券売機（グレードで台数がふえる）
        mx = x1 - 6 - k * 7
        iso.pbox(mx, cy0 - 1, mx + 5, cy0 + 4, 0, 15, C["red"], C["tile1"], C["tile2"], C["tile0"])
        pyxel.pset(*iso.plan(mx + 5, cy0 + 2, 10), C["win0"])
    iso.pbox(x0 + 1, y0 + 2, x0 + 4, y1 - 2, 0, 16, C["metal2"], C["metal1"], C["metal2"], C["metal0"])  # 靴箱
    for z in (4, 8, 12):
        pyxel.line(*iso.plan(x0 + 4, y0 + 2, z), *iso.plan(x0 + 4, y1 - 2, z), C["metal0"])
    _shikishi(iso, getattr(game, "shikishi", ()), x0, x1, cy0, fac.side, y0)


SHIKISHI_INK = {"influencer": "pink", "tv": "water1", "hot": "fire0", "totonoi": "plant0", "yu": "water0",
                "meshi": "bottle0", "mono": "sofa0"}


def _shikishi(iso, keys, x0, x1, cy0, side="up", y0=0):
    """もらったサイン色紙。受付の奥の壁に、2 段でならべて貼る（奥に壁のない向きでは、カウンターの横の板に）。"""
    if not keys:
        return
    if side == "up":
        spots = [iso.plan(x1 - 4 - (k % 4) * 5, y0 + 0.3, 27 - (k // 4) * 7) for k in range(len(keys))]
    else:
        n = min(len(keys), int((x1 - x0 - 22) // 5))
        left, y = x0 + 9, cy0 - 2
        iso.pbox(left, y, left + n * 5 + 1, y + 1, 9, 9, C["deck2"], C["deck1"], C["deck0"])
        spots = [iso.plan(left + 3 + k * 5, y + 1.2, 16) for k in range(n)]
    for (sx, sy), key in zip(spots, keys):
        pyxel.rect(sx - 2, sy, 5, 5, C["cloth"])                           # 色紙
        pyxel.rectb(sx - 2, sy, 5, 5, C["gold"])                           # 金のふち
        pyxel.line(sx - 1, sy + 3, sx + 1, sy + 1, C[SHIKISHI_INK.get(key, "line")])  # サイン


def _wash(iso, game, fac, x0, y0, x1, y1, font):
    """洗い場: タイルの床、奥の壁ぞいに鏡とカラン、手前に小さなイス。"""
    iso.pfloor(x0, y0, x1, y1, C["tile2"])
    _slats(iso, x0, y0, x1, y1, C["tile1"], 4)
    fy = _far_edge(fac, y0, y1)
    ky = fy + 1 if fac.side == "up" else fy - 4
    iso.pbox(x0 + 2, ky, x1 - 2, ky + 3, 0, 6, C["tile3"], C["tile1"], C["tile2"], C["tile0"])  # 台
    for k in range(int(x0) + 4, int(x1) - 3, 6):
        mx, my = iso.plan(k + 2, ky + (0 if fac.side == "up" else 3), 14)
        pyxel.rect(mx - 2, my - 4, 5, 5, C["water3"])  # 鏡
        pyxel.pset(*iso.plan(k + 2, ky + 2, 7), C["metal1"])  # カラン
        sx, sy = iso.plan(k + 2, ky + (6 if fac.side == "up" else -3), 0)
        pyxel.rect(sx - 1, sy - 3, 3, 3, C["towel1"])  # イス


def _locker(iso, game, fac, x0, y0, x1, y1, font):
    """更衣室: ロッカーの列と、まん中にベンチ。"""
    ya, yb = c.CORRIDOR_Y, c.CORRIDOR_Y + c.CORRIDOR_H
    iso.pfloor(x0, y0, x1, y1, C["tile1"])
    _slats(iso, x0, y0, x1, y1, C["tile0"], 5)
    iso.pfloor(x0 + 3, ya + 2, x1 - 3, yb - 2, C["cedar3"])  # 通路のすのこ
    _slats(iso, x0 + 3, ya + 2, x1 - 3, yb - 2, C["cedar2"], 3)
    ly = y0 + 3
    iso.pbox(x0 + 4, ly, x1 - 3, ly + 5, 0, 20, C["tile2"], C["tile0"], C["tile1"], C["metal0"])  # 奥の壁ぞいにロッカー
    for k in range(int(x0) + 8, int(x1) - 3, 5):
        pyxel.line(*iso.plan(k, ly + 5, 1), *iso.plan(k, ly + 5, 19), C["metal1"])
    pyxel.line(*iso.plan(x0 + 4, ly + 5, 10), *iso.plan(x1 - 3, ly + 5, 10), C["metal1"])
    iso.pbox(x0 + 5, ya - 9, x1 - 5, ya - 6, 0, 4, C["cedar3"], C["cedar1"], C["cedar2"], C["cedar0"])  # ベンチ
    iso.pbox(x0 + 5, yb + 7, x1 - 5, yb + 10, 0, 4, C["cedar3"], C["cedar1"], C["cedar2"], C["cedar0"])
    sy = y1 - 9  # 手前は低い棚（脱衣かご）。中が隠れないように
    iso.pbox(x0 + 4, sy, x1 - 3, sy + 5, 0, 8, C["cedar4"], C["cedar1"], C["cedar2"], C["cedar0"])
    for k in range(int(x0) + 6, int(x1) - 5, 5):
        a = iso.plan(k, sy + 2, 8)
        pyxel.rect(a[0] - 1, a[1] - 2, 4, 2, C[("towel0", "towel1", "towel2")[k % 3]])


def _indoor_rest(iso, game, fac, x0, y0, x1, y1, font):
    """内気浴: 屋内の板の間にイスをならべ、すみで扇風機が回る。"""
    st = _style(game, fac)
    iso.pfloor(x0, y0, x1, y1, C["hinoki1"])
    _slats(iso, x0, y0, x1, y1, C["hinoki0"], 4)
    for sx, sy in fac.spots:
        rest_chair(iso, sx, sy, st.get("chair", "totonoi"))
    fx, fy = iso.plan(x1 - 5, y0 + 6)
    pyxel.line(fx, fy, fx, fy - 12, C["metal1"])  # 扇風機
    pyxel.circ(fx, fy - 14, 4, C["tile3"])
    pyxel.circb(fx, fy - 14, 4, C["metal2"])
    a = (pyxel.frame_count // 3) % 2
    pyxel.line(fx - 3 * a, fy - 14 - 3 * (1 - a), fx + 3 * a, fy - 14 + 3 * (1 - a), C["metal2"])


def _ground_warm(iso, game, fac, x0, y0, x1, y1, font):
    """テントサウナ: 土の上にすのこ、ベンチ、薪ストーブ。"""
    iso.pfloor(x0, y0, x1, y1, C["deck0"])
    _slats(iso, x0 + 2, y0 + 2, x1 - 2, y1 - 2, C["deck1"], 4)
    bench_x1 = x1 - fa.STOVE_W
    for sy, h in sorted({(sy, h) for (_, sy), h in zip(fac.spots, fac.heights)}):
        feet_y = sy + c.SPRITE - 1
        iso.pbox(x0 + 2, feet_y - 6, bench_x1, feet_y + 2, 0, h, C["deck2"], C["deck0"], C["deck1"], C["line"])
    _stove(iso, "wood", x1 - fa.STOVE_W + 1, (y0 + y1) / 2 - 5)


def _forest_rest(iso, game, fac, x0, y0, x1, y1, font):
    """森の外気浴: 草地にウッドデッキとチェア、まわりに木。"""
    iso.pfloor(x0 + 2, y0 + 2, x1 - 2, y1 - 2, C["deck1"])
    _slats(iso, x0 + 2, y0 + 2, x1 - 2, y1 - 2, C["deck0"], 4)
    for sx, sy in fac.spots:  # インフィニティチェア
        rest_chair(iso, sx, sy, "infinity", ("towel3", "deck0", "deck0"))
    winter = game.season == 3
    for tx in (x0 + 1, x1 - 2):  # 奥のすみに木
        tree(*iso.plan(tx, y1 - 1), 0.5, winter)


def _river_water(iso, game, fac, x0, y0, x1, y1, font):
    """川の水の水風呂: 岩で囲んだ澄んだ水。"""
    iso.pfloor(x0, y0, x1, y1, C["rock0"])
    _pool(iso, x0 + 3, y0 + 3, x1 - 3, y1 - 3, ("rock1", "rock0", "rock0"), "water0", "water2")
    for k in range(4):
        pyxel.circ(*iso.plan(x0 + 4 + k * (x1 - x0 - 8) / 3, y1 - 2, 5), 2, C["stone1"])
    _sign(iso, (x0 + x1) / 2, y1, 16, f"{game.water_temp_of(fac.id)}℃", font, "water3", "noren0")


def _pier(iso, game, fac, x0, y0, x1, y1, font):
    """山あいの名物: 湖の桟橋。ここは庭のデッキ（チェアと札）。桟橋そのものは、庭の木のあとに _pier_out が描く。"""
    iso.pfloor(x0, y0, x1, y1, C["deck2"])
    _slats(iso, x0, y0, x1, y1, C["deck1"], 3)
    for px in (x0 + 5, x1 - 5):
        rest_chair(iso, px - c.SPRITE / 2, y0 + 5, "infinity", ("towel3", "deck0", "deck0"))


def _pier_out(iso, x, font):
    """湖の桟橋: 庭の手前のふちから湖へ。くい、板の目、四すみのランタン、ロープの手すり、先のはしご。"""
    p = iso.p
    px0, px1, py1 = x + fa.PIER[0], x + fa.PIER[1], GD + fa.PIER[2]
    for y in (GD + 0.9, GD + 2.4, GD + 3.9):  # くい
        for qx in (px0 + 0.1, px1 - 0.1):
            a = p(qx, y, 0)
            pyxel.rect(a[0] - 1, a[1] - 5, 3, 9, C["deck0"])
    iso.box(px0, GD - 0.2, px1, py1, 4, 3, C["deck2"], C["deck1"], C["deck0"], C["deck0"])
    k = GD
    while k < py1:  # 板の目
        pyxel.line(*p(px0, k, 7), *p(px1, k, 7), C["deck1"])
        k += 0.35
    for qx in (px0 + 0.05, px1 - 0.05):  # はしの柱とランタン
        for y in (GD + 0.1, py1 - 0.1):
            a = p(qx, y, 7)
            pyxel.line(a[0], a[1], a[0], a[1] - 12, C["deck0"])
            pyxel.rect(a[0] - 1, a[1] - 15, 3, 4, C["glow"])
            pyxel.pset(a[0], a[1] - 16, C["deck0"])
    for z in (11, 15):  # ロープの手すり（右がわだけ）
        pyxel.line(*p(px1 - 0.05, GD + 0.1, z), *p(px1 - 0.05, py1 - 0.1, z - 1), C["rock1"])
    a = p(px0 + 0.3, py1, 7)  # はしご
    for dx in (0, 5):
        pyxel.line(a[0] + dx, a[1] - 2, a[0] + dx, a[1] + 9, C["metal1"])
    for dz in (1, 4, 7):
        pyxel.line(a[0], a[1] + dz, a[0] + 5, a[1] + dz, C["metal1"])
    for sx, sy in fa.PIER_SWIM:  # 泳ぐところの波紋
        w = p(x + sx, GD + sy, 0)
        pyxel.ellib(w[0] - 7, w[1] - 2, 15, 6, C["water3"])
    at = p(x + 1.5, GD, 30)
    label(_draw_sign, at[0], at[1], f"{t.FACILITIES['pier'][0]} {c.PIER_TEMP}℃", font, "water3", "noren0")


def _single(iso, game, fac, x0, y0, x1, y1, font):
    """シングル水風呂: 深い青の小さな水槽と、9℃ の札。"""
    iso.pfloor(x0, y0, x1, y1, C["tile0"])
    _pool(iso, x0 + 3, y0 + 3, x1 - 3, y1 - 3, ("tile3", "tile1", "tile0"), "water0", "water2")
    if fac.side == "up":
        _sign(iso, (x0 + x1) / 2, y0, 22, f"{c.SINGLE_TEMP}℃", font, "water3", "noren0")
    else:
        _sign(iso, (x0 + x1) / 2, y1, 14, f"{c.SINGLE_TEMP}℃", font, "water3", "noren0")


DRAW_OUTDOOR = {"rest": _forest_rest, "water": _river_water}

DRAW_ROOM = {"pier": _pier, "wash": _wash, "single": _single, "locker": _locker, "sauna": _warm, "loyly": _warm, "tent": _ground_warm, "steam": _mild, "salt": _mild, "water": _water, "bath": _bath, "open_bath": _bath,
             "soda": _bath, "jet": _bath, "rest": _rest, "indoor_rest": _indoor_rest, "lounge": _lounge, "restaurant": _restaurant,
             "shop": _shop, "reception": _reception}


DRAW_HALL = {"grand_bath": _grand_bath, "theater": _theater}

# =========================================================================
# 動くもの（毎フレーム）
# =========================================================================
_POSES = {"wash": "sit", "warm": "sit", "water": "bath", "bath": "bath", "rest": "lie", "lounge": "sit",
          "restaurant": "sit"}


def brand_colors(game):
    """店の色: (地の色, マークの色)。グッズ（ハット・T シャツ・タオル・袋）の色になる。"""
    fg, bg = c.LOGO_COLORS[game.brand["color"]]
    return C[bg], C[fg]


def customer_goods(game, cu):
    """そのお客さんが身につけている店のグッズ（person の own）。売れた数が多いほど、身につけて来る人がふえる。"""
    bg, fg = brand_colors(game)
    own = {}
    for k, (item, value) in enumerate((("hat", fg), ("tshirt", (bg, fg)), ("towel", fg))):
        if ((cu.look >> (2 + 3 * k)) * 37 + k * 11) % 100 < game.goods_owners(item) * 100:
            own[item] = value
    bought = getattr(cu, "bought", None)  # いま買った人は、帰りにそれを身につける
    if bought in ("hat", "tshirt", "towel"):
        own[bought] = {"hat": fg, "tshirt": (bg, fg), "towel": fg}[bought]
    return own


def shopping_bag(sx, sy, game, item):
    """買ったグッズの袋を手に。"""
    bg, fg = brand_colors(game)
    pyxel.rect(sx + 6, sy - 9, 5, 5, bg)
    pyxel.rectb(sx + 6, sy - 9, 5, 5, C["line"])
    pyxel.pset(sx + 8, sy - 7, fg)
    pyxel.line(sx + 7, sy - 10, sx + 9, sy - 10, C["line"])


def customer_pose(cu):
    """(姿勢, 高さ z, ハットをかぶるか)。"""
    fac = cu.facility
    if cu.state == "use" and fac is not None and not cu.path:
        pose = _POSES.get(fac.group, "stand")
        if fac.group == "warm" and cu.spot is not None and cu.spot < len(fac.heights):
            z = fac.heights[cu.spot]
        else:
            z = 4 if pose in ("bath", "lie", "sit") else 0
        return pose, z, fac.group == "warm" and cu.skill == 2
    return ("walk" if cu.path else "stand"), 0, getattr(cu, "bought", None) == "hat"  # 買ったハットは、かぶって帰る


def customer_mood(cu):
    """お客さんの表情（person の mood）。使っている部屋と、不満のたまり具合から。"""
    fac = cu.facility
    if cu.state == "use" and fac is not None and not cu.path:
        return {"warm": "sweat", "water": "cold", "bath": "relax", "rest": "totonou"}.get(fac.group)
    if getattr(cu, "unhappy", 0) >= c.UNHAPPY_LIMIT * 0.5:
        return "sad"
    return None


def feet(cu):
    """客の足もと（平面図）。客の座標は 8×8 の絵の左上。"""
    return cu.x + c.SPRITE / 2, cu.y + c.SPRITE - 1


def steam(iso, game, floor):
    f = pyxel.frame_count
    for fac in game.world.facilities:
        if fac.kind == "tent" and fac.floor == floor:  # 煙突のけむり
            x0, y0, x1, y1 = room_rect(fac)
            cx, cy = iso.plan(x1 - 6, y0 + 4, 26)
            for i in range(5):
                h = (i * 6 + f // 3) % 24
                pyxel.pset(cx + int(2 * math.sin(i + f / 11)) + h // 6, cy - 14 - h, C["stone2" if i % 2 else "cloth"])
            continue
        if fac.kind == "steam" and fac.floor == floor:  # 部屋じゅうに、白い湯気がゆっくり立つ
            x0, y0, x1, y1 = room_rect(fac)
            for i in range(4 + 2 * fac.w):
                px = x0 + 4 + (i * 37 + fac.id * 11) % max(1, x1 - x0 - 8)
                py = y0 + 4 + (i * 53) % max(1, y1 - y0 - 8)
                h = (i * 9 + f // 4) % 22
                sx, sy = iso.plan(px, py, 4 + h)
                pyxel.pset(sx + int(2 * math.sin(i + f / 13)), sy, C["towel0" if i % 3 else "tile3"])
            continue
        if fac.kind == "theater" and fac.floor == floor:  # オートロウリュ: 天井の円盤から塔へ水が落ちて、蒸気が立つ
            cx, cy = fa.THEATER_STOVE
            top = iso.p(fac.x + cx, cy, THEATER_H + 26)
            for i in range(11):
                h = (i * 4 + f) % 44
                pyxel.pset(top[0] - 2 + (i * 3) % 5, top[1] + h, C["water3" if i % 2 else "water2"])
            sx, sy = iso.p(fac.x + cx, cy, 38)
            for i in range(10):
                h = (i * 7 + f // 2) % 30
                pyxel.pset(sx + int(5 * math.sin(i + f / 9)), sy - h, C["towel0" if i % 3 else "stone2"])
            continue
        if fac.kind != "loyly" or fac.floor != floor:
            continue
        x0, y0, x1, y1 = room_rect(fac)
        sx, sy = iso.plan(x1 - fa.STOVE_W + 5, (y0 + y1) / 2, 16)
        for i in range(8):
            h = (i * 7 + f // 2) % 26
            pyxel.pset(sx + int(3 * math.sin(i + f / 9)), sy - h, C["towel0" if i % 3 else "stone2"])
        _loyly_burst(iso, game, fac, sx, sy, f)


LOYLY_CYCLE, LOYLY_BURST = 360, 110  # ロウリュの見せ場: 12 秒ごとに、4 秒ほど蒸気が部屋に広がる（絵だけ）


def _loyly_burst(iso, game, fac, sx, sy, f):
    """ジュワッと蒸気が立って、部屋じゅうに広がる。熱波師がいれば、熱波の風の線も。"""
    if not game.loyly or c.STOVE[fac.stove]["loyly"] <= 0:
        return
    k = (f + fac.id * 97) % LOYLY_CYCLE
    if k >= LOYLY_BURST:
        return
    grow = k / LOYLY_BURST                       # 0 → 1
    x0, y0, x1, y1 = room_rect(fac)
    cx, cy = iso.plan((x0 + x1) / 2, (y0 + y1) / 2, 14)
    for i in range(9):                            # 小さなもくもくが、ふくらんでから細って、部屋の奥へ流れる
        t0 = max(0.0, grow - i * 0.05)
        if t0 <= 0:
            continue
        px = sx + (cx - sx) * t0 * (0.5 + 0.12 * i) + 4 * math.sin(i * 2.1 + f / 14)
        py = sy - 4 - 20 * t0 + 3 * math.sin(i + f / 10) + (cy - sy) * t0 * 0.4 - (i % 3) * 3
        r = max(1, int(5 * math.sin(math.pi * min(1.0, t0 * 1.1))))   # べた塗りで、大きさで消えていく
        pyxel.circ(px, py, r, C["stone2"])
        pyxel.circ(px - 1, py - 1, max(1, r - 1), C["towel0"])
    if getattr(game, "staff", {}).get("aufguss") and 0.25 < grow < 0.9:   # 熱波の風（熱波師のいる側から客席へ）
        for i in range(4):
            wx = sx - 8 - ((f * 3 + i * 9) % 30)
            wy = sy + 2 + i * 4 - 8
            pyxel.line(wx, wy, wx - 6, wy + 2, C["towel0"])


SEASON_FALL = {0: ("petal", "petal", 0.35), 2: ("leaf0", "leaf1", 0.45), 3: ("snow", "sky3", 0.5)}  # 春 / 秋 / 冬


def chimneys(iso, game, floor):
    """銭湯の煙突と煙。客のあと（scenery）と、建てる・動かすときの暗がりのあとに描く: 廊下の客も暗がりも、煙突のうしろ。"""
    f = pyxel.frame_count
    for spot in (game.spots() if floor == 0 else ()):  # 銭湯の煙突と煙（客のあとに描く: 廊下の客は煙突のうしろ）
        if spot[0] != "boiler" or spot[3] <= spot[2]:
            continue
        cx, cy = chimney_at(spot)
        r, top = 0.3, CHIMNEY_H  # 細く、低く（屋根から 26）
        iso.box(cx - r, cy - r, cx + r, cy + r, 10, top - 10, C["stone2"], C["stone1"], C["stone0"])
        for z in (top - 8, top - 4):
            pyxel.line(*iso.p(cx - r, cy + r, z), *iso.p(cx + r, cy + r, z), C["rred0"])
            pyxel.line(*iso.p(cx + r, cy - r, z), *iso.p(cx + r, cy + r, z), C["rred0"])
        for k in range(4):
            sx, sy = iso.p(cx, cy, top + 4 + k * 7 + (f // 6) % 7)
            pyxel.circ(sx + k * 2 + int(2 * math.sin(k + f / 17)), sy, 2 + k, C["sky3" if k < 3 else "day2"])


def scenery(iso, game, floor):
    """季節と時間で動く景色: 春は花びら、秋は落ち葉、冬は雪。お風呂の湯気、ちょうちんの灯り。"""
    f = pyxel.frame_count
    chimneys(iso, game, floor)
    for fac in game.world.facilities:  # お風呂の湯気（冬は多め）
        if fac.floor != floor or fac.kind not in fa.BATH_KINDS:
            continue
        x0, y0, x1, y1 = room_rect(fac)
        if fac.kind == "grand_bath":  # 大浴場: 奥の大きな湯ぶねから
            tx0, ty0, tx1, ty1 = fa.GRAND_BATH_TUBS[0][0]
            x0, y0, x1, y1 = x0 + tx0 * c.CELL, y0 + ty0 * c.CELL, x0 + tx1 * c.CELL, y0 + ty1 * c.CELL
        n = 6 if game.season == 3 else 3
        for i in range(n):
            px = x0 + 6 + (i * 13) % max(1, (x1 - x0 - 12))
            sx, sy = iso.plan(px, (y0 + y1) / 2, 4)
            h = (i * 9 + f // 3) % 20
            pyxel.pset(sx + int(2 * math.sin(i * 2 + f / 13)), sy - h, C["towel0" if h < 12 else "stone2"])
    for d in getattr(game, "decor", ()):  # ちょうちんの灯りがゆらぐ
        if d["kind"] != "lantern" or d["floor"] != floor:
            continue
        top, bottom = c.ZONES[d["side"]]
        sx, sy = iso.plan((d["x"] + 0.5) * c.CELL, (top + bottom) / 2 * c.CELL)
        if (f // 8 + d["x"]) % 5:
            pyxel.circb(sx, sy - 17, 6, C["glow"])
        pyxel.line(sx - 3, sy - 17, sx + 3, sy - 17, C["glow" if (f // 4) % 3 else "fire1"])
    fall = SEASON_FALL.get(game.season)
    if fall is None:
        return
    a, b, speed = fall
    left, right = iso.p(0, GD)[0] - 20, iso.p(game.full_width, 0)[0] + 20
    top, bottom = iso.p(0, 0, WALL_H)[1] - 30, iso.p(game.full_width, GD)[1] + 10
    w, h = max(1, right - left), max(1, bottom - top)
    for i in range(36):
        x = left + (i * 97 + f * speed * 0.6) % w + 3 * math.sin(f / 17 + i)
        y = top + (i * 61 + f * speed) % h
        col = C[a if i % 2 else b]
        if game.season == 0 or game.season == 2:  # 花びら・葉は 2 つの点
            pyxel.pset(x, y, col)
            pyxel.pset(x + 1, y + (i % 2), col)
        else:
            pyxel.pset(x, y, col)
