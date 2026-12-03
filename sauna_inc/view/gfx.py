"""部品の画面（256×144 の座標で書いた HUD・経営メニュー・パネルなど）を、実際の画面（2 倍）に描く窓口。

部品のモジュールは `from view import gfx as pyxel` として使う。座標と大きさを UI_SCALE 倍して
本物の pyxel に渡す。そのとき次のように「新しい見た目」に合わせる。
- 色: 旧い 16 色の名前（黒・紺・青…）を、新しい画面の落ち着いた色に読みかえる（THEME）
- わく線: 2 倍の太さにせず 1px の細い線にする。大きな四角は角を 1px 落として丸める
- 文字: 12px のフォントでくっきり描く（引きのばさない）
ここにない名前（frame_count など）は本物の pyxel のものをそのまま返す。
"""

import pyxel as _px

import const as c
from view.palette import C

S = c.UI_SCALE

# 旧い色 → 新しい色（部品の画面だけ。店の絵には使わない）
THEME = {
    c.BLACK: C["ui0"], c.NAVY: C["ui1"], c.PURPLE: C["accent0"], c.DBLUE: C["ui2"], c.LBLUE: C["ui3"],
    c.WHITE: C["text"], c.RED: C["red"], c.YELLOW: C["gold"], c.LIME: C["lime"], c.GRAY: C["muted"],
    c.PINK: C["pink"],
}


def col(k):
    return THEME.get(k, k)


class UIFont:
    """部品の画面に渡すフォント。幅は部品の座標の単位で返す。"""

    def __init__(self, font):
        self.font = font  # 本物（12px）

    def text_width(self, s):
        return (self.font.text_width(s) + S - 1) // S


def rect(x, y, w, h, k):
    X, Y, W, H = x * S, y * S, w * S, h * S
    if W >= 16 and H >= 12:  # 角を 1px 落とす
        _px.rect(X + 1, Y, W - 2, H, col(k))
        _px.rect(X, Y + 1, W, H - 2, col(k))
    else:
        _px.rect(X, Y, W, H, col(k))


def rectb(x, y, w, h, k):
    X, Y, W, H, k = x * S, y * S, w * S, h * S, col(k)
    _px.line(X + 1, Y, X + W - 2, Y, k)
    _px.line(X + 1, Y + H - 1, X + W - 2, Y + H - 1, k)
    _px.line(X, Y + 1, X, Y + H - 2, k)
    _px.line(X + W - 1, Y + 1, X + W - 1, Y + H - 2, k)


def line(x1, y1, x2, y2, k):
    _px.line(x1 * S, y1 * S, x2 * S, y2 * S, col(k))


def pset(x, y, k):
    _px.rect(x * S, y * S, S, S, col(k))


def tri(x1, y1, x2, y2, x3, y3, k):
    _px.tri(x1 * S, y1 * S, x2 * S, y2 * S, x3 * S, y3 * S, col(k))


def circ(x, y, r, k):
    _px.circ(x * S + S // 2, y * S + S // 2, r * S, col(k))


def circb(x, y, r, k):
    _px.circb(x * S + S // 2, y * S + S // 2, r * S, col(k))


def cls(k):
    _px.cls(col(k))


def text(x, y, s, k, font):
    real = font.font if isinstance(font, UIFont) else font
    _px.text(x * S, y * S + 4, s, col(k), real)  # 10px の行に 12px の字を上下中央で置く


def clip(x=None, y=None, w=None, h=None):
    """描く範囲をしぼる（部品の座標）。引数なしで元にもどす。"""
    if x is None:
        _px.clip()
    else:
        _px.clip(x * S, y * S, w * S, h * S)


def __getattr__(name):
    return getattr(_px, name)
