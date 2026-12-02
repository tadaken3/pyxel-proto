"""ライセンスの画面: 同梱しているもの（Pyxel など）の著作権表示とライセンスの全文。

文は assets/licenses.txt（tools/make_licenses.py で作る）。指でなぞるか ▲ ▼ で送る。
文字は実際の画面の解像度で、10px のフォントで描く（半角 6px。英語の 1 行 80 字が折り返さずに入る）。
"""

import unicodedata

import pyxel as px

import const as c
import text_ja as t
from view import uikit
from view.layout import hit
from view.palette import C

LINE_H = 11                  # 1 行の高さ（実際の px）
CHAR_W = 6                   # 10px のフォントの半角の幅（実際の px）
LEFT = 8                     # 文の左のすき間（実際の px）
TOP, BOTTOM = 34, c.SCREEN_H - 6  # 文を描く範囲（実際の px）


def _width(s):
    """表示の幅（半角 1、全角 2）。"""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in s)


def wrap(text, limit):
    """limit（半角の字数）で折り返した行の一覧。"""
    lines = []
    for raw in text.splitlines():
        line = ""
        for ch in raw:
            if _width(line + ch) > limit:
                lines.append(line)
                line = ""
            line += ch
        lines.append(line)
    return lines


def load(path="assets/licenses.txt"):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return t.LICENSES_MISSING


class Licenses:
    def __init__(self, screen_w, font, small_font, back=None):
        self.w = screen_w                 # 部品の座標の幅
        self.ox = (screen_w - c.CORE_W) // 2
        self.font, self.small = font, small_font
        self.back = back                  # 閉じたあとにもどる画面（なければタイトル）
        limit = (screen_w * c.UI_SCALE - LEFT - 12) // CHAR_W
        self.lines = wrap(load(), limit)
        self.scroll = 0                   # 上から何 px 送ったか
        self.drag_y = None
        self.closed = False

    @property
    def max_scroll(self):
        return max(0, len(self.lines) * LINE_H - (BOTTOM - TOP))

    def _buttons(self):
        right = self.ox + c.CORE_W
        return {"close": (right - 54, 2, 50, 14), "up": (right - 104, 2, 22, 14),
                "down": (right - 80, 2, 22, 14)}

    def tap(self, tx, ty):
        """閉じるが押されたら True。"""
        b = self._buttons()
        page = BOTTOM - TOP - LINE_H * 2
        if hit(b["close"], tx, ty):
            self.closed = True
        elif hit(b["up"], tx, ty):
            self.scroll = max(0, self.scroll - page)
        elif hit(b["down"], tx, ty):
            self.scroll = min(self.max_scroll, self.scroll + page)
        return self.closed

    def hold(self, down, y):
        """指でなぞって送る（毎フレーム、押しているか と 指の y（実際の px））。"""
        if down and self.drag_y is not None:
            self.scroll = max(0, min(self.max_scroll, self.scroll - (y - self.drag_y)))
        self.drag_y = y if down else None

    def draw(self):
        S = c.UI_SCALE
        px.cls(C["ui4"])
        px.rect(0, 0, self.w * S, TOP - 4, C["ui0"])
        px.text(self.ox * S + 8, 8, t.LICENSES_TITLE, C["gold"], self.font.font)
        b = self._buttons()
        uikit.button(b["close"], t.LICENSES_CLOSE, self.font.font, "primary")
        uikit.button(b["up"], "▲", self.font.font, "normal" if self.scroll > 0 else "disabled")
        uikit.button(b["down"], "▼", self.font.font, "normal" if self.scroll < self.max_scroll else "disabled")
        px.clip(0, TOP, self.w * S - 8, BOTTOM - TOP)
        first = self.scroll // LINE_H
        for i in range(first, min(len(self.lines), first + (BOTTOM - TOP) // LINE_H + 2)):
            y = TOP + i * LINE_H - self.scroll
            line = self.lines[i]
            col = C["gold"] if line.startswith(("Pyxel ", "THE SAUNA")) else C["text"]
            px.text(LEFT, y, line, col, self.small)
        px.clip()
        if self.max_scroll:  # 位置の目安
            bar_h = max(12, (BOTTOM - TOP) * (BOTTOM - TOP) // (len(self.lines) * LINE_H))
            bar_y = TOP + (BOTTOM - TOP - bar_h) * self.scroll // self.max_scroll
            px.rect(self.w * S - 5, bar_y, 3, bar_h, C["muted"])
