"""床をタップしたときに出るパネル。

- 空いているマス: 建てるものをえらぶ → 完成予想の枠を見ながら幅と奥行きを決める → 「たてる」
- 部屋: 説明 / グレードを上げる / 横に広げる / 奥へ広げる / とりこわす

お金が動くボタンは「1 回目のタップでえらぶ → もう一度タップで確定」。触っただけではお金は減らない。
位置と大きさは部品の座標（256×144）。
"""

from view import gfx as pyxel

import const as c
import device
import text_ja as t
from sim import facilities as fa
from sim import location as loc
from view import uikit
from view.layout import hit

PANEL_H = 50
CARD_W, CARD_H, CARD_GAP = 72, 38, 2
ARROW_W = 16
PER_PAGE = 3


class Panel:
    def __init__(self, game, lay, font, flash):
        self.game, self.lay, self.font, self.flash = game, lay, font, flash
        self.room_id = None   # えらんだ部屋
        self.empty = None     # えらんだ空きマス (階, 列, 上か下か)
        self.place = None     # 建てる前の枠 {"kind", "x", "w", "d"}
        self.page = 0
        self.armed = None     # 1 回目のタップでえらんだカード・ボタン

    @property
    def is_open(self):
        return self.room_id is not None or self.empty is not None

    def open_room(self, room_id):
        self.close()
        self.room_id = room_id

    def open_empty(self, floor, cx, side):
        self.close()
        self.empty = (floor, cx, side)

    def close(self):
        self.room_id = self.empty = self.place = self.armed = None
        self.page = 0

    @property
    def top_side(self):
        """パネルを画面の上に出すか（えらんだ場所が隠れない側）。上の部屋（画面の右上）なら下に出す。"""
        if self.room_id is not None:
            room = self.game.room(self.room_id)
            return room is not None and room["y"] >= c.ZONES["down"][0]
        return self.empty is not None and self.empty[2] == "down"

    # --- 建てる前の枠 -------------------------------------------------
    def ghost(self):
        """(x, y, w, d, 置けるか)。枠がなければ None。メイン画面が描く。"""
        if not self.place:
            return None
        floor, _, side = self.empty
        p = self.place
        ok = self.game.can_place(p["kind"], floor, p["x"], side, p["w"], p["d"])
        return p["x"], self.game.place_y(side, p["d"]), p["w"], p["d"], ok

    def _start_place(self, kind):
        floor, cx, side = self.empty
        w, d = fa.default_size(kind)
        x = max(0, min(self.game.width - w, cx - w // 2))
        for dx in (0, 1, -1, 2, -2, 3, -3):  # タップした近くで置ける場所を探す
            nx = max(0, min(self.game.width - w, x + dx))
            if self.game.can_place(kind, floor, nx, side, w, d):
                x = nx
                break
        self.place = {"kind": kind, "x": x, "w": w, "d": d}
        self.armed = None

    def _resize(self, axis, step):
        p = self.place
        (min_w, min_d), (max_w, max_d), _ = fa.size_limits(p["kind"])
        top, bottom = c.ZONES[self.empty[2]]
        if axis == "w":
            p["w"] = max(min_w, min(max_w, p["w"] + step))
            cx = self.empty[1]
            if not p["x"] <= cx < p["x"] + p["w"]:  # タップしたマスが枠に入るように
                p["x"] = cx - p["w"] + 1 if cx >= p["x"] + p["w"] else cx
            p["x"] = max(0, min(self.game.width - p["w"], p["x"]))
        else:
            p["d"] = max(min_d, min(max_d, bottom - top, p["d"] + step))
        self.armed = None

    # --- 位置 ---------------------------------------------------------
    def rect(self):
        y = c.HUD_H if self.top_side else c.BAR_Y - PANEL_H
        return self.lay.ox, y, c.CORE_W, PANEL_H

    def _card_rect(self, slot):
        x, y, _, _ = self.rect()
        return x + ARROW_W + 3 + slot * (CARD_W + CARD_GAP), y + 6, CARD_W, CARD_H

    def _arrows(self):
        x, y, w, h = self.rect()
        return (x, y, ARROW_W + 2, h), (x + w - ARROW_W - 2, y, ARROW_W + 2, h)

    def _place_buttons(self):
        x, y, _, _ = self.rect()
        y += 6
        return {"back": (x + 4, y, 34, 38),
                "w-": (x + 108, y + 20, 18, 18), "w+": (x + 140, y + 20, 18, 18),
                "d-": (x + 164, y + 20, 18, 18), "d+": (x + 196, y + 20, 18, 18),
                "build": (x + 218, y, 34, 38)}

    # --- カードの中身 -------------------------------------------------
    def _cards(self):
        """(種類, 引数) の一覧。種類は build / info / upgrade / expand_w / expand_d / demolish。"""
        if self.empty is not None:
            floor, _, side = self.empty  # テントサウナは屋外の空きマスでだけ出す
            outdoor = loc.outdoor(self.game.location, floor, side)
            g = self.game
            return [("build", k) for k in fa.BUILDABLE  # 評判でまだ解放していないものも、鍵つきで見せる
                    if (g.buildable(k) or (not g.is_unlocked(k) and (not fa.outdoor_only(k) or g.stage.get("outdoor"))))
                    and (outdoor or not fa.outdoor_only(k))]
        room = self.game.room(self.room_id)
        kind = room["kind"]
        cards = [("info", kind)]
        if room["temp"] is not None:  # サウナ室: 温度とストーブ
            cards += [("temp_down", kind), ("temp_up", kind)]
            if self.game.next_stove(self.room_id):  # テントは薪ストーブだけ
                cards += [("stove", kind)]
        cards += [("upgrade", kind)]
        if kind != "reception":
            cards += [("expand_w", kind), ("expand_d", kind)]
        cards += [("repair", kind)]
        if kind in c.STYLE_ROOMS:  # 部屋ごとのこだわり（サウナ: 木・音… / 水風呂: 深さ… / 休憩: イス・景色）
            if kind == "loyly":  # ロウリュサウナ: 熱波師（名前・ファン）
                cards += [("master", kind)]
            cards += [("style:" + part, kind) for part in self.game.style_parts(self.room_id)  # 選べるものだけ
                      if len(self.game.style_choices(self.room_id, part)) > 1]
        cards += [("item:" + key, kind) for key in c.ITEMS_ORDER if kind in c.ITEMS[key]["rooms"]]  # 小物
        if kind != "reception":
            cards += [("demolish", kind)]
        return cards

    def _pages(self):
        return (len(self._cards()) + PER_PAGE - 1) // PER_PAGE

    def _cost(self, card):
        action, kind = card
        g = self.game
        if action == "build":
            return g.build_cost(kind)
        if action == "upgrade":
            return g.upgrade_cost(self.room_id)
        if action in ("expand_w", "expand_d"):
            return g.expand_cost(self.room_id, action[-1])
        if action == "stove":
            return g.stove_cost(self.room_id, g.next_stove(self.room_id))
        if action == "repair":
            return g.repair_cost(self.room_id)
        if action.startswith("item:"):
            return g.item_cost(action[5:])
        if action.startswith("style:"):
            part = action[6:]
            return g.style_cost(self.room_id, part, g.next_style(self.room_id, part))
        return 0

    def description(self):
        """操作バーに出す一言。"""
        if self.place:
            return t.MSG_PLACE_HINT
        if self.armed and self.armed[0] in ("build", "info"):
            return t.FACILITIES[self.armed[1]][1]
        if self.armed and self.armed[0].startswith("item:"):
            return t.ITEMS[self.armed[0][5:]][1]
        if self.armed and self.armed[0].startswith("style:") and self.room_id is not None:
            part = self.armed[0][6:]
            option = self.game.next_style(self.room_id, part)
            return t.STYLE_HINTS.get(f"{part}:{option}", t.STYLE_HINTS.get(option, ""))
        if self.armed and self.armed[0] == "master":
            return t.MASTER_HINT
        if self.room_id is not None:
            return t.FACILITIES[self.game.room(self.room_id)["kind"]][1]
        return t.EMPTY_LOT[1]

    # --- 入力 ---------------------------------------------------------
    def tap(self, px, py):
        """パネルの中のタップなら処理して True を返す。"""
        if not self.is_open or not hit(self.rect(), px, py):
            return False
        if self.place:
            self._tap_place(px, py)
            return True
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

    def _tap_place(self, px, py):
        b = self._place_buttons()
        if hit(b["back"], px, py):
            self.place, self.armed = None, None
        elif hit(b["w-"], px, py):
            self._resize("w", -1)
        elif hit(b["w+"], px, py):
            self._resize("w", 1)
        elif hit(b["d-"], px, py):
            self._resize("d", -1)
        elif hit(b["d+"], px, py):
            self._resize("d", 1)
        elif hit(b["build"], px, py):
            p, g = self.place, self.game
            floor, _, side = self.empty
            cost = fa.build_cost(p["kind"], p["w"], p["d"])
            if not g.can_place(p["kind"], floor, p["x"], side, p["w"], p["d"]):
                self.armed = None
                return self.flash(t.MSG_CANT_PLACE)
            if cost > g.funds:
                self.armed = None
                return self.flash(t.MSG_NO_FUNDS)
            if self.armed != "build":  # 1 回目: えらぶだけ
                self.armed = "build"
                return
            if g.build(p["kind"], floor, p["x"], side, p["w"], p["d"]):
                self.flash(t.MSG_BUILT.format(name=t.FACILITIES[p["kind"]][0]))
                self.close()

    def _tap_card(self, card):
        action, kind = card
        game = self.game
        if action == "info":
            self.armed = card
            return
        if action == "master":  # 熱波師の名前を変える
            self.armed = card
            if game.staff["aufguss"] and device.can_type():
                answer = device.ask_name(t.MASTER_PROMPT.format(n=c.NAME_MAX), t.master_name(game.staff["aufguss"]))
                if answer is not None:
                    from view import naming
                    game.rename_master(naming.fit_font(game.clean_name(answer))[0])
            return
        if action == "build":  # 建てるものをえらんだら、枠を出して大きさを決める
            if not game.is_unlocked(kind):
                return self.flash(t.MSG_LOCKED.format(v=c.UNLOCK_RATING[kind]))
            if game.build_cost(kind) > game.funds:
                return self.flash(t.MSG_NO_FUNDS)
            return self._start_place(kind)
        if action in ("temp_down", "temp_up"):  # 温度はお金がかからないので 1 回で変える
            self.armed = None
            game.change_room_temp(self.room_id, 1 if action == "temp_up" else -1)
            return
        cost = self._cost(card)
        if action != "demolish" and cost is None:
            return
        if action != "demolish" and cost > game.funds:  # とりこわしは無料。赤字でもできる
            self.armed = None
            return self.flash(t.MSG_NO_FUNDS)
        if self.armed != card:  # 1 回目: えらぶだけ
            self.armed = card
            return
        self.armed = None
        name = t.FACILITIES[kind][0]
        if action == "upgrade" and game.upgrade(self.room_id):
            self.flash(t.MSG_UPGRADED.format(name=t.FACILITIES[kind][2]))
        elif action in ("expand_w", "expand_d") and game.expand(self.room_id, action[-1]):
            self.flash(t.MSG_EXPANDED.format(name=name))
        elif action.startswith("item:") and game.buy_item(action[5:]):
            self.flash(t.MSG_ITEM_BOUGHT.format(name=t.ITEMS[action[5:]][0]))
        elif action.startswith("style:"):
            part = action[6:]
            option = game.next_style(self.room_id, part)
            if game.set_style(self.room_id, part, option):
                self.flash(t.MSG_STYLE_SET.format(part=t.STYLE_PARTS[part], name=t.STYLE_NAMES[part][option]))
        elif action == "repair" and game.repair(self.room_id):
            self.flash(t.MSG_REPAIRED.format(name=name))
        elif action == "stove":
            stove = game.next_stove(self.room_id)
            if game.set_stove(self.room_id, stove):
                self.flash(t.MSG_STOVE_SET.format(name=t.STOVE_NAMES[stove]))
        elif action == "demolish" and game.demolish(self.room_id):
            self.flash(t.MSG_DEMOLISHED)
            self.close()

    # --- 描画 ---------------------------------------------------------
    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    def _center_text(self, rect, y, s, col):
        x, _, w, _ = rect
        self._text(x + max(1, (w - self.font.text_width(s)) // 2), y, s, col)

    def draw(self):
        if not self.is_open:
            return
        x, y, w, h = self.rect()
        uikit.panel((x + 1, y, w - 2, h))
        if self.place:
            return self._draw_place()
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

    def _draw_place(self):
        p, g, f = self.place, self.game, self.font.font
        floor, _, side = self.empty
        b = self._place_buttons()
        ok = g.can_place(p["kind"], floor, p["x"], side, p["w"], p["d"])
        cost = fa.build_cost(p["kind"], p["w"], p["d"])
        uikit.button(b["back"], t.BTN_BACK, f, "tab")
        x, y = b["back"][0] + 40, b["back"][1]
        name = t.FACILITIES[p["kind"]][0]
        uikit.icon(uikit.facility_icon(p["kind"]), x * c.UI_SCALE, y * c.UI_SCALE + 5)
        self._text(x + 8, y + 1, name, c.WHITE)
        cap = fa.capacity(p["kind"], 1, p["w"], p["d"])
        self._text(x, y + 13, t.PLACE_SIZE.format(w=p["w"], d=p["d"], n=cap), c.LBLUE)
        self._text(x, y + 25, t.CARD_PRICE.format(cost=t.yen(cost)), c.YELLOW if cost <= g.funds else c.PINK)
        for axis, label, value in (("w", t.PLACE_W, p["w"]), ("d", t.PLACE_D, p["d"])):
            minus, plus = b[axis + "-"], b[axis + "+"]
            self._center_text((minus[0], 0, plus[0] + plus[2] - minus[0], 0), minus[1] - 15, label, c.GRAY)
            uikit.button(minus, "-", f)
            uikit.button(plus, "+", f)
            self._center_text((minus[0] + minus[2], 0, plus[0] - minus[0] - minus[2], 0), minus[1] + 4,
                              str(value), c.WHITE)
        style = "armed" if self.armed == "build" else ("primary" if ok and cost <= g.funds else "disabled")
        uikit.button(b["build"], t.BTN_AGAIN if self.armed == "build" else t.BTN_BUILD, f, style)
        if not ok:
            self._text(b["w-"][0], b["back"][1] + 1, t.MSG_CANT_PLACE, c.PINK)

    def _draw_card(self, rect, card):
        x, y, w, h = rect
        action, kind = card
        game = self.game
        name, _, up_name = t.FACILITIES[kind]
        cost = self._cost(card)
        armed = self.armed == card
        room = game.room(self.room_id) if self.room_id is not None else None
        fac = game.world.by_id.get(self.room_id) if room else None

        if action == "build":
            dw, dd = fa.default_size(kind)
            if game.is_unlocked(kind):
                lines = [name, t.CARD_PRICE.format(cost=t.yen(cost)), f"{dw}×{dd}〜"]
            else:
                lines = [name, t.CARD_LOCKED.format(v=c.UNLOCK_RATING[kind]), f"{dw}×{dd}〜"]
        elif action.startswith("style:"):
            part = action[6:]
            now, nxt = game.style(self.room_id)[part], game.next_style(self.room_id, part)
            lines = [t.CARD_STYLE.format(part=t.STYLE_PARTS[part], now=t.STYLE_NAMES[part][now]),
                     t.CARD_STYLE_NEXT.format(name=t.STYLE_NAMES[part][nxt], cost=t.yen(cost) if cost else "¥0"), ""]
        elif action.startswith("item:"):
            key = action[5:]
            spec = c.ITEMS[key]
            effects = " ".join(t.ITEM_EFFECTS[k].format(v=round(spec[k] * (100 if k in ("quality", "meal") else 1)))
                               for k in ("quality", "hosp", "fun", "place", "meal") if spec.get(k))
            price = t.CARD_ITEM_OWNED if key in game.items else t.CARD_PRICE.format(cost=t.yen(spec["cost"]))
            lines = [t.ITEMS[key][0], price, effects]
        elif action == "master":
            s = game.staff["aufguss"]
            if s:
                fans = t.CARD_MASTER_STAR if game.star_master() else t.CARD_MASTER_FANS.format(n=int(game.fans))
                lines = [t.CARD_MASTER.format(name=t.master_name(s)), fans,
                         t.CARD_MASTER_RENAME if device.can_type() else f"Lv{s['level']}"]
            else:
                lines = [t.CARD_MASTER_NONE, t.CARD_MASTER_HIRE, ""]
        elif action == "info":
            lines = [name, t.CARD_LEVEL.format(level=room["level"], n=fac.capacity),
                     f"{room['w']}×{room['d']} " + t.CARD_WEAR.format(v=round(room["wear"]))]
        elif action == "repair":
            lines = [t.CARD_REPAIR, t.CARD_MAX if cost is None else t.CARD_PRICE.format(cost=t.yen(cost)),
                     t.CARD_WEAR.format(v=round(room["wear"]))]
        elif action == "upgrade":
            lines = [up_name, t.CARD_MAX if cost is None else t.CARD_PRICE.format(cost=t.yen(cost)), f"Lv{room['level']}"]
        elif action in ("expand_w", "expand_d"):
            label = t.CARD_EXPAND_W if action == "expand_w" else t.CARD_EXPAND_D
            lines = [label, t.CARD_NO_ROOM if cost is None else t.CARD_PRICE.format(cost=t.yen(cost)), ""]
        elif action in ("temp_down", "temp_up"):
            low, high, step = c.SAUNA_RANGE
            now = room["temp"]
            new = max(low, min(high, now + (step if action == "temp_up" else -step)))
            label = t.CARD_TEMP_UP if action == "temp_up" else t.CARD_TEMP_DOWN
            lines = [label, t.CARD_TEMP.format(v=now, n=new), ""]
            cost = 0 if new != now else None
        elif action == "stove":
            nxt = game.next_stove(self.room_id)
            lines = [t.CARD_STOVE, t.CARD_STOVE_NEXT.format(name=t.STOVE_NAMES[nxt]) + " " + t.yen(cost),
                     t.CARD_STOVE_NOW.format(name=t.STOVE_NAMES[room["stove"]])]
        else:
            lines = [t.CARD_DEMOLISH, t.CARD_NO_REFUND, ""]

        enabled = action == "info" or (cost is not None and cost <= game.funds)
        if action == "demolish":
            enabled = kind != "reception"
        if action == "build" and not game.is_unlocked(kind):
            enabled = False
        if armed and action not in ("info", "build"):
            lines[2] = t.CARD_CONFIRM
        style = "armed" if armed and action != "info" else ("normal" if enabled else "disabled")
        if action == "info":
            style = "tab"
        uikit.button(rect, "", self.font.font, style)
        icon = {"demolish": "demolish", "temp_down": "thermo", "temp_up": "thermo"}.get(
            action, uikit.facility_icon(kind))
        cols = (c.WHITE, c.YELLOW, c.YELLOW if armed else c.LBLUE) if enabled else (c.GRAY,) * 3
        for i, line in enumerate(lines):
            tw = self.font.text_width(line) + (8 if i == 0 else 0)
            lx = x + max(1, (w - tw) // 2)
            if i == 0:
                uikit.icon(icon, lx * c.UI_SCALE - 2, (y + 3) * c.UI_SCALE + 3)
                lx += 8
            self._text(lx, y + 3 + i * 11, line, cols[i])
