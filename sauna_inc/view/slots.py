"""お店をえらぶ画面: セーブの枠（3 つ）を並べる。つづける・あいた枠ではじめる・閉店する。

枠の中身は sim/archive.py の記録（entry）と同じ形で受け取る。あいた枠は None。
"""

import pyxel as px

from view import gfx as pyxel

import const as c
import text_ja as t
from view import uikit
from view.layout import hit

CARD_W, CARD_H, CARD_GAP = 80, 100, 4
CONFIRM_FRAMES = 90
NAME_CHARS = 12  # カードの幅に入る字数（全角）


class Slots:
    def __init__(self, screen_w, font, entries, current=None):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.entries = list(entries)   # 枠ごとの記録（なければ None）
        self.current = current         # さいごに遊んだ枠（金の枠で示す）
        self.confirm = None            # 「閉店する」を 1 回押した枠
        self.confirm_until = 0

    def _card(self, i):
        return self.ox + 6 + i * (CARD_W + CARD_GAP), 20, CARD_W, CARD_H

    def _play(self, i):
        x, y, _, _ = self._card(i)
        return x + 6, y + 62, CARD_W - 12, 16

    def _erase(self, i):
        x, y, _, _ = self._card(i)
        return x + 14, y + 82, CARD_W - 28, 12

    def _back(self):
        return self.ox + 4, 2, 40, 14

    def _confirming(self, i):
        return self.confirm == i and px.frame_count < self.confirm_until

    def tap(self, tx, ty):
        """("play", 枠) / ("new", 枠) / ("erase", 枠) / "back" を返す。閉店は 2 タップで確定。"""
        if hit(self._back(), tx, ty):
            return "back"
        for i, item in enumerate(self.entries):
            if hit(self._play(i), tx, ty):
                self.confirm = None
                return ("play" if item else "new", i)
            if item and hit(self._erase(i), tx, ty):
                if self._confirming(i):
                    self.confirm = None
                    return ("erase", i)
                self.confirm, self.confirm_until = i, px.frame_count + CONFIRM_FRAMES
                return None
        self.confirm = None
        return None

    def _center(self, rect, y, s, col):
        x, _, w, _ = rect
        pyxel.text(x + max(1, (w - self.font.text_width(s)) // 2), y, s, col, self.font)

    def draw(self):
        S = c.UI_SCALE
        px.cls(uikit.C["ui4"])
        full = (self.ox, 0, c.CORE_W, 0)
        self._center(full, 4, t.SLOTS_TITLE, c.YELLOW)
        armed = None
        for i, item in enumerate(self.entries):
            rect = self._card(i)
            x, y, w, h = rect
            uikit.panel(rect, border="gold" if item and i == self.current else ("ui3" if item else "ui1"),
                        bg="ui1" if item else "ui0")
            if not item:
                self._center(rect, y + 30, t.SLOTS_EMPTY, c.GRAY)
                uikit.button(self._play(i), t.SELECT_START, self.font.font, "normal")
                continue
            try:
                uikit.logo((x + w // 2) * S - 14, (y + 5) * S, 28, dict(item.get("brand", {})))
            except (KeyError, IndexError, TypeError):
                pass
            self._center(rect, y + 22, str(item.get("name", ""))[:NAME_CHARS], c.WHITE)
            stage = t.LOCATIONS.get(item.get("stage"), ("?",))[0]
            self._center(rect, y + 32, t.SLOTS_WHERE.format(stage=stage, year=item.get("year", 1)), c.LBLUE)
            self._center(rect, y + 41, t.MEMORIES_FUNDS.format(funds=t.yen(item.get("funds", 0))), c.YELLOW)
            rank = item.get("best_rank")
            self._center(rect, y + 50, t.SLOTS_RANK.format(rank=f"{rank:,}") if rank else t.SLOTS_NO_RANK,
                         c.WHITE if rank else c.GRAY)
            uikit.button(self._play(i), t.SLOTS_PLAY, self.font.font, "primary")
            on = self._confirming(i)
            armed = i if on else armed
            uikit.button(self._erase(i), t.BTN_AGAIN if on else t.SLOTS_CLOSE, self.font.font,
                         "armed" if on else "normal")
        self._center(full, 128, t.SLOTS_CONFIRM if armed is not None else t.SLOTS_HINT,
                     c.PINK if armed is not None else c.GRAY)
        uikit.button(self._back(), t.BTN_BACK, self.font.font, "normal")
