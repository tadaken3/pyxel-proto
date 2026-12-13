"""グッズの大きな見本（ドット絵）: 自分の店の色とロゴで作ったサウナハット・T シャツ・タオル・ステッカー。

64×64 の絵を pyxel.Image に描いて取っておき、画面には拡大して出す（view/manage のグッズの見本）。
品は地の色、ロゴは枠ごと入る。影と光は網かけで足す（どの色の品でも同じ描き方で立体に見える）。
"""

import math

import pyxel

import const as c
from view import uikit
from view.palette import C

SIZE = 64   # 絵の一辺（px）
KEY = 0     # すきまの色（blt の透明色）
_CACHE = {}


def image(item, brand):
    """その品の絵（pyxel.Image）。ロゴが変わったら描き直す。"""
    key = (item, brand["mark"], brand["color"], brand["frame"])
    if key not in _CACHE:
        if len(_CACHE) > 64:
            _CACHE.clear()
        im = pyxel.Image(SIZE, SIZE)
        im.cls(KEY)
        DRAW[item](im, brand)
        _CACHE[key] = im
    return _CACHE[key]


def draw(item, brand, X, Y, zoom=2):
    """画面の (X, Y) を左上にして、zoom 倍で出す。"""
    off = SIZE * (zoom - 1) / 2  # blt の拡大は絵のまん中が基準
    pyxel.blt(X + off, Y + off, image(item, brand), 0, 0, SIZE, SIZE, KEY, scale=zoom)


# --- 描く部品: 形は「行ごとの (y, 左, 右)」で持つ ------------------------------
def _fill(im, rows, col, dx=0, dy=0):
    for y, x0, x1 in rows:
        im.rect(x0 + dx, y + dy, x1 - x0 + 1, 1, col)


def _solid(im, rows, col, edge):
    """ふち（edge）つきで塗る。"""
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        _fill(im, rows, edge, dx, dy)
    _fill(im, rows, col)


def _shade(im, rows, part, col, alpha):
    """行ごとに、左右のどこか（part: 0〜1 の (から, まで)）へ網かけ。"""
    im.dither(alpha)
    for y, x0, x1 in rows:
        w = x1 - x0 + 1
        a, b = x0 + round(w * part[0]), x0 + round(w * part[1]) - 1
        if b >= a:
            im.rect(a, y, b - a + 1, 1, col)
    im.dither(1.0)


def _colors(brand):
    fg, bg = (C[n] for n in c.LOGO_COLORS[brand["color"]])
    return fg, bg, C["line"], C["cap"]


# --- サウナハット ------------------------------------------------------------
def _hat(im, brand):
    fg, bg, dark, light = _colors(brand)
    rows = []
    for y in range(9, 55):
        if y < 25:    # 丸い山
            hw = max(3, round(15 * math.sqrt(max(0.0, 1 - ((24 - y) / 15.5) ** 2))))
        elif y < 44:  # 胴: 下へ少し広がる
            hw = 15 + (y - 24) // 7
        elif y < 53:  # つば: 外へ開く
            hw = 18 + round((y - 44) * 1.2)
        else:         # つばの厚み
            hw = 28
        rows.append((y, 32 - hw, 31 + hw))
    _solid(im, rows, bg, dark)
    _shade(im, rows, (0.68, 1.0), dark, 0.45)       # 右の影
    _shade(im, rows[-2:], (0.0, 1.0), dark, 0.35)    # つばのふちの厚み
    for x in range(15, 50, 2):                       # つばの付け根のぬい目
        im.pset(x, 44, fg)
    for y in range(11, 43, 2):                       # てっぺんから下りるぬい目（フェルトのはぎ合わせ）
        im.pset(32 + round(15.5 * math.sin((y - 9) / 40 * 1.2)) - 1, y, dark)
    im.rect(30, 3, 5, 6, dark)                       # 吊るすひも
    im.rect(31, 4, 3, 4, KEY)
    im.rect(31, 8, 3, 2, bg)
    uikit.logo(23, 25, 17, brand, im)


