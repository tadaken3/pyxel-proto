"""新しい見た目の部品: パネル・ボタン・アイコン・タブ。

位置と大きさは部品の座標（256×144）で受け取り、実際の画面（2 倍）にくっきり描く。
"""

import pyxel

import const as c
from view.palette import C

S = c.UI_SCALE


def _hd(rect):
    x, y, w, h = rect
    return x * S, y * S, w * S, h * S


def _round_rect(X, Y, W, H, col, r=2):
    pyxel.rect(X + r, Y, W - 2 * r, H, col)
    pyxel.rect(X, Y + r, W, H - 2 * r, col)
    if r > 1:
        pyxel.rect(X + 1, Y + 1, W - 2, H - 2, col)


def _round_border(X, Y, W, H, col, r=2):
    pyxel.line(X + r, Y, X + W - 1 - r, Y, col)
    pyxel.line(X + r, Y + H - 1, X + W - 1 - r, Y + H - 1, col)
    pyxel.line(X, Y + r, X, Y + H - 1 - r, col)
    pyxel.line(X + W - 1, Y + r, X + W - 1, Y + H - 1 - r, col)
    if r > 1:
        for px, py in ((X + 1, Y + 1), (X + W - 2, Y + 1), (X + 1, Y + H - 2), (X + W - 2, Y + H - 2)):
            pyxel.pset(px, py, col)


def panel(rect, border="ui2", bg="ui0", shadow=True):
    """角の丸いパネル。うしろに 2px の影。"""
    X, Y, W, H = _hd(rect)
    if shadow:
        _round_rect(X + 2, Y + 3, W, H, C["dark0"], 3)
    _round_rect(X, Y, W, H, C[bg], 3)
    _round_border(X, Y, W, H, C[border], 3)
    pyxel.line(X + 3, Y + 1, X + W - 4, Y + 1, C["ui1"])  # 上のふちの光


# ボタンの見た目: (地, 上の光, 下の影, 文字)
STYLES = {
    "normal": ("ui2", "ui3", "ui1", "text"),
    "primary": ("accent0", "accent1", "line", "text"),
    "armed": ("accent0", "gold", "line", "gold"),
    "disabled": ("ui1", "ui1", "ui4", "muted"),
    "tab": ("ui1", "ui2", "ui4", "text"),
    "tab_on": ("ui3", "text", "ui2", "ui0"),
}


def button(rect, label, font, style="normal", sub=None, icon_name=None):
    """押せるボタン。sub は 2 行目（金額など）。"""
    X, Y, W, H = _hd(rect)
    bg, hi, lo, fg = STYLES[style]
    _round_rect(X, Y + 1, W, H - 1, C[lo], 3)          # 下に 1px の厚み
    _round_rect(X, Y, W, H - 2, C[bg], 3)
    pyxel.line(X + 3, Y + 1, X + W - 4, Y + 1, C[hi])
    if style == "armed":
        _round_border(X, Y, W, H - 1, C["gold"], 3)
    lines = [label] + ([sub] if sub else [])
    lh = 13
    top = Y + (H - 2 - lh * len(lines)) // 2 + 1
    for i, s in enumerate(lines):
        tw = font.text_width(s)
        iw = 16 if icon_name and i == 0 else 0
        tx = X + (W - tw - iw) // 2 + iw
        if iw:
            icon(icon_name, tx - 15, top + i * lh)
        col = fg if i == 0 else ("gold" if style != "disabled" else "muted")
        pyxel.text(tx, top + i * lh, s, C[col], font)


def bar(rect, value, col="lime", bg="ui1"):
    """0〜1 の棒。"""
    X, Y, W, H = _hd(rect)
    _round_rect(X, Y, W, H, C[bg], 2)
    w = round(max(0.0, min(1.0, value)) * W)
    if w >= 4:
        _round_rect(X, Y, w, H, C[col], 2)
        pyxel.line(X + 2, Y + 1, X + w - 3, Y + 1, C["text"] if col in ("lime", "gold") else C[col])


# --- アイコン（12×12、実際の画面の座標）------------------------------------
def icon(name, x, y):
    f = ICONS.get(name)
    if f:
        f(x, y)


