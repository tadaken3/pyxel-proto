"""客フォーカス: 客をタップすると、その人の行き先・満足度・不満が見える。時間は止めない。"""

import pyxel

import const as c
import text_ja as t

PANEL_H = 50
TAP_RADIUS = 12


class Focus:
    def __init__(self, game, lay, font):
        self.game, self.lay, self.font = game, lay, font
        self.customer = None

    @property
    def is_open(self):
        if self.customer is not None and self.customer.done:
            self.customer = None  # 店を出たら閉じる
        return self.customer is not None

    def close(self):
        self.customer = None

    def pick(self, px, py, floor):
        """廊下にいる客のうち、タップに近い人をえらぶ。えらべたら True。"""
        ox, best, best_d = self.lay.ox, None, TAP_RADIUS ** 2 + 1
        for cu in self.game.customers:
            if cu.floor != floor or (cu.lot is not None and not cu.path):
                continue  # 施設の中の客はえらばない（区画のタップを優先）
            d = (ox + cu.x + 4 - px) ** 2 + (cu.y + 4 - py) ** 2
            if d < best_d:
                best, best_d = cu, d
        if best is None or not (c.CORRIDOR_Y - 4 <= py < c.CORRIDOR_Y + c.CORRIDOR_H + 4):
            return False
        self.customer = best
        return True

    def rect(self):
        top_half = self.customer.y < c.CORRIDOR_Y + c.CORRIDOR_H // 2
        y = c.BAR_Y - PANEL_H if top_half else c.HUD_H
        return self.lay.ox, y, c.CORE_W, PANEL_H

    def _step_name(self, step):
        return t.STEP_NAMES.get(step) or t.FACILITIES[step][0]

    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    def _bar(self, x, y, value, col):
        pyxel.rect(x, y, 100, 7, c.NAVY)
        pyxel.rect(x, y, round(max(0, min(100, value))), 7, col)

    def draw(self, floor):
        if not self.is_open:
            return
        cu, ox = self.customer, self.lay.ox
        if cu.floor == floor:  # えらんだ客に目印（別の階にいるときは出さない）
            mx, my = ox + round(cu.x), round(cu.y)
            col = c.WHITE if (pyxel.frame_count // 8) % 2 else c.YELLOW
            pyxel.tri(mx + 1, my - 7, mx + 6, my - 7, mx + 3, my - 3, col)

        x, y, w, h = self.rect()
        pyxel.rect(x, y, w, h, c.BLACK)
        pyxel.rectb(x, y, w, h, c.LBLUE)
        self._text(x + 6, y + 3, f"{t.CUSTOMER_TYPES[cu.ctype]}（{t.SKILLS[cu.skill]}）", c.YELLOW)
        if cu.state == "leave" or cu.step >= len(cu.steps):
            self._text(x + 6, y + 14, t.FOCUS_LEAVING, c.WHITE)
        else:
            rest = cu.steps[cu.step + 1:]
            nxt = self._step_name(rest[0]) if rest else t.FOCUS_END
            self._text(x + 6, y + 14, t.FOCUS_NOW.format(now=self._step_name(cu.kind)), c.WHITE)
            self._text(x + 110, y + 14, t.FOCUS_NEXT.format(next=nxt), c.LBLUE)
        label = t.FOCUS_TOTONOI if cu.ctype == "sauner" else t.FOCUS_SATISFACTION
        self._text(x + 6, y + 25, label, c.WHITE)
        self._bar(x + 62, y + 27, cu.satisfaction, c.YELLOW if cu.satisfaction >= 100 else c.LIME)
        self._text(x + 168, y + 25, f"{min(100, round(cu.satisfaction))}%", c.WHITE)
        self._text(x + 6, y + 36, t.FOCUS_UNHAPPY, c.WHITE)
        self._bar(x + 62, y + 38, cu.unhappy / c.UNHAPPY_LIMIT * 100, c.RED)
