"""店の評価カード（上の帯の★をタップ）: 観点ごとの点と上げ方、減点のもと。部品の座標（256×144）で描く。"""

import const as c
import text_ja as t
from sim import scorecard
from view import gfx as ui
from view import uikit
from view.layout import hit

ROW = 8          # 観点 1 行の高さ
MROW = 10        # 減点のもと 1 行の高さ
MINUS_ROWS = 4   # 減点のもとは重いものから 4 件


class Scorecard:
    def __init__(self, game, lay, font):
        self.game, self.lay, self.font = game, lay, font
        self.is_open = False
        self.selected = None   # ("aspect", キー) / ("minus", キー)

    def open(self):
        self.is_open = True
        weak = scorecard.weakest(self.game)
        minus = scorecard.minus(self.game, MINUS_ROWS)
        if minus:
            self.selected = ("minus", minus[0][0])
        elif weak:
            self.selected = ("aspect", weak)
        else:
            self.selected = None

    def close(self):
        self.is_open = False

    def rect(self):
        return self.lay.ox + 6, c.HUD_H + 2, c.CORE_W - 12, c.BAR_Y - c.HUD_H - 4

    def _close_button(self):
        x, y, w, h = self.rect()
        return x + w - 40, y + 3, 36, 13

    def _aspect_row(self, i):
        x, y, w, h = self.rect()
        return x + 4, y + 26 + i * ROW, 118, ROW

    def _minus_row(self, i):
        x, y, w, h = self.rect()
        return x + 128, y + 26 + i * MROW, w - 132, MROW

    def tap(self, px, py):
        """カードの上のタップは、ここで受けて True。"""
        if not self.is_open:
            return False
        if hit(self._close_button(), px, py) or not hit(self.rect(), px, py):
            self.close()
            return True
        from sim import judging
        for i, key in enumerate(judging.ASPECTS):
            if hit(self._aspect_row(i), px, py):
                self.selected = ("aspect", key)
        for i, (key, _, _) in enumerate(scorecard.minus(self.game, MINUS_ROWS)):
            if hit(self._minus_row(i), px, py):
                self.selected = ("minus", key)
        return True

    def _text(self, x, y, s, col):
        ui.text(x, y, s, col, self.font)

    def draw(self):
        if not self.is_open:
            return
        g = self.game
        x, y, w, h = self.rect()
        uikit.panel((x, y, w, h), border="gold")
        self._text(x + 6, y + 4, t.SCORE_TITLE, c.YELLOW)
        uikit.button(self._close_button(), t.SCORE_CLOSE, self.font.font, "primary")
        # 左: 観点ごとの点（いちばん新しい発表）
        sub = t.SCORE_LAST.format(n=len(g.judgments)) if g.judgments else t.SCORE_BEFORE
        self._text(x + 6, y + 15, sub, c.GRAY)
        for i, (key, value) in enumerate(scorecard.aspects(g)):
            rx, ry, rw, rh = self._aspect_row(i)
            chosen = self.selected == ("aspect", key)
            if chosen:
                ui.rect(rx - 2, ry - 1, rw + 2, rh, c.NAVY)
            self._text(rx, ry, t.ASPECTS[key], c.YELLOW if chosen else c.WHITE)
            frac = 0 if value is None else value / c.ASPECT_MAX
            style = "gold" if value is not None and value >= c.AWARD_ASPECT else "ui3"
            uikit.bar((rx + 30, ry + 2, 64, 4), frac, style)
            self._text(rx + 100, ry, "-" if value is None else str(value),
                       c.GRAY if value is None else (c.PINK if value < c.COMMENT_LOW else c.WHITE))
        # 右: 減点のもと
        mx = x + 128
        self._text(mx, y + 15, t.SCORE_MINUS, c.PINK)
        items = scorecard.minus(g, MINUS_ROWS)
        if not items:
            self._text(mx, y + 26, t.SCORE_MINUS_NONE, c.LIME)
        for i, (key, amount, _) in enumerate(items):
            rx, ry, rw, rh = self._minus_row(i)
            chosen = self.selected == ("minus", key)
            if chosen:
                ui.rect(rx - 2, ry - 1, rw + 2, rh, c.NAVY)
            label = t.MINUS_LABELS.get(key) or t.COMMENTS.get(key, key)
            self._text(rx, ry + 1, label, c.YELLOW if chosen else c.WHITE)
            self._text(rx + rw - 4 - self.font.text_width(amount), ry + 1, amount, c.PINK)
        # 右下: 上げ方
        hy = y + h - 26
        ui.line(mx, hy - 3, x + w - 6, hy - 3, c.DBLUE)
        if self.selected is None:
            self._text(mx, hy, t.SCORE_TAP, c.GRAY)
            return
        kind, key = self.selected
        lines = (t.SCORE_HINTS if kind == "aspect" else t.MINUS_HINTS).get(key, ("", ""))
        for k, line in enumerate(lines):
            self._text(mx, hy + k * 11, line, c.LBLUE if k == 0 else c.WHITE)