def _coin(x, y):
    pyxel.circ(x + 6, y + 6, 5, C["accent0"])
    pyxel.circ(x + 6, y + 5, 5, C["gold"])
    pyxel.line(x + 4, y + 3, x + 6, y + 5, C["accent0"])
    pyxel.line(x + 8, y + 3, x + 6, y + 5, C["accent0"])
    pyxel.line(x + 6, y + 5, x + 6, y + 8, C["accent0"])
    pyxel.line(x + 4, y + 6, x + 8, y + 6, C["accent0"])


def _guest(x, y):
    pyxel.circ(x + 6, y + 3, 3, C["skin0"])
    pyxel.rect(x + 2, y + 7, 9, 5, C["towel1"])


def _star(x, y):
    pyxel.tri(x + 6, y, x + 1, y + 11, x + 11, y + 11, C["gold"])
    pyxel.tri(x, y + 4, x + 12, y + 4, x + 6, y + 9, C["gold"])


def _flame(x, y):
    pyxel.tri(x + 6, y, x + 1, y + 9, x + 11, y + 9, C["fire0"])
    pyxel.circ(x + 6, y + 8, 4, C["fire0"])
    pyxel.circ(x + 6, y + 8, 2, C["fire1"])


def _drop(x, y):
    pyxel.tri(x + 6, y, x + 2, y + 7, x + 10, y + 7, C["water1"])
    pyxel.circ(x + 6, y + 8, 4, C["water1"])
    pyxel.pset(x + 4, y + 7, C["water3"])


def _onsen(x, y):
    pyxel.elli(x, y + 7, 12, 5, C["water1"])
    for k in range(3):
        pyxel.line(x + 3 + k * 3, y + 1, x + 3 + k * 3, y + 6, C["text"])


def _chair(x, y):
    pyxel.line(x + 1, y + 9, x + 8, y + 9, C["text"])
    pyxel.line(x + 8, y + 9, x + 11, y + 3, C["text"])
    pyxel.line(x + 1, y + 10, x + 1, y + 11, C["muted"])
    pyxel.line(x + 8, y + 10, x + 8, y + 11, C["muted"])


def _sofa(x, y):
    pyxel.rect(x, y + 4, 12, 7, C["sofa1"])
    pyxel.rect(x + 2, y + 6, 8, 3, C["sofa0"])


def _bowl(x, y):
    pyxel.elli(x, y + 4, 12, 7, C["cloth"])
    pyxel.rect(x + 1, y + 4, 10, 3, C["fire1"])
    pyxel.line(x + 8, y, x + 11, y + 4, C["cedar2"])


def _bag(x, y):
    pyxel.rect(x + 1, y + 4, 10, 8, C["hatred"])
    pyxel.circb(x + 6, y + 4, 3, C["hatred"])


def _desk(x, y):
    pyxel.rect(x, y + 6, 12, 5, C["cedar2"])
    pyxel.circ(x + 6, y + 2, 2, C["skin0"])
    pyxel.rect(x + 4, y + 4, 5, 2, C["staff"])


def _locker(x, y):
    pyxel.rect(x + 1, y + 1, 10, 11, C["tile1"])
    pyxel.line(x + 6, y + 1, x + 6, y + 11, C["tile0"])
    pyxel.line(x + 1, y + 6, x + 10, y + 6, C["tile0"])
    pyxel.pset(x + 4, y + 3, C["metal0"])
    pyxel.pset(x + 9, y + 3, C["metal0"])


def _wash(x, y):
    pyxel.rect(x + 1, y + 2, 10, 6, C["tile1"])
    pyxel.rect(x + 4, y + 1, 4, 2, C["metal2"])
    pyxel.circ(x + 6, y + 9, 2, C["water2"])


def _hat(x, y, col="felt1"):
    pyxel.circ(x + 6, y + 5, 4, C[col])
    pyxel.rect(x + 2, y + 5, 9, 3, C[col])
    pyxel.rect(x, y + 8, 13, 2, C[col])


