"""立地をえらぶ画面。新しく店をひらくときに出る。"""

from view import gfx as pyxel

import const as c
import text_ja as t
from sim import location as loc
from view.layout import hit

CARD_W, CARD_H, CARD_GAP = 60, 78, 3


class Select:
    def __init__(self, screen_w, font, best_rank):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.best_rank = best_rank
        self.chosen = "lake"

    def _card(self, i):
        return self.ox + 4 + i * (CARD_W + CARD_GAP), 20, CARD_W, CARD_H

    def _start(self):
        return self.ox + 68, 106, 120, 20

    def tap(self, px, py):
        """「ここではじめる」が押されたら、えらんだ立地を返す。"""
        for i, key in enumerate(loc.ORDER):
            if hit(self._card(i), px, py) and loc.unlocked(key, self.best_rank):
                self.chosen = key
        return self.chosen if hit(self._start(), px, py) else None

    def _center(self, rect, y, s, col):
        x, _, w, _ = rect
        pyxel.text(x + max(1, (w - self.font.text_width(s)) // 2), y, s, col, self.font)

    def draw(self):
        pyxel.cls(c.NAVY)
        full = (self.ox, 0, c.CORE_W, 0)
        self._center(full, 4, t.SELECT_TITLE, c.YELLOW)
        for i, key in enumerate(loc.ORDER):
            rect = self._card(i)
            x, y, w, h = rect
            info = loc.LOCATIONS[key]
            name, line1, line2 = t.LOCATIONS[key]
            open_ = loc.unlocked(key, self.best_rank)
            chosen = key == self.chosen
            pyxel.rect(x, y, w, h, c.DBLUE if open_ else c.BLACK)
            pyxel.rectb(x, y, w, h, c.YELLOW if chosen else (c.LBLUE if open_ else c.DBLUE))
            self._center(rect, y + 4, name, c.WHITE if open_ else c.GRAY)
            self._center(rect, y + 18, f"¥{info['rent']:,}/月", c.YELLOW if open_ else c.GRAY)
            if open_:
                for k, part in enumerate(self._wrap(line1) + self._wrap(line2)):
                    self._center(rect, y + 32 + k * 11, part, c.LBLUE)
            else:
                self._center(rect, y + 38, f"{info['unlock']}位以内", c.PINK)
                self._center(rect, y + 50, "で解放", c.PINK)
        self._center(full, 132, t.SELECT_BEST.format(rank=self.best_rank), c.GRAY)
        x, y, w, h = self._start()
        pyxel.rect(x, y, w, h, c.PURPLE)
        pyxel.rectb(x, y, w, h, c.YELLOW)
        self._center(self._start(), y + 5, t.SELECT_START, c.WHITE)

    def _wrap(self, text):
        """カードの幅（全角 5 字）で折り返す。"""
        return [text[i:i + 5] for i in range(0, len(text), 5)]
