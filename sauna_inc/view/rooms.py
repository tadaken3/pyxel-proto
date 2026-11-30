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


def _benches(x, y, w, level):
    bench_w = w - 15
    for by in (y + 2, y + 14, y + 26)[:2 if level == 1 else 3]:
        pyxel.rect(x + 1, by, bench_w, 10, c.ORANGE)
        pyxel.line(x + 1, by, x + bench_w, by, c.YELLOW)
        pyxel.line(x + 1, by + 10, x + bench_w, by + 10, c.PURPLE)


def _steam(x, y, frame, n=4):
    for i in range(n):
        t = (frame // 6 + i * 5) % 20
        pyxel.pset(x + (i * 3 + t // 5) % 6, y - t, c.PEACH if t < 12 else c.GRAY)


def sauna(x, y, w, h, frame, level):
    _frame(x, y, w, h, c.BROWN)
    for ly in range(y + 27, y + h - 1, 4):  # 床板
        pyxel.line(x + 1, ly, x + w - 2, ly, c.PURPLE)
    _benches(x, y, w, level)
    pyxel.rect(x + w - 13, y + 1, 12, h - 2, c.PURPLE)  # ストーブのある壁ぎわ
    sprites.draw("stove", x + w - 11, y + h - 11)
    _steam(x + w - 9, y + h - 14, frame)


def loyly(x, y, w, h, frame, level):
    _frame(x, y, w, h, c.PURPLE)
    _benches(x, y, w, level)
    pyxel.rect(x + w - 13, y + 1, 12, h - 2, c.BROWN)
    sprites.draw("stove", x + w - 11, y + h - 11)
    pyxel.rect(x + w - 10, y + h - 13, 6, 2, c.RED)  # 赤く焼けたサウナストーン
    sprites.draw("staff", x + w - 11, y + 8)           # 熱波師
    _steam(x + w - 9, y + h - 16, frame, 8)
    _steam(x + w - 12, y + h - 10, frame + 9, 6)


def _pool(x, y, w, h, frame, rim, joint, water_col, edge):
    _frame(x, y, w, h, rim)
    for i in range(x + 4, x + w - 1, 4):  # ふちの目地
        pyxel.line(i, y + 1, i, y + h - 2, joint)
    for i in range(y + 4, y + h - 1, 4):
        pyxel.line(x + 1, i, x + w - 2, i, joint)
    pyxel.rect(x + 5, y + 5, w - 10, h - 10, water_col)
    pyxel.rectb(x + 5, y + 5, w - 10, h - 10, edge)


def _ripples(x, y, w, h, frame, col_a, col_b, n=5):
    for i in range(n):
        t = (frame // 10 + i * 3) % 8
        wx = x + 9 + (i * 17) % (w - 26) + t % 3
        wy = y + 9 + (i * 11) % (h - 20)
        pyxel.line(wx, wy, wx + 5, wy, col_a if (t + i) % 4 == 0 else col_b)


def water(x, y, w, h, frame, level):
    _pool(x, y, w, h, frame, c.LBLUE, c.WHITE, c.CYAN, c.DBLUE)
    _ripples(x, y, w, h, frame, c.WHITE, c.LBLUE)
    pyxel.line(x + w - 9, y + 3, x + w - 9, y + 8, c.GRAY)  # 手すり
    pyxel.line(x + w - 12, y + 3, x + w - 9, y + 3, c.GRAY)


def bath(x, y, w, h, frame, level):
    _pool(x, y, w, h, frame, c.GRAY, c.WHITE, c.LBLUE, c.CYAN)
    _ripples(x, y, w, h, frame, c.WHITE, c.CYAN, 3)
    for i in range(4):  # 湯気
        _steam(x + 12 + i * 11, y + 14 + (i % 2) * 8, frame + i * 7, 2)
    sprites.draw("bucket", x + 1, y + h - 9)


def open_bath(x, y, w, h, frame, level):
    _frame(x, y, w, h, c.TEAL)
    pyxel.rect(x + 4, y + 4, w - 8, h - 8, c.BROWN)  # 岩のふち
    for i in range(10):
        px = x + 4 + (i * 13) % (w - 10)
        py = y + (3 if i % 2 else h - 6)
        pyxel.rect(px, py, 4, 3, c.GRAY)
    pyxel.rect(x + 6, y + 6, w - 12, h - 12, c.LBLUE)
    _ripples(x, y, w, h, frame, c.WHITE, c.CYAN, 3)
    sprites.draw("plant", x + w - 9, y + 1)
    _steam(x + 20, y + 16, frame, 3)


def soda(x, y, w, h, frame, level):
    _pool(x, y, w, h, frame, c.WHITE, c.LBLUE, c.LIME, c.TEAL)
    for i in range(12):  # 炭酸の泡
        t = (frame // 4 + i * 7) % 24
        pyxel.pset(x + 8 + (i * 19) % (w - 16), y + h - 8 - t, c.WHITE)


def jet(x, y, w, h, frame, level):
    _pool(x, y, w, h, frame, c.DBLUE, c.NAVY, c.CYAN, c.LBLUE)
    for i in range(3):  # 噴き出す泡
        jx = x + 12 + i * 16
        for k in range(5):
            t = (frame // 3 + k * 4 + i * 5) % 20
            pyxel.pset(jx + (k * 5 + t) % 5 - 2, y + h - 8 - t, c.WHITE)
        pyxel.rect(jx - 1, y + h - 7, 3, 2, c.GRAY)


def rest(x, y, w, h, frame, level):
    _frame(x, y, w, h, c.ORANGE)
    for ly in range(y + 6, y + h - 1, 6):  # ウッドデッキ
        pyxel.line(x + 1, ly, x + w - 2, ly, c.BROWN)
    for row in range(level):  # ととのいイス
        for i in range(3):
            cx, cy = x + 8 + i * 16, y + 9 + row * 13
            pyxel.rect(cx, cy, 11, 4, c.WHITE)
            pyxel.rect(cx, cy, 3, 4, c.GRAY)
            pyxel.line(cx, cy + 4, cx + 10, cy + 4, c.BROWN)
    sprites.draw("plant", x + 1, y + h - 9)


def reception(x, y, w, h, frame, level):
    _frame(x, y, w, h, c.PEACH)
    for i in range(3):  # ロッカー
        lx = x + 3 + i * 6
        pyxel.rect(lx, y + 4, 5, 9, c.DBLUE)
        pyxel.pset(lx + 3, y + 8, c.LBLUE)
    for i in range(level - 1):  # 券売機
        pyxel.rect(x + 3 + i * 8, y + 17, 6, 9, c.GRAY)
        pyxel.rect(x + 4 + i * 8, y + 18, 4, 3, c.LIME)
    sprites.draw("staff", x + w - 18, y + 14)
    pyxel.rect(x + w - 28, y + 21, 24, 5, c.BROWN)  # カウンター
    pyxel.line(x + w - 28, y + 21, x + w - 5, y + 21, c.ORANGE)
    sprites.draw("plant", x + 3, y + h - 10)


def lounge(x, y, w, h, frame, level):
    _frame(x, y, w, h, c.DBLUE)
    pyxel.rect(x + 3, y + 3, 30, 8, c.BROWN)  # マンガ棚
    for i in range(14):
        pyxel.line(x + 4 + i * 2, y + 4, x + 4 + i * 2, y + 9, (c.RED, c.YELLOW, c.LIME, c.PINK)[i % 4])
    pyxel.rect(x + w - 20, y + 3, 16, 9, c.NAVY)  # TV
    pyxel.rect(x + w - 19, y + 4, 14, 7, c.LBLUE if (frame // 20) % 2 else c.CYAN)
    for row in range(2 if level > 1 else 1):  # ソファ
        n = (4, 2, 4)[level - 1] if row else 4
        for i in range(n):
            pyxel.rect(x + 5 + i * 13, y + 33 - row * 11, 10, 4, c.PINK)


def restaurant(x, y, w, h, frame, level):
    _frame(x, y, w, h, c.WHITE)
    for ty in range(y + 1, y + h - 1, 6):  # 市松の床
        for tx in range(x + 1, x + w - 1, 6):
            if ((tx - x) // 6 + (ty - y) // 6) % 2:
                pyxel.rect(tx, ty, min(6, x + w - 1 - tx), min(6, y + h - 1 - ty), c.PEACH)
    from sim.facilities import spots
    for sx, sy in spots("restaurant", level):  # 席のとなりにテーブル
        pyxel.rect(x + sx + 8, y + sy + 2, 7, 6, c.BROWN)
        pyxel.rect(x + sx + 10, y + sy + 3, 3, 3, c.ORANGE)


def shop(x, y, w, h, frame, level):
    _frame(x, y, w, h, c.PEACH)
    for row in range(2):  # 商品棚
        pyxel.rect(x + 3, y + 3 + row * 8, 34 + level * 4, 6, c.BROWN)
        for i in range(8 + level):
            pyxel.rect(x + 4 + i * 4, y + 4 + row * 8, 3, 4, (c.RED, c.CYAN, c.YELLOW, c.LIME, c.WHITE)[(i + row) % 5])
    sprites.draw("staff", x + w - 11, y + 22)
    pyxel.rect(x + w - 14, y + 30, 13, 4, c.BROWN)  # レジ


DRAWERS = {name: globals()[name] for name in (
    "reception", "sauna", "loyly", "water", "rest", "bath", "open_bath",
    "soda", "jet", "lounge", "restaurant", "shop")}