def big_hat(X, Y, got):
    """大きなサウナハット（32×26）。got: もらえた（金）/ まだ（影）。"""
    if not got:
        pyxel.circ(X + 16, Y + 11, 10, C["ui1"])
        pyxel.rect(X + 6, Y + 11, 21, 9, C["ui1"])
        pyxel.rect(X, Y + 19, 32, 5, C["ui1"])
        return
    pyxel.circ(X + 16, Y + 11, 10, C["felt0"])
    pyxel.rect(X + 6, Y + 11, 21, 9, C["felt0"])
    pyxel.circ(X + 15, Y + 10, 8, C["gold"])
    pyxel.rect(X + 7, Y + 10, 17, 9, C["gold"])
    pyxel.rect(X + 6, Y + 15, 21, 3, C["accent0"])  # 帯
    pyxel.rect(X, Y + 19, 32, 5, C["felt0"])          # つば
    pyxel.rect(X + 1, Y + 19, 30, 2, C["gold"])
    pyxel.rect(X + 15, Y, 3, 3, C["text"])           # つまみ
    pyxel.line(X + 10, Y + 5, X + 12, Y + 3, C["text"])


def _thermo(x, y):
    pyxel.rect(x + 5, y, 3, 9, C["text"])
    pyxel.rect(x + 6, y + 4, 1, 5, C["red"])
    pyxel.circ(x + 6, y + 9, 2, C["red"])


def _ladle(x, y):
    pyxel.line(x + 1, y + 1, x + 7, y + 7, C["cedar3"])
    pyxel.circ(x + 8, y + 8, 3, C["cedar2"])


def _empty(x, y):
    pyxel.rect(x + 5, y + 1, 3, 11, C["muted"])
    pyxel.rect(x + 1, y + 5, 11, 3, C["muted"])


def _breaker(x, y):
    pyxel.line(x + 1, y + 11, x + 11, y + 1, C["red"])
    pyxel.line(x + 1, y + 1, x + 11, y + 11, C["red"])


ICONS = {
    "coin": _coin, "guest": _guest, "star": _star, "warm": _flame, "water": _drop, "bath": _onsen,
    "rest": _chair, "indoor_rest": _chair, "lounge": _sofa, "restaurant": _bowl, "shop": _bag, "reception": _desk, "locker": _locker, "wash": _wash, "hat": _hat,
    "thermo": _thermo, "ladle": _ladle, "empty": _empty, "demolish": _breaker,
}


def facility_icon(kind):
    """施設の種類 → アイコンの名前。"""
    from sim import facilities as fa
    if kind is None:
        return "empty"
    return {"warm": "warm", "bath": "bath"}.get(fa.FACILITIES[kind]["group"], fa.FACILITIES[kind]["group"])


