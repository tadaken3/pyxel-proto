"""実績の画面: ふつうの実績と、しばりプレイ。達成したものは金色、まだのものは条件だけ見せる。

タイトルと、経営 → その他 から開く。位置と大きさは部品の座標（256×144）。
"""

import const as c
import text_ja as t
from sim import achievements
from view import gfx as ui
from view import uikit
from view.layout import hit

ROWS = 5          # 1 ページの行数（2 列）
ROW_H = 21


class Achievements:
    def __init__(self, screen_w, font, got, back=None):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.got = set(got)
        self.back = back   # 閉じたあとにもどる画面（なければタイトル）
        self.page = 0

    @property
    def pages(self):
        return (len(achievements.KEYS) + ROWS * 2 - 1) // (ROWS * 2)

    def _buttons(self):
        x = self.ox
        return {"prev": (x + 150, 2, 20, 14), "next": (x + 172, 2, 20, 14), "close": (x + c.CORE_W - 56, 2, 52, 14)}

    def tap(self, px, py):
        """閉じたら True。"""
        b = self._buttons()
        if hit(b["close"], px, py):
            return True
        if hit(b["prev"], px, py):
            self.page = (self.page - 1) % self.pages
        elif hit(b["next"], px, py):
            self.page = (self.page + 1) % self.pages
        return False

    def draw(self):
        from view.palette import C
        font = self.font.font
        ui.cls(C["ui4"])
        ui.rect(0, 0, self.w, 18, c.BLACK)
        ui.text(self.ox + 6, 3, t.ACH_TITLE, c.YELLOW, self.font)
        count = t.ACH_COUNT.format(n=len(self.got & set(achievements.KEYS)), total=len(achievements.KEYS))
        ui.text(self.ox + 34, 3, count, c.WHITE, self.font)
        b = self._buttons()
        uikit.button(b["prev"], "<", font, "normal")
        uikit.button(b["next"], ">", font, "normal")
        uikit.button(b["close"], t.ACH_CLOSE, font, "primary")
        page = f"{self.page + 1}/{self.pages}"
        ui.text(b["prev"][0] - 4 - self.font.text_width(page), 3, page, c.GRAY, self.font)
        keys = achievements.KEYS[self.page * ROWS * 2:(self.page + 1) * ROWS * 2]
        col_w = (c.CORE_W - 14) // 2
        for i, key in enumerate(keys):
            x = self.ox + 5 + (i // ROWS) * (col_w + 4)
            y = 22 + (i % ROWS) * (ROW_H + 2)
            done = key in self.got
            challenge = achievements.KIND[key] == "challenge"
            uikit.panel((x, y, col_w, ROW_H), border="gold" if done else "ui2", shadow=False)
            name, how = t.ACHIEVEMENTS[key]
            mark = "★" if done else "・"
            ui.text(x + 4, y + 1, mark + name, c.YELLOW if done else c.WHITE, self.font)
            if challenge:
                tag = t.ACH_KIND["challenge"]
                ui.text(x + col_w - 4 - self.font.text_width(tag), y + 1, tag, c.PINK, self.font)
            ui.text(x + 10, y + 11, how, c.LBLUE if done else c.GRAY, self.font)
