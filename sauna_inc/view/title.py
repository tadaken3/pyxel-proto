"""タイトル画面: 雪の湖畔のサウナ小屋（コンセプトムービーの最初の絵）。"""

from view import gfx as pyxel

import const as c
import text_ja as t
from view.layout import hit

# ロゴ用の 5×7 ドット文字
_GLYPHS = {
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "N": ("10001", "11001", "10101", "10101", "10011", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10000", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000",) * 7,
}
LOGO, SCALE = t.GAME_TITLE, 3
CONFIRM_FRAMES = 90


class Title:
    def __init__(self, screen_w, font, has_save):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.has_save = has_save
        self.confirm_until = 0  # 「はじめから」でセーブを消す確認の期限

    def _buttons(self):
        if self.has_save:
            return {"continue": (self.ox + 46, 118, 78, 20), "new": (self.ox + 132, 118, 78, 20)}
        return {"new": (self.ox + 89, 118, 78, 20)}

    def tap(self, px, py):
        """"continue" / "new" を返す。セーブがあるときの「はじめから」は 2 タップで確定。"""
        for name, rect in self._buttons().items():
            if not hit(rect, px, py):
                continue
            if name == "new" and self.has_save and pyxel.frame_count >= self.confirm_until:
                self.confirm_until = pyxel.frame_count + CONFIRM_FRAMES
                return None
            return name
        self.confirm_until = 0
        return None

    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    def _center(self, y, s, col):
        self._text(self.ox + (c.CORE_W - self.font.text_width(s)) // 2, y, s, col)

    def _logo(self, x, y, col):
        for i, ch in enumerate(LOGO):
            for row, line in enumerate(_GLYPHS[ch]):
                for col_i, bit in enumerate(line):
                    if bit == "1":
                        pyxel.rect(x + (i * 6 + col_i) * SCALE, y + row * SCALE, SCALE, SCALE, col)

    def draw(self):
        ox, w, f = self.ox, self.w, pyxel.frame_count
        pyxel.cls(c.NAVY)
        for i in range(48):  # 星
            sx, sy = (i * 97) % w, (i * 53) % 96
            if (f // 20 + i) % 7:
                pyxel.pset(sx, sy, c.LBLUE if i % 3 else c.WHITE)
        pyxel.circ(ox + 222, 16, 6, c.YELLOW)  # 月
        pyxel.circ(ox + 219, 14, 1, c.ORANGE)

        logo_w = len(LOGO) * 6 * SCALE - SCALE
        lx = ox + (c.CORE_W - logo_w) // 2
        self._logo(lx + 2, 18, c.RED)
        self._logo(lx, 16, c.YELLOW)
        self._center(42, t.TITLE_SUB, c.WHITE)

        # 湖
        pyxel.rect(0, 104, w, c.CORE_H - 104, c.DBLUE)
        for i in range(26):
            rx = (i * 61 + f // 6) % w
            pyxel.line(rx, 108 + (i * 7) % 34, rx + 4, 108 + (i * 7) % 34, c.CYAN if i % 2 else c.LBLUE)
        # 雪の岸
        pyxel.rect(0, 100, ox + 150, 5, c.WHITE)
        pyxel.rect(ox + 150, 102, 14, 3, c.WHITE)
        # 木
        for tx in (ox + 12, ox + 30, ox + 136):
            pyxel.rect(tx + 4, 94, 2, 6, c.BROWN)
            for k in range(3):
                pyxel.tri(tx + 5, 72 + k * 7, tx - 1 + k, 82 + k * 6, tx + 11 - k, 82 + k * 6, c.TEAL)
                pyxel.line(tx + 3, 76 + k * 7, tx + 7, 76 + k * 7, c.WHITE)
        # 小屋
        hx, hy = ox + 56, 72
        pyxel.rect(hx, hy, 60, 28, c.BROWN)
        for ly in range(hy + 4, hy + 28, 4):
            pyxel.line(hx, ly, hx + 59, ly, c.PURPLE)
        pyxel.tri(hx - 5, hy, hx + 64, hy, hx + 30, hy - 16, c.GRAY)
        pyxel.tri(hx - 5, hy - 1, hx + 64, hy - 1, hx + 30, hy - 17, c.WHITE)
        pyxel.tri(hx + 1, hy, hx + 58, hy, hx + 30, hy - 12, c.GRAY)
        pyxel.rect(hx + 44, hy - 18, 5, 9, c.GRAY)  # 煙突
        for k in range(4):
            sy = hy - 22 - ((f // 8 + k * 5) % 18)
            pyxel.pset(hx + 46 + (k * 3 + f // 16) % 4, sy, c.GRAY)
        pyxel.rect(hx + 10, hy + 9, 14, 9, c.YELLOW)  # 窓
        pyxel.line(hx + 17, hy + 9, hx + 17, hy + 17, c.BROWN)
        pyxel.rect(hx + 36, hy + 8, 10, 20, c.PURPLE)  # ドア
        pyxel.rect(hx + 62, 98, 20, 3, c.ORANGE)  # 桟橋

        confirming = pyxel.frame_count < self.confirm_until
        for name, rect in self._buttons().items():
            x, y, bw, bh = rect
            armed = name == "new" and confirming
            pyxel.rect(x, y, bw, bh, c.PURPLE if armed or name == "continue" else c.DBLUE)
            pyxel.rectb(x, y, bw, bh, c.YELLOW if armed or name == "continue" else c.LBLUE)
            label = t.TITLE_CONTINUE if name == "continue" else (t.TITLE_NEW if self.has_save else t.TITLE_START)
            if armed:
                label = t.BTN_AGAIN
            self._text(x + (bw - self.font.text_width(label)) // 2, y + 5, label, c.WHITE)
        if confirming:
            self._center(106, t.TITLE_ERASE, c.PINK)
