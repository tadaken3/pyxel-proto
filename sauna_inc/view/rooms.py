"""施設 1 区画ぶんの絵。図形と小さなスプライトで描く。"""

import pyxel

import const as c
from view import sprites


def _frame(x, y, w, h, floor):
    pyxel.rect(x, y, w, h, c.NAVY)
    pyxel.rect(x + 1, y + 1, w - 2, h - 2, floor)


def empty(x, y, w, h, seed):
    for i in range(0, w, 4):  # 点線の枠
        pyxel.rect(x + i, y, 2, 1, c.LIME)
        pyxel.rect(x + i, y + h - 1, 2, 1, c.LIME)
    for i in range(0, h, 4):
        pyxel.rect(x, y + i, 1, 2, c.LIME)
        pyxel.rect(x + w - 1, y + i, 1, 2, c.LIME)
    for i in range(6):  # 芝のまだら（区画ごとに固定）
        px = x + 4 + (seed * 37 + i * 23) % (w - 8)
        py = y + 4 + (seed * 53 + i * 31) % (h - 8)
        pyxel.pset(px, py, c.LIME if i % 2 else c.NAVY)


def sauna(x, y, w, h, frame):
    _frame(x, y, w, h, c.BROWN)
    for ly in range(y + 27, y + h - 1, 4):  # 床板
        pyxel.line(x + 1, ly, x + w - 2, ly, c.PURPLE)
    bench_w = w - 15
    for by in (y + 2, y + 14):  # 2 段のベンチ
        pyxel.rect(x + 1, by, bench_w, 10, c.ORANGE)
        pyxel.line(x + 1, by, x + bench_w, by, c.YELLOW)
        pyxel.line(x + 1, by + 10, x + bench_w, by + 10, c.PURPLE)
    pyxel.rect(x + w - 13, y + 1, 12, h - 2, c.PURPLE)  # ストーブのある壁ぎわ
    sprites.draw("stove", x + w - 11, y + h - 11)
    for i in range(4):  # 湯気
        t = (frame // 6 + i * 5) % 20
        pyxel.pset(x + w - 9 + (i * 3 + t // 5) % 6, y + h - 14 - t, c.PEACH if t < 12 else c.GRAY)


def water(x, y, w, h, frame):
    _frame(x, y, w, h, c.LBLUE)
    for i in range(x + 4, x + w - 1, 4):  # ふちのタイル目地
        pyxel.line(i, y + 1, i, y + h - 2, c.WHITE)
    for i in range(y + 4, y + h - 1, 4):
        pyxel.line(x + 1, i, x + w - 2, i, c.WHITE)
    pyxel.rect(x + 5, y + 5, w - 10, h - 10, c.CYAN)
    pyxel.rectb(x + 5, y + 5, w - 10, h - 10, c.DBLUE)
    for i in range(5):  # 水面のゆらぎ
        t = (frame // 10 + i * 3) % 8
        wx = x + 9 + (i * 17) % (w - 26) + t % 3
        wy = y + 9 + (i * 11) % (h - 20)
        pyxel.line(wx, wy, wx + 5, wy, c.WHITE if (t + i) % 4 == 0 else c.LBLUE)
    pyxel.line(x + w - 9, y + 3, x + w - 9, y + 8, c.GRAY)  # 手すり
    pyxel.line(x + w - 12, y + 3, x + w - 9, y + 3, c.GRAY)


def rest(x, y, w, h, frame):
    _frame(x, y, w, h, c.ORANGE)
    for ly in range(y + 6, y + h - 1, 6):  # ウッドデッキ
        pyxel.line(x + 1, ly, x + w - 2, ly, c.BROWN)
    for i in range(3):  # ととのいイス
        cx = x + 8 + i * 16
        pyxel.rect(cx, y + 9, 11, 4, c.WHITE)
        pyxel.rect(cx, y + 9, 3, 4, c.GRAY)
        pyxel.line(cx, y + 13, cx + 10, y + 13, c.BROWN)
    sprites.draw("plant", x + 2, y + 1)
    sprites.draw("plant", x + w - 10, y + h - 10)


def reception(x, y, w, h, frame):
    _frame(x, y, w, h, c.PEACH)
    for i in range(3):  # ロッカー
        lx = x + 4 + i * 7
        pyxel.rect(lx, y + 4, 6, 9, c.DBLUE)
        pyxel.pset(lx + 4, y + 8, c.LBLUE)
    sprites.draw("staff", x + w - 18, y + 14)
    pyxel.rect(x + w - 28, y + 21, 24, 5, c.BROWN)  # カウンター
    pyxel.line(x + w - 28, y + 21, x + w - 5, y + 21, c.ORANGE)
    sprites.draw("plant", x + 3, y + h - 10)


DRAWERS = {"sauna": sauna, "water": water, "rest": rest, "reception": reception}
