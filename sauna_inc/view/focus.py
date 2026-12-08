"""客フォーカス: 客をタップすると、その人の行き先・満足度・不満が見える。時間は止めない。"""

from view import gfx as pyxel

import const as c
import text_ja as t
from view import iso as isov
from view import uikit

PANEL_H = 50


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

    def select(self, customer):
        """えらんだ客を見る（どの客をえらぶかはメイン画面が決める）。"""
        self.customer = customer

    def rect(self):
        top_half = self.customer.y < c.CORRIDOR_Y + c.CORRIDOR_H // 2
        y = c.BAR_Y - PANEL_H if top_half else c.HUD_H
        return self.lay.ox, y, c.CORE_W, PANEL_H

    def room_button(self):
        """「（その人のいる部屋）をひらく」ボタン。廊下にいる人なら None。"""
        cu = self.customer
        if cu is None or cu.lot is None or self.game.room(cu.lot.id) is None:
            return None
        x, y, w, _ = self.rect()
        return x + w - 132, y + 2, 94, 12

    def _step_name(self, step):
        return t.STEP_NAMES.get(step) or t.FACILITIES[step][0]

    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    def _bar(self, x, y, value, col):
        uikit.bar((x, y, 100, 7), value / 100, col)

    def draw(self):
        if not self.is_open:
            return
        cu = self.customer  # 客の頭の上の目印はメイン画面が描く
        x, y, w, h = self.rect()
        uikit.panel((x + 1, y, w - 2, h))
        S = c.UI_SCALE  # 右はしに、その客の姿
        pyxel.rect(x + w - 34, y + 6, 28, h - 12, c.NAVY)
        isov.person((x + w - 20) * S, (y + h - 9) * S, cu.look, "stand", cu.skill == 2,
                    clothed=not getattr(cu, "changed", True), kind=cu.ctype, mood=isov.customer_mood(cu))
        self._text(x + 6, y + 3, f"{t.CUSTOMER_TYPES[cu.ctype]}（{t.SKILLS[cu.skill]}）", c.YELLOW)
        if cu.state == "leave" or cu.step >= len(cu.steps):
            self._text(x + 6, y + 14, t.FOCUS_LEAVING, c.WHITE)
        else:
            rest = cu.steps[cu.step + 1:]
            nxt = self._step_name(rest[0]) if rest else t.FOCUS_END
            self._text(x + 6, y + 14, t.FOCUS_NOW.format(now=self._step_name(cu.kind)), c.WHITE)
            self._text(x + 110, y + 14, t.FOCUS_NEXT.format(next=nxt), c.LBLUE)
        rb = self.room_button()
        if rb:  # 客の下にかくれた部屋を、ここから開ける
            uikit.button(rb, t.FOCUS_ROOM.format(name=t.FACILITIES[cu.lot.kind][0]), self.font.font, "normal")
        label = t.FOCUS_TOTONOI if cu.ctype == "sauner" else t.FOCUS_SATISFACTION
        self._text(x + 6, y + 25, label, c.WHITE)
        self._bar(x + 62, y + 27, cu.satisfaction, "gold" if cu.satisfaction >= c.TOTONOU_AT else "lime")
        if cu.ctype == "sauner":  # ここまで来たら「ととのった」の線
            pyxel.line(x + 62 + c.TOTONOU_AT, y + 26, x + 62 + c.TOTONOU_AT, y + 34, c.YELLOW)
        self._text(x + 168, y + 25, f"{min(100, round(cu.satisfaction))}%", c.WHITE)
        self._text(x + 6, y + 36, t.FOCUS_UNHAPPY, c.WHITE)
        self._bar(x + 62, y + 38, cu.unhappy / c.UNHAPPY_LIMIT * 100, "red")
