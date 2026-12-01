"""立地をえらぶ画面。新しく店をひらくときに出る。"""

import math

import pyxel as px

from view import gfx as pyxel

import const as c
import text_ja as t
from sim import location as loc
from view import iso as isov
from view import uikit
from view.layout import hit
from view.palette import C

CARD_W, CARD_H, CARD_GAP = 80, 78, 4


class Select:
    def __init__(self, screen_w, font, best_rank, cleared=()):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.best_rank = best_rank
        self.cleared = list(cleared)  # 受賞したことのあるステージ
        self.chosen = loc.ORDER[0]

    def _card(self, i):
        return self.ox + 6 + i * (CARD_W + CARD_GAP), 20, CARD_W, CARD_H

    def _start(self):
        return self.ox + 68, 106, 120, 20

    def tap(self, tx, ty):
        """「ここではじめる」が押されたら、えらんだステージを返す。（px はこのファイルでは pyxel のこと）"""
        for i, key in enumerate(loc.ORDER):
            if hit(self._card(i), tx, ty) and loc.unlocked(key, self.cleared):
                self.chosen = key
        return self.chosen if hit(self._start(), tx, ty) else None

    def _center(self, rect, y, s, col):
        x, _, w, _ = rect
        pyxel.text(x + max(1, (w - self.font.text_width(s)) // 2), y, s, col, self.font)

    def draw(self):
        S = c.UI_SCALE
        pyxel.cls(C["ui4"])
        full = (self.ox, 0, c.CORE_W, 0)
        self._center(full, 4, t.SELECT_TITLE, c.YELLOW)
        for i, key in enumerate(loc.ORDER):
            rect = self._card(i)
            x, y, w, h = rect
            info = loc.STAGES[key]
            name, line1, line2 = t.LOCATIONS[key]
            open_ = loc.unlocked(key, self.cleared)
            chosen = key == self.chosen
            uikit.panel(rect, border="gold" if chosen else ("ui3" if open_ else "ui1"),
                        bg="ui1" if chosen else "ui0")
            thumb(key, (x + 3) * S, (y + 3) * S, (w - 6) * S, 26 * S, open_)
            self._center(rect, y + 31, name, c.WHITE if open_ else c.GRAY)
            self._center(rect, y + 42, t.SELECT_RENT.format(rent=t.yen(info['rent'])), c.YELLOW if open_ else c.GRAY)
            if open_:
                for k, part in enumerate(self._wrap(line1) + self._wrap(line2)):
                    self._center(rect, y + 53 + k * 7, part, c.LBLUE)
            else:
                self._center(rect, y + 55, t.SELECT_LOCKED[0], c.PINK)
                self._center(rect, y + 64, t.SELECT_LOCKED[1], c.PINK)
        self._center(full, 132, t.SELECT_BEST.format(rank=self.best_rank), c.GRAY)
        uikit.button(self._start(), t.SELECT_START, self.font.font, "primary")

    def _wrap(self, text):
        """カードの幅（全角 12 字）で折り返す。"""
        return [text[i:i + 12] for i in range(0, len(text), 12)]


def thumb(stage, X, Y, W, H, open_):
    """カードの上の小さな景色（実際の画面の座標）。解放前は暗くする。"""
    px.clip(X, Y, W, H)
    horizon = Y + H * 2 // 3
    if stage == "tokyo":
        for yy in range(Y, horizon):
            k = min(3, (yy - Y) * 4 // (horizon - Y))
            px.line(X, yy, X + W, yy, C[("night0", "night1", "night2", "dusk")[k]])
        bx = X
        for i in range(12):
            bw, bh = 10 + (i * 7) % 9, 14 + (i * 23) % 26
            px.rect(bx, horizon - bh, bw, bh, C["bldg0" if i % 2 else "bldg1"])
            for wy in range(horizon - bh + 3, horizon - 2, 5):
                for wx in range(bx + 2, bx + bw - 2, 4):
                    if (wx + wy + i) % 3 == 0:
                        px.pset(wx, wy, C["win0"])
            bx += bw + 1
        px.rect(X, horizon, W, H, C["asph1"])
    elif stage == "city":
        for yy in range(Y, horizon):
            px.line(X, yy, X + W, yy, C["day0" if yy < Y + H // 3 else "day1"])
        for i in range(5):
            hx = X + 4 + i * 23
            px.rect(hx, horizon - 12, 16, 12, C["house0" if i % 2 else "house1"])
            px.tri(hx - 2, horizon - 12, hx + 18, horizon - 12, hx + 8, horizon - 20, C["roof0" if i % 2 else "roof1"])
            px.rect(hx + 5, horizon - 8, 4, 3, C["win1"])
        px.rect(X, horizon, W, H, C["field0"])
        px.rect(X, horizon, W, 3, C["road"])
    else:
        for yy in range(Y, horizon):
            px.line(X, yy, X + W, yy, C["sky1" if yy < Y + H // 3 else "sky2"])
        for xx in range(X, X + W):
            h = 14 + 6 * math.sin((xx - X) / 11) + 3 * math.sin((xx - X) / 4)
            px.line(xx, horizon - h, xx, horizon, C["haze1"])
            if h > 18:
                px.line(xx, horizon - h, xx, horizon - h + 2, C["snow"])
        px.rect(X, horizon, W, H, C["meadow0"])
        isov.tree(X + 14, horizon + 10, 0.5)
        isov.tree(X + W - 16, horizon + 12, 0.6)
    if not open_:  # 解放前: 1 行おきに暗くして錠前
        for yy in range(Y, Y + H, 2):
            px.line(X, yy, X + W, yy, C["ui0"])
        cx, cy = X + W // 2, Y + H // 2
        px.circb(cx, cy - 4, 5, C["muted"])
        px.rect(cx - 7, cy - 2, 15, 11, C["muted"])
        px.rect(cx - 1, cy + 2, 3, 4, C["ui0"])
    px.clip()
