"""立地をえらぶ画面。新しく店をひらくときに出る。"""

import math

import pyxel as px

from view import gfx as pyxel

import const as c
import device
import text_ja as t
from sim import location as loc
from view import iso as isov
from view import uikit
from view.layout import hit
from view.palette import C

CARD_W, CARD_H, CARD_GAP = 80, 78, 4


class Select:
    PER_PAGE = 3  # 1 ページのカードの数。ステージが増えたら ◀ ▶ でめくる

    def __init__(self, screen_w, font, best_rank, cleared=(), owned=None):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.best_rank = best_rank
        self.cleared = list(cleared)  # 受賞したことのあるステージ
        self.owned = device.owned_packs() if owned is None else frozenset(owned)  # 買った追加パック
        self.dev = device.is_dev()  # 開発用のビルド（TestFlight）: 受賞の順番に関係なく、本編のステージを全部えらべる
        self.chosen = loc.ORDER[0]
        self.page = 0

    @property
    def pages(self):
        return (len(loc.ORDER) + self.PER_PAGE - 1) // self.PER_PAGE

    def _shown(self):
        """このページのステージ（カードの順）。"""
        return loc.ORDER[self.page * self.PER_PAGE:(self.page + 1) * self.PER_PAGE]

    def _card(self, i):
        return self.ox + 6 + i * (CARD_W + CARD_GAP), 20, CARD_W, CARD_H

    def _arrows(self):
        return {"prev": (self.ox + 6, 106, 50, 20), "next": (self.ox + c.CORE_W - 56, 106, 50, 20)}

    def _start(self):
        return self.ox + 68, 106, 120, 20

    def _back(self):
        return self.ox + 4, 2, 40, 14

    def _restore(self):
        return self.ox + c.CORE_W - 62, 130, 58, 12

    def _lock(self, key):
        lock = loc.lock_reason(key, self.cleared, self.owned)
        return None if lock == "clear" and self.dev else lock  # 追加パックの購入は、開発用のビルドでも買ってから

    def tap(self, tx, ty):
        """「ここではじめる」が押されたら、えらんだステージを返す。「もどる」なら "back"。（px はこのファイルでは pyxel のこと）"""
        if hit(self._back(), tx, ty):
            return "back"
        if self.pages > 1:
            arrows = self._arrows()
            if hit(arrows["prev"], tx, ty):
                self.page = (self.page - 1) % self.pages
            elif hit(arrows["next"], tx, ty):
                self.page = (self.page + 1) % self.pages
        if loc.PACKS and hit(self._restore(), tx, ty):
            device.restore_purchases()
        for i, key in enumerate(self._shown()):
            if not hit(self._card(i), tx, ty):
                continue
            lock = self._lock(key)
            if lock is None:
                self.chosen = key
            elif lock == "purchase":  # 買っていない追加ステージ: 購入画面へ
                device.request_purchase(loc.pack_of(key))
        return self.chosen if hit(self._start(), tx, ty) else None

    def refresh_owned(self):
        """購入や復元のあとに、買ったパックを読み直す（毎フレーム呼んでも軽い）。"""
        self.owned = device.owned_packs() | self.owned

    def _center(self, rect, y, s, col):
        x, _, w, _ = rect
        pyxel.text(x + max(1, (w - self.font.text_width(s)) // 2), y, s, col, self.font)

    def draw(self):
        S = c.UI_SCALE
        pyxel.cls(C["ui4"])
        full = (self.ox, 0, c.CORE_W, 0)
        self._center(full, 4, t.SELECT_TITLE, c.YELLOW)
        if loc.PACKS:
            self.refresh_owned()
        for i, key in enumerate(self._shown()):
            rect = self._card(i)
            x, y, w, h = rect
            info = loc.STAGES[key]
            name, line1, line2 = t.LOCATIONS[key]
            lock = self._lock(key)
            open_ = lock is None
            chosen = key == self.chosen
            uikit.panel(rect, border="gold" if chosen else ("ui3" if open_ else "ui1"),
                        bg="ui1" if chosen else "ui0")
            thumb(key, (x + 3) * S, (y + 3) * S, (w - 6) * S, 26 * S, open_)
            self._center(rect, y + 31, name, c.WHITE if open_ else c.GRAY)
            self._center(rect, y + 42, t.SELECT_RENT.format(rent=t.yen(info['rent'])), c.YELLOW if open_ else c.GRAY)
            if open_:
                for k, part in enumerate(self._wrap(line1) + self._wrap(line2)):
                    self._center(rect, y + 53 + k * 7, part, c.LBLUE)
            else:
                lines = t.SELECT_PACK if lock == "purchase" else t.SELECT_LOCKED
                col = c.YELLOW if lock == "purchase" else c.PINK
                self._center(rect, y + 55, lines[0], col)
                self._center(rect, y + 64, lines[1], col)
        if self.pages > 1:
            for name, (ax, ay, aw, ah) in self._arrows().items():
                uikit.button((ax, ay, aw, ah), "<" if name == "prev" else ">", self.font.font, "normal")
        if loc.PACKS:
            uikit.button(self._restore(), t.SELECT_RESTORE, self.font.font, "normal")
        self._center(full, 132, t.SELECT_BEST.format(rank=self.best_rank), c.GRAY)
        uikit.button(self._start(), t.SELECT_START, self.font.font, "primary")
        uikit.button(self._back(), t.BTN_BACK, self.font.font, "normal")

    def _wrap(self, text):
        """カードの幅（全角 12 字）で折り返す。"""
        return [text[i:i + 12] for i in range(0, len(text), 12)]


def thumb(stage, X, Y, W, H, open_):
    """カードの上の小さな景色（実際の画面の座標）。解放前は暗くする。"""
    px.clip(X, Y, W, H)
    horizon = Y + H * 2 // 3
    stage = loc.STAGES[stage].get("scene", stage)  # 追加ステージは、どの景色の描き方を使うかを scene で指す
    if stage == "tokyo":
        for yy in range(Y, horizon):
            k = min(3, (yy - Y) * 4 // (horizon - Y))
            px.line(X, yy, X + W, yy, C[("night0", "night1", "night2", "dusk")[k]])
        bx = X
        for i in range(12):
            bw, bh = 10 + (i * 7) % 9, 14 + (i * 23) % 26
            px.rect(bx, horizon - bh, bw, bh, C["bldg0" if i % 2 else "bldg1"])
            for wy in range(horizon - bh + 3, horizon - 2, 5):
                for wx in range(bx + 2, bx + bw - 2, 4):
                    if (wx + wy + i) % 3 == 0:
                        px.pset(wx, wy, C["win0"])
            bx += bw + 1
        px.rect(X, horizon, W, H, C["asph1"])
    elif stage == "city":
        for yy in range(Y, horizon):
            px.line(X, yy, X + W, yy, C["day0" if yy < Y + H // 3 else "day1"])
        for i in range(5):
            hx = X + 4 + i * 23
            px.rect(hx, horizon - 12, 16, 12, C["house0" if i % 2 else "house1"])
            px.tri(hx - 2, horizon - 12, hx + 18, horizon - 12, hx + 8, horizon - 20, C["roof0" if i % 2 else "roof1"])
            px.rect(hx + 5, horizon - 8, 4, 3, C["win1"])
        px.rect(X, horizon, W, H, C["field0"])
        px.rect(X, horizon, W, 3, C["road"])
    elif stage == "beach":  # 浜小屋: 空・海・砂浜とパラソル
        sea = horizon - 12
        for yy in range(Y, sea):
            px.line(X, yy, X + W, yy, C["sky0" if yy < Y + H // 3 else "sky1"])
        px.rect(X, sea, W, horizon - sea, C["water1"])
        for k in range(8):
            px.line(X + (k * 19) % W, sea + 3 + (k * 5) % 8, X + (k * 19) % W + 5, sea + 3 + (k * 5) % 8, C["water3"])
        px.rect(X, horizon, W, H, C["hinoki0"])
        px.line(X, horizon, X + W, horizon, C["snow"])
        for ux, col in ((X + 18, "rred0"), (X + W - 22, "accent0")):
            px.line(ux, horizon + 14, ux, horizon + 3, C["metal1"])
            px.tri(ux - 8, horizon + 4, ux + 8, horizon + 4, ux, horizon - 1, C[col])
    else:
        for yy in range(Y, horizon):
            px.line(X, yy, X + W, yy, C["sky1" if yy < Y + H // 3 else "sky2"])
        for xx in range(X, X + W):
            h = 14 + 6 * math.sin((xx - X) / 11) + 3 * math.sin((xx - X) / 4)
            px.line(xx, horizon - h, xx, horizon, C["haze1"])
            if h > 18:
                px.line(xx, horizon - h, xx, horizon - h + 2, C["snow"])
        px.rect(X, horizon, W, H, C["meadow0"])
        isov.tree(X + 14, horizon + 10, 0.5)
        isov.tree(X + W - 16, horizon + 12, 0.6)
    if not open_:  # 解放前: 1 行おきに暗くして錠前
        for yy in range(Y, Y + H, 2):
            px.line(X, yy, X + W, yy, C["ui0"])
        cx, cy = X + W // 2, Y + H // 2
        px.circb(cx, cy - 4, 5, C["muted"])
        px.rect(cx - 7, cy - 2, 15, 11, C["muted"])
        px.rect(cx - 1, cy + 2, 3, 4, C["ui0"])
    px.clip()