# --- 店のロゴ（実際の画面の座標。size は一辺の px）------------------------------
def logo(X, Y, size, brand):
    """マーク × 色 × 枠 でできた店のロゴ。brand は game.brand。"""
    fg, bg = (C[n] for n in c.LOGO_COLORS[brand["color"]])
    frame = c.LOGO_FRAMES[brand["frame"]]
    r = size // 2
    cx, cy = X + r, Y + r
    if frame == "circle":
        pyxel.circ(cx, cy, r, bg)
        pyxel.circb(cx, cy, r, fg)
    elif frame == "square":
        pyxel.rect(X, Y, size, size, bg)
        pyxel.rectb(X, Y, size, size, fg)
    else:  # のれん: 上の棒と、3 枚の布
        pyxel.rect(X, Y, size, max(1, size // 10), fg)
        w = size // 3
        for k in range(3):
            pyxel.rect(X + k * w + (1 if k else 0), Y + size // 10, w - 1, size - size // 10, bg)
    _mark(c.LOGO_MARKS[brand["mark"]], cx, cy + (size // 12 if frame == "noren" else 0), size * 0.55, fg, bg)


def goods_icon(item, X, Y, size, brand):
    """自分の店のグッズの見本（実際の画面の座標。一辺 size px）: 店の色の品に、ロゴのマークが入る。

    品は地の色、ふちとマークはマークの色（暗い地の色でも、ふちで形がわかる）。
    """
    fg, bg = (C[n] for n in c.LOGO_COLORS[brand["color"]])
    k = size / 16
    mark = c.LOGO_MARKS[brand["mark"]]

    def box(x, y, w, h, col):
        pyxel.rect(X + round(x * k), Y + round(y * k), max(1, round(w * k)), max(1, round(h * k)), col)

    def body(parts, grow, col):
        for x, y, w, h in parts:
            pyxel.rect(X + round(x * k) - grow, Y + round(y * k) - grow,
                       max(1, round(w * k)) + 2 * grow, max(1, round(h * k)) + 2 * grow, col)

    if item == "hat":  # サウナハット: 丸い山と、広いつば。てっぺんにひも
        parts = [(5, 2, 6, 2), (4, 3, 8, 2), (3, 5, 10, 6), (1, 11, 14, 2)]
        body(parts, 1, fg)
        body(parts, 0, bg)
        box(7.4, 0, 1.2, 2, fg)
        _mark(mark, X + 8 * k, Y + 7.3 * k, 6.5 * k, fg, bg)
    elif item == "tshirt":  # T シャツ: 胸にマーク
        parts = [(4, 2, 8, 12), (1, 2, 14, 4)]
        body(parts, 1, fg)
        body(parts, 0, bg)
        box(6.5, 1.4, 3, 1.6, fg)  # えり
        _mark(mark, X + 8 * k, Y + 8.6 * k, 6 * k, fg, bg)
    elif item == "towel":  # タオル: 上下に線、まん中にマーク
        parts = [(3, 1, 10, 14)]
        body(parts, 1, fg)
        body(parts, 0, bg)
        box(3, 2.6, 10, 0.8, fg)
        box(3, 12.6, 10, 0.8, fg)
        _mark(mark, X + 8 * k, Y + 7.8 * k, 6 * k, fg, bg)
    else:  # ドリンク: びんに、店の色のラベル
        body([(5, 4, 6, 11), (6.5, 1, 3, 3)], 1, C["ui3"])
        body([(5, 4, 6, 11), (6.5, 1, 3, 3)], 0, C["bottle1"])
        box(6.5, 0.6, 3, 1.4, fg)   # ふた
        box(5, 6.5, 6, 6, bg)       # ラベル
        _mark(mark, X + 8 * k, Y + 9.5 * k, 4.6 * k, fg, bg)


def _mark(kind, cx, cy, s, fg, bg):
    """ロゴのマーク。中心 (cx, cy)、大きさ s。"""
    h = s / 2
    if kind == "flame":
        pyxel.tri(cx, cy - h, cx - h * 0.7, cy + h * 0.4, cx + h * 0.7, cy + h * 0.4, fg)
        pyxel.circ(cx, cy + h * 0.35, h * 0.62, fg)
        pyxel.circ(cx, cy + h * 0.45, h * 0.3, bg)
    elif kind == "hat":
        pyxel.circ(cx, cy - h * 0.1, h * 0.6, fg)
        pyxel.rect(cx - h * 0.6, cy - h * 0.1, h * 1.2 + 1, h * 0.5, fg)
        pyxel.rect(cx - h, cy + h * 0.4, h * 2 + 1, max(1, h * 0.25), fg)
    elif kind == "snow":
        for dx, dy in ((1, 0), (0.5, 0.87), (-0.5, 0.87)):
            pyxel.line(cx - dx * h, cy - dy * h, cx + dx * h, cy + dy * h, fg)
        pyxel.circ(cx, cy, max(1, h * 0.2), fg)
    elif kind == "tree":
        for k in range(3):
            y = cy - h + k * h * 0.55
            w = h * (0.45 + k * 0.25)
            pyxel.tri(cx, y, cx - w, y + h * 0.6, cx + w, y + h * 0.6, fg)
        pyxel.rect(cx - max(1, h * 0.12), cy + h * 0.65, max(2, h * 0.25), h * 0.35, fg)
    elif kind == "wave":
        import math
        for row in (-0.35, 0.35):
            for i in range(int(-h), int(h) + 1):
                y = cy + row * h + math.sin(i / max(1, h) * 3.2) * h * 0.25
                pyxel.rect(cx + i, y, 1, max(1, h * 0.18), fg)
    else:  # moon
        pyxel.circ(cx, cy, h * 0.8, fg)
        pyxel.circ(cx + h * 0.35, cy - h * 0.25, h * 0.7, bg)
