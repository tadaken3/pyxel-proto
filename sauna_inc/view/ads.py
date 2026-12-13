"""宣伝メニュー（操作バーの「宣伝」）: 熱波師イベントと、チラシ・地域情報誌・SNS 広告・求人広告・テレビ CM。部品の座標で描く。

行をタップすると選び、もう一度タップで決める。効き目（来店がおよそ何 % ふえるか）はステージの集客の経路で変わる。
"""

import const as c
import text_ja as t
from view import gfx as ui
from view import uikit
from view.layout import hit

ROW_H = 16    # 6 行ぶん。行のあいだは 1px（押せる高さは 16px のまま）
NAME_W = 66   # 名前の欄の幅（この右に効き目の文）
ROWS = ("event",) + c.ADS_ORDER


class AdsMenu:
    def __init__(self, game, lay, font, flash):
        self.game, self.lay, self.font, self.flash = game, lay, font, flash
        self.is_open = False
        self.armed = None

    def open(self):
        self.is_open, self.armed = True, None

    def close(self):
        self.is_open, self.armed = False, None

    def rect(self):
        return self.lay.ox + 6, c.HUD_H + 1, c.CORE_W - 12, c.BAR_Y - c.HUD_H - 2

    def _close_button(self):
        x, y, w, h = self.rect()
        return x + w - 40, y + 2, 36, 12

    def _row(self, i):
        x, y, w, h = self.rect()
        return x + 4, y + 16 + i * ROW_H, w - 8, ROW_H - 1

    # --- 行の中身 --------------------------------------------------------
    def _info(self, key):
        """(名前, 効き目の文, 費用, 出せない理由 or None)。"""
        g = self.game
        if key == "event":
            ev = c.AUFGUSS_EVENT
            why = None
            if g.boost is not None and g.boost["name"] == "aufguss":
                why = t.ADS_RUNNING
            elif g.boost is not None:
                why = t.MSG_EVENT_BUSY
            elif g.staff["aufguss"] is None:
                why = t.MSG_EVENT_NO_STAFF
            elif g.event_wait:
                why = t.MSG_EVENT_WAIT.format(n=g.event_wait)
            return t.ADS_NAMES["event"], t.ADS_EFFECTS["event"], ev["cost"], why
        cost = g.ad_cost(key)
        why = t.ADS_RUNNING_FOR.format(n=g.ads[key]) if key in g.ads else None
        if key == "jobs":
            effect = t.ADS_EFFECTS["jobs"]
        else:
            effect = t.ADS_EFFECTS[key].format(p=g.ad_effect(key))
        return t.ADS_NAMES[key], effect, cost, why

    def tap(self, px, py):
        if not self.is_open:
            return False
        if hit(self._close_button(), px, py) or not hit(self.rect(), px, py):
            self.close()
            return True
        g = self.game
        for i, key in enumerate(ROWS):
            if not hit(self._row(i), px, py):
                continue
            _, _, cost, why = self._info(key)
            if why:
                self.flash(why)
            elif g.funds < cost:
                self.flash(t.MSG_NO_FUNDS)
            elif self.armed != key:  # 1 回目: えらぶだけ
                self.armed = key
            else:
                self.armed = None
                done = g.hold_event() if key == "event" else g.run_ad(key)
                if done:
                    self.flash(t.ADS_DONE.format(name=t.ADS_NAMES[key]))
        return True

    def _text(self, x, y, s, col):
        ui.text(x, y, s, col, self.font)

    def draw(self):
        if not self.is_open:
            return
        g = self.game
        x, y, w, h = self.rect()
        uikit.panel((x, y, w, h), border="gold")
        self._text(x + 6, y + 3, t.ADS_TITLE, c.YELLOW)
        if g.is_crowded():  # 満員の店に客を呼んでも、入れない客と不満がふえるだけ
            self._text(x + 56, y + 3, t.ADS_CROWDED, c.PINK)
        else:
            self._text(x + 56, y + 3, t.ADS_NOTE, c.GRAY)
        uikit.button(self._close_button(), t.SCORE_CLOSE, self.font.font, "primary")
        for i, key in enumerate(ROWS):
            rx, ry, rw, rh = self._row(i)
            name, effect, cost, why = self._info(key)
            armed = self.armed == key
            ui.rect(rx, ry, rw, rh, c.NAVY if armed else c.BLACK)
            ui.rectb(rx, ry, rw, rh, c.YELLOW if armed else c.DBLUE)
            dim = why is not None or g.funds < cost
            # 1 行に「名前・効き目・費用」。2 行にすると、下の行が枠の線にかかって読めない
            ty = ry + (rh - 10) // 2
            self._text(rx + 4, ty, name, c.GRAY if dim else c.WHITE)
            self._text(rx + NAME_W, ty, why or effect, c.PINK if why else c.LBLUE)
            right = t.ADS_AGAIN if armed else t.yen(cost)
            self._text(rx + rw - 4 - self.font.text_width(right), ty, right,
                       c.YELLOW if not dim else c.GRAY)
