"""旧い画面（256×144 の座標で書いた経営メニュー・パネル・タイトルなど）を 2 倍の画面に描くための窓口。

旧い画面のモジュールは `from view import gfx as pyxel` として使う。座標と大きさを UI_SCALE 倍して
本物の pyxel に渡す。文字は 12px のフォントでくっきり描く（2 倍に引きのばさない）。
ここにない名前（frame_count など）は本物の pyxel のものをそのまま返す。
"""

import pyxel as _px

import const as c

S = c.UI_SCALE


class UIFont:
    """旧い画面に渡すフォント。幅は旧い座標の単位で返す。"""

    def __init__(self, font):
        self.font = font  # 本物（12px）

    def text_width(self, s):
        return (self.font.text_width(s) + S - 1) // S


def rect(x, y, w, h, col):
    _px.rect(x * S, y * S, w * S, h * S, col)


def rectb(x, y, w, h, col):
    _px.rect(x * S, y * S, w * S, S, col)
    _px.rect(x * S, (y + h) * S - S, w * S, S, col)
    _px.rect(x * S, y * S, S, h * S, col)
    _px.rect((x + w) * S - S, y * S, S, h * S, col)


def line(x1, y1, x2, y2, col):
    if x1 == x2 or y1 == y2:  # 縦横の線は太さ S の帯にする
        x0, y0 = min(x1, x2), min(y1, y2)
        _px.rect(x0 * S, y0 * S, (abs(x2 - x1) + 1) * S, (abs(y2 - y1) + 1) * S, col)
    else:
        for dx in range(S):
            _px.line(x1 * S + dx, y1 * S, x2 * S + dx, y2 * S, col)


def pset(x, y, col):
    _px.rect(x * S, y * S, S, S, col)


def tri(x1, y1, x2, y2, x3, y3, col):
    _px.tri(x1 * S, y1 * S, x2 * S, y2 * S, x3 * S, y3 * S, col)


def circ(x, y, r, col):
    _px.circ(x * S + S // 2, y * S + S // 2, r * S, col)


def circb(x, y, r, col):
    _px.circb(x * S + S // 2, y * S + S // 2, r * S, col)


def cls(col):
    _px.cls(col)


def text(x, y, s, col, font):
    real = font.font if isinstance(font, UIFont) else font
    _px.text(x * S, y * S + 4, s, col, real)  # 10px の行に 12px の字を上下中央で置く


def __getattr__(name):
    return getattr(_px, name)
