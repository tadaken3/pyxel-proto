"""メイン画面: 敷地・施設・HUD・操作バーの描画と、タップの処理。"""

import pyxel

import const as c
import text_ja as t
from view import rooms, sprites
from view.layout import Layout, hit
from view.focus import Focus
from view.manage import Manage
from view.panel import Panel


class MainView:
    def __init__(self, game, screen_w, font):
        self.game = game
        self.font = font
        self.lay = Layout(screen_w)
        self.selected = None      # 選択中の区画番号
        self.speed_index = 0
        self.message = None       # 操作バーに一時的に出す文
        self.message_until = 0
        self.popups = []          # [x, y, 文, 色, 残りフレーム]
        self.panel = Panel(game, self.lay, font, self.flash)
        self.manage = Manage(game, self.lay, font, self.flash)
        self.focus = Focus(game, self.lay, font)

    @property
    def speed(self):
        """1 フレームに進めるティック数。パネルを開いている間は止まる。"""
        return 0 if self.panel.is_open or self.manage.is_open else c.SPEEDS[self.speed_index]

    # --- 入力 ---------------------------------------------------------
    def tap(self, px, py):
        lay = self.lay
        if self.manage.is_open:
            return self.manage.tap(px, py)
        if self.panel.tap(px, py):
            return
        if hit(lay.btn_speed, px, py):
            self.speed_index = (self.speed_index + 1) % len(c.SPEEDS)
        elif hit(lay.btn_manage, px, py):
            self._close_panels()
            self.manage.open()
        elif hit(lay.btn_event, px, py):
            self.flash(t.MSG_NOT_YET)
        elif not self.panel.is_open and self.focus.pick(px, py):
            self.selected = None
        else:
            self.focus.close()
            self.selected = lay.lot_at(px, py)  # 区画の外なら選択解除
            if self.selected is None:
                self.panel.close()
            else:
                self.panel.open(self.selected)

    def _close_panels(self):
        self.selected = None
        self.panel.close()
        self.focus.close()

    def flash(self, text, frames=45):
        self.message = text
        self.message_until = pyxel.frame_count + frames

    def on_events(self, events):
        """sim で起きたこと（支払い・ととのった）を画面の演出にする。"""
        for kind, x, y, amount in events:
            if kind == "pay":
                # 受付の金額表示は 1 つだけ。速度を上げても重なって読めなくならないように
                self.popups = [p for p in self.popups if p[3] != c.YELLOW]
                self.popups.append([x - 8, y - 8, t.POP_PAY.format(amount=amount), c.YELLOW, 30])
            elif kind == "totonou":
                self.popups.append([x - 20, y - 12, t.POP_TOTONOU, c.WHITE, 60])
            elif kind == "business":
                self.flash(t.MSG_BUSINESS.format(name=t.BUSINESS[amount]), 90)
            elif kind == "quit":
                self.flash(t.MSG_QUIT.format(role=t.ROLES[amount]), 120)
            elif kind == "low_morale":
                self.flash(t.MSG_LOW_MORALE.format(role=t.ROLES[amount]), 120)

    # --- 描画 ---------------------------------------------------------
    def draw(self):
        if self.manage.is_open:
            showing = self.message and pyxel.frame_count < self.message_until
            return self.manage.draw(self.message if showing else None)
        pyxel.cls(c.TEAL)
        self._draw_ground()
        self._draw_corridor()
        for i, kind in enumerate(self.game.lots):
            x, y, w, h = self.lay.lot(i)
            if kind is None:
                rooms.empty(x, y, w, h, i)
            else:
                rooms.DRAWERS[kind](x, y, w, h, pyxel.frame_count, self.game.levels[i])
        self._draw_guests()
        self._draw_popups()
        if self.selected is not None:
            self._draw_selection(self.selected)
        self.panel.draw()
        self.focus.draw()
        self._draw_hud()
        self._draw_bar()

    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    def _draw_ground(self):
        w = self.lay.w
        for i in range(40):  # 芝のまだら
            px, py = (i * 71) % w, c.HUD_H + (i * 43) % (c.BAR_Y - c.HUD_H)
            pyxel.pset(px, py, c.LIME if i % 3 else c.NAVY)

    def _draw_corridor(self):
        right = self.lay.ox + c.CORE_W - c.LOT_X0  # 廊下は画面の左端（入口）から右端の区画まで
        y, h = c.CORRIDOR_Y, c.CORRIDOR_H
        pyxel.rect(0, y - 1, right, h + 2, c.NAVY)
        pyxel.rect(0, y, right - 1, h, c.PEACH)
        pyxel.rect(0, y + 3, 3, h - 6, c.RED)  # 入口のマット
        for i, kind in enumerate(self.game.lots):  # 施設と廊下をつなぐ出入口
            if kind is None:
                continue
            lx, ly, lw, lh = self.lay.lot(i)
            dx = lx + (lw - c.DOOR_W) // 2
            if ly < y:
                pyxel.rect(dx, ly + lh - 1, c.DOOR_W, y - (ly + lh) + 1, c.PEACH)
            else:
                pyxel.rect(dx, y + h, c.DOOR_W, ly - (y + h) + 1, c.PEACH)

    def _draw_guests(self):
        ox = self.lay.ox
        for cu in sorted(self.game.customers, key=lambda cu: cu.y):
            in_water = cu.state == "use" and cu.facility.group in ("water", "bath")
            sprites.draw_guest(ox + round(cu.x), round(cu.y), cu.look, in_water)

    def _draw_popups(self):
        ox = self.lay.ox
        for p in self.popups:
            x, y, text, col, left = p
            x, y = ox + round(x), round(y)
            pyxel.rect(x - 2, y, self.font.text_width(text) + 3, 12, c.NAVY)  # 読みやすいよう下地を敷く
            self._text(x, y + 1, text, col)
            p[1] -= 0.3
            p[4] = left - 1
        self.popups = [p for p in self.popups if p[4] > 0]

    def _draw_selection(self, index):
        x, y, w, h = self.lay.lot(index)
        col = c.WHITE if (pyxel.frame_count // 15) % 2 else c.YELLOW
        x0, y0, x1, y1, n = x - 2, y - 2, x + w + 1, y + h + 1, 5
        for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            pyxel.line(cx, cy, cx + sx * n, cy, col)  # 四隅のカッコ
            pyxel.line(cx, cy, cx, cy + sy * n, col)
        name = self._lot_text(index)[0]
        tw = self.font.text_width(name)
        bx, by = x + (w - tw) // 2 - 3, y + 3
        pyxel.rect(bx, by, tw + 6, 13, c.BLACK)
        pyxel.rectb(bx, by, tw + 6, 13, c.WHITE)
        self._text(bx + 3, by + 1, name, c.WHITE)

    def _lot_text(self, index):
        kind = self.game.lots[index]
        return t.EMPTY_LOT if kind is None else t.FACILITIES[kind]

    def _draw_hud(self):
        g, ox = self.game, self.lay.ox
        pyxel.rect(0, 0, self.lay.w, c.HUD_H, c.NAVY)
        self._text(ox + 3, 2, t.HUD_YEAR.format(year=g.year, season=t.SEASONS[g.season]), c.WHITE)
        self._text(ox + 68, 2, t.HUD_FUNDS.format(funds=g.funds), c.YELLOW)
        self._text(ox + 168, 2, t.HUD_GUESTS.format(guests=g.guests), c.WHITE)
        rating = t.HUD_RATING.format(rating=g.rating)
        self._text(ox + c.CORE_W - 3 - self.font.text_width(rating), 2, rating, c.YELLOW)

    def _button(self, rect, label, col=c.DBLUE):
        x, y, w, h = rect
        pyxel.rect(x, y + 1, w, h - 2, col)
        pyxel.line(x, y + 1, x + w - 1, y + 1, c.LBLUE)
        if label:
            self._text(x + (w - self.font.text_width(label)) // 2, y + 3, label, c.WHITE)

    def _draw_bar(self):
        lay = self.lay
        pyxel.rect(0, c.BAR_Y, lay.w, c.BAR_H, c.BLACK)
        self._button(lay.btn_manage, t.BTN_MANAGE)
        self._button(lay.btn_event, t.BTN_EVENT)

        x, y, w, h = lay.btn_speed
        if c.SPEEDS[self.speed_index] == 0:
            self._button(lay.btn_speed, None, c.PURPLE)
            pyxel.rect(x + 5, y + 5, 2, 7, c.WHITE)
            pyxel.rect(x + 9, y + 5, 2, 7, c.WHITE)
            self._text(x + 15, y + 3, t.BTN_PAUSED, c.WHITE)
        else:
            self._button(lay.btn_speed, None)
            pyxel.tri(x + 7, y + 4, x + 7, y + 12, x + 13, y + 8, c.WHITE)
            self._text(x + 19, y + 3, f"×{c.SPEEDS[self.speed_index]}", c.WHITE)

        mx, my, mw, _ = lay.msg_area
        if self.message and pyxel.frame_count < self.message_until:
            text, col = self.message, c.PINK
        elif self.panel.is_open:
            text, col = self.panel.description(), c.WHITE
        else:
            text, col = t.BUSINESS[self.game.business], c.LIME
        self._text(mx + (mw - self.font.text_width(text)) // 2, my + 3, text, col)
