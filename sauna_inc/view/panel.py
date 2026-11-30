"""区画をえらんだときに出るパネル: 建てる / 増設する / とりこわす。

カードは「1 回目のタップでえらぶ → もう一度タップで確定」。触っただけではお金は減らない。
"""

from view import gfx as pyxel

import const as c
import text_ja as t
from sim import facilities as fa
from view import uikit
from view.layout import hit

PANEL_H = 50
CARD_W, CARD_H, CARD_GAP = 72, 38, 2
ARROW_W = 16
PER_PAGE = 3


class Panel:
    def __init__(self, game, lay, font, flash):
        self.game, self.lay, self.font, self.flash = game, lay, font, flash
        self.lot = None
        self.page = 0
        self.armed = None  # 1 回目のタップでえらんだカード

    @property
    def is_open(self):
        return self.lot is not None

    def open(self, lot):
        self.lot, self.page, self.armed = lot, 0, None

    def close(self):
        self.lot = self.armed = None

    # --- カードの中身 -------------------------------------------------
    def _cards(self):
        """(種類, 引数) の一覧。種類は build / info / upgrade / demolish。"""
        kind = self.game.lots[self.lot]
        if kind is None:
            return [("build", k) for k in fa.BUILDABLE]
        return [("info", kind), ("upgrade", kind), ("demolish", kind)]

    def _cost(self, card):
        action, kind = card
        if action == "build":
            return self.game.build_cost(kind)
        if action == "upgrade":
            return self.game.upgrade_cost(self.lot)
        return 0

    def description(self):
        """操作バーに出す一言。"""
        card = self.armed
        if card and card[0] in ("build", "info"):
            return t.FACILITIES[card[1]][1]
        kind = self.game.lots[self.lot]
        return (t.FACILITIES[kind] if kind else t.EMPTY_LOT)[1]

    # --- 位置 ---------------------------------------------------------
    def rect(self):
        top_row = self.lot % c.LOTS_PER_FLOOR < c.LOT_COLS  # えらんだ区画が隠れない側に出す
        y = c.BAR_Y - PANEL_H if top_row else c.HUD_H
        return self.lay.ox, y, c.CORE_W, PANEL_H

    def _card_rect(self, slot):
        x, y, _, _ = self.rect()
        return x + ARROW_W + 3 + slot * (CARD_W + CARD_GAP), y + 6, CARD_W, CARD_H

    def _arrows(self):
        x, y, w, h = self.rect()
        return (x, y, ARROW_W + 2, h), (x + w - ARROW_W - 2, y, ARROW_W + 2, h)

    def _pages(self):
        return (len(self._cards()) + PER_PAGE - 1) // PER_PAGE

    # --- 入力 ---------------------------------------------------------
    def tap(self, px, py):
        """パネルの中のタップなら処理して True を返す。"""
        if not self.is_open or not hit(self.rect(), px, py):
            return False
        left, right = self._arrows()
        pages = self._pages()
        if pages > 1 and (hit(left, px, py) or hit(right, px, py)):
            self.page = (self.page + (1 if hit(right, px, py) else -1)) % pages
            self.armed = None
            return True
        cards = self._cards()[self.page * PER_PAGE:(self.page + 1) * PER_PAGE]
        for slot, card in enumerate(cards):
            if hit(self._card_rect(slot), px, py):
                self._tap_card(card)
                break
        else:
            self.armed = None
        return True

    def _tap_card(self, card):
        action, kind = card
        game, name = self.game, t.FACILITIES[kind][0]
        if action == "info":
            self.armed = card
            return
        cost = self._cost(card)
        if action == "upgrade" and cost is None:
            return
        if action == "demolish" and self.lot == c.RECEPTION_LOT:
            return self.flash(t.MSG_CANNOT_DEMOLISH)
        if action != "demolish" and cost > game.funds:  # とりこわしは無料。赤字でもできる
            self.armed = None
            return self.flash(t.MSG_NO_FUNDS)
        if self.armed != card:  # 1 回目: えらぶだけ
            self.armed = card
            return
        self.armed = None
        if action == "build" and game.build(self.lot, kind):
            self.page = 0
            self.flash(t.MSG_BUILT.format(name=name))
        elif action == "upgrade" and game.upgrade(self.lot):
            self.flash(t.MSG_UPGRADED.format(name=t.FACILITIES[kind][2]))
        elif action == "demolish" and game.demolish(self.lot):
            self.page = 0
            self.flash(t.MSG_DEMOLISHED)

    # --- 描画 ---------------------------------------------------------
    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    def draw(self):
        if not self.is_open:
            return
        x, y, w, h = self.rect()
        uikit.panel((x + 1, y, w - 2, h))
        pages = self._pages()
        if pages > 1:
            cy = y + h // 2
            pyxel.tri(x + 12, cy - 6, x + 12, cy + 6, x + 5, cy, c.LBLUE)
            pyxel.tri(x + w - 13, cy - 6, x + w - 13, cy + 6, x + w - 6, cy, c.LBLUE)
            for i in range(pages):  # いま何ページ目か
                pyxel.circ(x + w // 2 - pages * 3 + i * 6, y + 3, 1, c.WHITE if i == self.page else c.NAVY)
        cards = self._cards()[self.page * PER_PAGE:(self.page + 1) * PER_PAGE]
        for slot, card in enumerate(cards):
            self._draw_card(self._card_rect(slot), card)

    def _draw_card(self, rect, card):
        x, y, w, h = rect
        action, kind = card
        game = self.game
        name, _, up_name = t.FACILITIES[kind]
        cost = self._cost(card)
        armed = self.armed == card
        level = game.levels[self.lot]

        if action == "build":
            lines = [name, t.CARD_PRICE.format(cost=cost), t.CARD_CAPACITY.format(n=len(fa.spots(kind, 1)))]
        elif action == "info":
            lines = [name, t.CARD_LEVEL.format(level=level, n=len(fa.spots(kind, level))), ""]
        elif action == "upgrade":
            if cost is None:
                lines = [up_name, t.CARD_MAX, ""]
            else:
                lines = [up_name, t.CARD_PRICE.format(cost=cost),
                         t.CARD_CAPACITY.format(n=len(fa.spots(kind, level + 1)))]
        else:
            lines = [t.CARD_DEMOLISH, t.CARD_NO_REFUND, ""]

        enabled = action == "info" or (cost is not None and cost <= game.funds)
        if action == "demolish":
            enabled = self.lot != c.RECEPTION_LOT
        if armed and action != "info":
            lines[2] = t.CARD_CONFIRM
        style = "armed" if armed and action != "info" else ("normal" if enabled else "disabled")
        if action == "info":
            style = "tab"
        uikit.button(rect, "", self.font.font, style)
        icon = "demolish" if action == "demolish" else uikit.facility_icon(kind)
        cols = (c.WHITE, c.YELLOW, c.YELLOW if armed else c.LBLUE) if enabled else (c.GRAY,) * 3
        for i, line in enumerate(lines):
            tw = self.font.text_width(line) + (8 if i == 0 else 0)
            lx = x + max(1, (w - tw) // 2)
            if i == 0:
                uikit.icon(icon, lx * c.UI_SCALE - 2, (y + 3) * c.UI_SCALE + 3)
                lx += 8
            self._text(lx, y + 3 + i * 11, line, cols[i])