# --- T シャツ ----------------------------------------------------------------
def _tshirt(im, brand):
    fg, bg, dark, light = _colors(brand)
    body = [(y, 20, 43) for y in range(11, 58)]
    left, right = [], []
    for y in range(11, 30):  # そで: 肩から外へ下がり、そで口で切れる
        out = 20 - (y - 11) if y <= 23 else 8 + round((y - 23) * 0.5)    # 外の線（そで口はななめ）
        inner = 19 if y <= 21 else 19 - round((y - 21) * 1.0)            # わきへ上がる下の線
        if inner >= out:
            left.append((y, out, inner))
            right.append((y, 63 - inner, 63 - out))
    for rows in (left, right, body):
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            _fill(im, rows, dark, dx, dy)
    for rows in (left, right, body):
        _fill(im, rows, bg)
    _shade(im, body, (0.78, 1.0), dark, 0.4)         # 右わきの影
    _shade(im, right, (0.0, 1.0), dark, 0.3)         # 右のそでは影の側
    for k in range(7):                               # すそのしわ
        im.pset(25 + k, 52 - k // 2, dark)
        im.pset(36 + k, 49 + k // 2, dark)
    for x in range(21, 43, 2):                       # すそのぬい目
        im.pset(x, 55, fg)
    im.elli(25, 7, 14, 9, dark)                      # えり: うしろ側が見える
    im.elli(26, 8, 12, 7, bg)
    im.elli(27, 8, 10, 6, dark)
    im.rect(26, 7, 12, 3, KEY)                       # えりの上は切り取る
    im.line(26, 10, 37, 10, dark)
    im.line(27, 9, 36, 9, bg)                        # うしろえりのリブ
    uikit.logo(23, 21, 17, brand, im)


# --- タオル ------------------------------------------------------------------
def _towel(im, brand):
    fg, bg, dark, light = _colors(brand)
    im.rect(8, 5, 48, 3, C["cedar1"])                # タオルかけの棒
    im.rect(8, 5, 48, 1, C["cedar3"])
    im.rect(8, 8, 48, 1, dark)
    im.rect(6, 4, 3, 5, C["metal2"])
    im.rect(55, 4, 3, 5, C["metal2"])
    back = [(y, 21, 46) for y in range(7, 38)]       # うしろへ垂れた側（少し右にずれて見える）
    _solid(im, back, bg, dark)
    _shade(im, back, (0.0, 1.0), dark, 0.5)
    front = [(y, 17, 42) for y in range(4, 58)]      # 手前に垂れた側
    _solid(im, front, bg, dark)
    _shade(im, front, (0.8, 1.0), dark, 0.4)
    _shade(im, front[:3], (0.0, 1.0), light, 0.35)   # 棒にかかった折り目
    im.rect(17, 51, 26, 1, fg)                       # すその細い線（柄はこれと、小さなロゴだけ）
    for x in range(17, 43, 2):                       # すそのふさ
        im.rect(x, 58, 1, 3, bg)
        im.pset(x, 61, dark)
    uikit.logo(24, 34, 12, brand, im)


# --- ステッカー --------------------------------------------------------------
def _sticker(im, brand):
    """丸いステッカー: 白いふちの中に店の色、まん中にロゴ。右下がめくれて、台紙の影が落ちる。"""
    fg, bg, dark, light = _colors(brand)
    cx, cy, r = 31, 31, 24
    rows = []
    for y in range(cy - r, cy + r + 1):
        hw = round(math.sqrt(r * r - (y - cy) ** 2))
        rows.append((y, cx - hw, cx + hw))
    im.dither(0.5)
    _fill(im, rows, dark, 3, 3)                       # 台紙に落ちる影
    im.dither(1.0)
    _solid(im, rows, C["text"], dark)                 # 白いふち（カットライン）
    inner = [(y, x0 + 4, x1 - 4) for y, x0, x1 in rows[4:-4] if x1 - x0 > 8]
    _fill(im, inner, bg)
    if c.LOGO_FRAMES[brand["frame"]] != "circle":     # 内側の細い輪（丸い枠のロゴは、枠がその役をする）
        im.circb(cx, cy, r - 6, fg)
    _shade(im, inner, (0.82, 1.0), dark, 0.3)
    uikit.logo(cx - 12, cy - 12, 25, brand, im)
    for k in range(13):                               # 右下のめくれ: 裏の白が三角に見える
        im.rect(cx + 6 + k, cy + 20 - k, 13 - k, 1, KEY)
    im.tri(cx + 6, cy + 20, cx + 18, cy + 8, cx + 8, cy + 10, light)
    im.trib(cx + 6, cy + 20, cx + 18, cy + 8, cx + 8, cy + 10, dark)
    im.dither(0.4)
    im.tri(cx + 8, cy + 18, cx + 16, cy + 10, cx + 10, cy + 12, C["stone2"])
    im.dither(1.0)


DRAW = {"hat": _hat, "tshirt": _tshirt, "towel": _towel, "sticker": _sticker}
