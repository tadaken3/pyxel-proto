"""客フォーカス: 客をタップすると、その人の人物像・行き先・満足度・不満・いま思っていることが見える。時間は止めない。"""

import pyxel as px

from view import gfx as pyxel

import const as c
import text_ja as t
from view import iso as isov
from sim import persona
from view import uikit
from view.palette import C

PANEL_H = 61
FACE_W, FACE_H, FACE_ZOOM = 14, 23, 3  # 右はしの姿: この大きさで描いてから、3 倍にのばす
BAR_W = 56


class Focus:
    def __init__(self, game, lay, font):
        self.game, self.lay, self.font = game, lay, font
        self.customer = None
        self.face = None  # 姿をのばす前の絵
        self.force_top = None  # 研修が決める、カードを上に出すか（おまかせなら None）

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
        if self.force_top is not None:  # 研修: 見せたい部屋をかくさない側に
            top_half = not self.force_top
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
        uikit.bar((x, y, BAR_W, 7), value / 100, col)

    def _draw_face(self, x, y, w, h):
        """その客の姿を大きく。小さく描いたものを写し取って、のばして置く。"""
        cu, S = self.customer, c.UI_SCALE
        X, Y = x * S, y * S
        px.rect(X, Y, w * S, h * S, C["ui1"])
        isov.person(X + FACE_W // 2, Y + FACE_H - 1, cu.look, "stand", cu.skill == 2,
                    clothed=not getattr(cu, "changed", True), kind=cu.ctype, mood=isov.customer_mood(cu))
        self.face = self.face or px.Image(FACE_W, FACE_H)
        self.face.blt(0, 0, px.screen, X, Y, FACE_W, FACE_H)
        px.rect(X, Y, w * S, h * S, C["ui1"])
        px.blt(X + (w * S - FACE_W) // 2, Y + (h * S - FACE_H) // 2, self.face, 0, 0, FACE_W, FACE_H, scale=FACE_ZOOM)

    def _who(self):
        """人物像の 1 行（職業・年・通い方と、好みの温度）。"""
        cu = self.customer
        jobs = t.PERSONA_CHILD if persona.is_child(cu) else t.PERSONA_JOBS[cu.ctype]
        who = t.PERSONA.format(job=jobs[persona.job(cu)], age=persona.age(cu), visits=t.PERSONA_VISITS[persona.visits(cu)])
        likes = persona.likes(cu)
        return who, t.PERSONA_LIKES[len(likes)].format(*likes)

    def draw(self):
        if not self.is_open:
            return
        cu = self.customer  # 客の頭の上の目印はメイン画面が描く
        x, y, w, h = self.rect()
        uikit.panel((x + 1, y, w - 2, h))
        self._draw_face(x + w - 34, y + 5, 28, h - 10)
        head = f"{t.CUSTOMER_TYPES[cu.ctype]}（{t.SKILLS[cu.skill]}）"
        self._text(x + 6, y + 3, head, c.YELLOW)
        if getattr(cu, "repeat", False):
            self._text(x + 10 + self.font.text_width(head), y + 3, t.FOCUS_REPEAT, c.LIME)
        rb = self.room_button()
        if rb:  # 客の下にかくれた部屋を、ここから開ける
            uikit.button(rb, t.FOCUS_ROOM.format(name=t.FACILITIES[cu.lot.kind][0]), self.font.font, "normal")
        who, likes = self._who()
        self._text(x + 6, y + 14, who, c.WHITE)
        self._text(x + 12 + self.font.text_width(who), y + 14, likes, c.LBLUE)
        leaving = cu.state == "leave" or cu.step >= len(cu.steps)
        rest = [] if leaving else cu.steps[cu.step + 1:]
        nxt = self._step_name(rest[0]) if rest else t.FOCUS_END
        if leaving:
            self._text(x + 6, y + 25, t.FOCUS_LEAVING, c.WHITE)
        else:
            fmt = {"use": t.FOCUS_NOW, "wait": t.FOCUS_WAITING}.get(cu.state, t.FOCUS_GOING)  # 使っている / 待っている / 向かっている
            self._text(x + 6, y + 25, fmt.format(now=self._step_name(cu.kind)), c.WHITE)
            self._text(x + 110, y + 25, t.FOCUS_NEXT.format(next=nxt), c.LBLUE)
        # 2 本のバー: いやし（良かったこと）と イライラ（嫌だったこと）。帰るときの★は、この 2 本で決まる
        self._text(x + 6, y + 36, t.FOCUS_GOOD, c.WHITE)
        bx = x + 34
        self._bar(bx, y + 38, cu.satisfaction, "gold" if cu.satisfaction >= c.TOTONOU_AT else "lime")
        if cu.ctype == "sauner":  # ここまで来たら「ととのった」の線
            mark = bx + c.TOTONOU_AT * BAR_W // 100
            pyxel.line(mark, y + 37, mark, y + 45, c.YELLOW)
        self._text(bx + BAR_W + 4, y + 36, f"{min(100, round(cu.satisfaction))}%", c.WHITE)
        self._text(x + 118, y + 36, t.FOCUS_UNHAPPY, c.WHITE)
        self._bar(x + 152, y + 38, cu.unhappy / c.UNHAPPY_LIMIT * 100, "red")
        think = t.THOUGHTS[persona.thought(cu, self.game)].format(next=nxt if leaving else self._step_name(cu.kind))
        self._text(x + 6, y + 48, t.FOCUS_THOUGHT.format(text=think), c.PINK)
