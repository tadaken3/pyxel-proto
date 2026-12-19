"""床をタップしたときに出るパネル。

- 建てる（操作バーの「建てる」か空いているマス）: 横にすべる一覧から建てるものをえらぶ → 枠が空いている場所に出る
  → 枠を指で動かし、幅を決める（奥行きは決まっている。「ぴったり」で空きいっぱいに広げる）→ 「たてる」
- 部屋: 説明 / グレードを上げる / 横に広げる / 奥へ広げる / とりこわす

お金が動くボタンは「1 回目のタップでえらぶ → もう一度タップで確定」。触っただけではお金は減らない。
位置と大きさは部品の座標（256×144）。
"""

from view import gfx as pyxel

import const as c
import device
import text_ja as t
from sim import sameshi
from sim import facilities as fa
from sim import goals
from sim.game import room_side
from view import uikit
from view.layout import hit

PANEL_H = 50
CARD_W, CARD_H, CARD_GAP = 72, 38, 2
ARROW_W = 16
PER_PAGE = 3
PICK_W = 50  # 建てる一覧のカードの幅（横にすべらせる）
TAB_H = 12   # 建てる一覧の上の、ジャンルのタブの高さ
# 建てる一覧のジャンル: (キー, 施設の種類)。all はぜんぶ、look は内装・外観・飾り
GENRES = (("all", ()), ("warm", ("sauna", "loyly", "tent", "steam", "salt", "theater")), ("water", ("water", "single", "pier")),
          ("bath", ("bath", "open_bath", "soda", "jet", "wash", "grand_bath")), ("rest", ("rest", "indoor_rest", "lounge")),
          ("shop", ("restaurant", "shop")), ("look", ()))
STATUS_ROW, STATUS_GAP, STATUS_LINES = 12, 2, 2  # いまの状況の札: 項目の行の高さ、項目のあいだ、項目の行の数
STATUS_ICON, STATUS_PAD, STATUS_BAR_W = 7, 3, 24    # アイコンの幅、項目の左右のすきま、人数の棒の幅
STATUS_WEAR = 40  # 傷みがここを超えたら、札に出す


class Panel:
    genre = "all"  # 建てる一覧で、えらんでいるジャンル（GENRES のキー）

    def __init__(self, game, lay, font, flash):
        self.game, self.lay, self.font, self.flash = game, lay, font, flash
        self.room_id = None   # えらんだ部屋
        self.empty = None     # 建てる一覧を開いている: (階, 目安の列, 上か下か or None)
        self.tapped = True    # 建てる一覧を、空いたマスをタップして開いたか（『建てる』ボタンからなら False）
        self.place = None     # 建てる前の枠 {"kind", "x", "w", "d", "side"}
        self.scroll = 0       # 建てる一覧をすべらせた量（部品の px）
        self.genre = "all"    # 建てる一覧で、えらんでいるジャンル（GENRES のキー）
        self.prefer_top = None  # 建てる枠の位置からメイン画面が決める、パネルを上に出すか
        self.force_top = None   # 研修が決める、部屋のパネルを上に出すか（おまかせなら None）
        self.look = None      # テーマ・外観をえらんでいる {"what": "theme"/"facade", "option"}（絵はためしに変わる）
        self.decor_index = None  # タップした飾り（game.decor の何番目か）
        self.page = 0
        self.armed = None     # 1 回目のタップでえらんだカード・ボタン
        self.pointed = None   # 目標の案内でさしているカード（黄色い枠が点滅する）
        self.on_sameshi = None  # 食事処の「サ飯」をえらんだとき（メイン画面が入れる）
        self.on_move = None   # 「場所を動かす」をえらんだとき（メイン画面が入れる。引数は部屋の id）

    @property
    def is_open(self):
        return self.room_id is not None or self.empty is not None or self.decor_index is not None

    def open_room(self, room_id):
        self.close()
        self.room_id = room_id

    def open_empty(self, floor, cx, side=None, tapped=True):
        """建てる一覧を開く。cx・side は枠を出す目安（タップした空きマス・画面の真ん中）。"""
        self.close()
        self.empty = (floor, cx, side)
        self.tapped = tapped

    def open_decor(self, index):
        self.close()
        self.decor_index = index

    def preview(self):
        """えらんでいる途中のテーマ・外観（お店の絵をためしに変える）。(theme, facade)、なければ None。"""
        if not self.look:
            return None
        g = self.game
        return (self.look["option"] if self.look["what"] == "theme" else g.theme,
                self.look["option"] if self.look["what"] == "facade" else g.facade)

    def close(self):
        self.room_id = self.empty = self.place = self.armed = self.look = self.decor_index = None
        self.pointed = None
        self.page = self.scroll = 0
        self.genre = "all"

    @property
    def top_side(self):
        """パネルを画面の上に出すか（えらんだ場所が隠れない側）。上の部屋（画面の右上）なら下に出す。"""
        if self.force_top is not None and not self.place:  # 研修: 見せたい部屋をかくさない側に
            return self.force_top
        if self.room_id is not None:
            room = self.game.room(self.room_id)
            return room is not None and room["y"] >= c.ZONES["down"][0]
        if self.place:
            return self.prefer_top if self.prefer_top is not None else self.place["side"] == "down"
        return self.empty is not None and self.empty[2] == "down"

    # --- 建てる前の枠 -------------------------------------------------
    def ghost(self):
        """(x, y, w, d, 置けるか)。枠がなければ None。メイン画面が描く。"""
        if not self.place:
            return None
        p = self.place
        if p["side"] == "hall":  # 名物の部屋は、いつも建物の右どなり
            p["x"] = self.game.width
        return p["x"], self.game.place_y(p["side"], p["d"]), p["w"], p["d"], self._can(p)

    def _can(self, p, x=None, side=None, w=None):
        x, side, w = (p["x"] if x is None else x), (side or p["side"]), (w or p["w"])
        if p["kind"].startswith("decor:"):
            return self.game.can_decorate(self.empty[0], x, side, p["kind"][6:])
        return self.game.can_build_at(p["kind"], self.empty[0], x, side, w, p["d"])

    def _start_place(self, kind):
        """えらんだものの枠を、目安の場所にいちばん近い空きに出す。空きがなければ False。"""
        floor, cx, want = self.empty
        decor = kind.startswith("decor:")
        w, d = (1, c.ROOM_D) if decor else fa.default_size(kind)
        g = self.game
        if not decor and fa.zone(kind) == "hall":  # 名物の大きな部屋: 置く場所は、建物の右どなりに決まっている
            self.place, self.armed = {"kind": kind, "x": g.width, "w": w, "d": d, "side": "hall"}, None
            return True
        if not self.tapped and decor and floor == 0:
            # マスをえらばずに開いた: 飾りは受付のすぐとなり（受付と同じ、奥の壁ぞいの列）に。手前の列は売店と食事処のためにあけておく
            front = next((r for r in g.rooms if r["kind"] == "reception" and r["floor"] == 0), None)
            if front:
                cx, want = front["x"] + front["w"] + 0.5, room_side(front)
        cx = g.width // 2 if cx is None else cx
        best = None
        for side in ("up", "down"):
            for x in range(g.width - w + 1):
                if g.can_decorate(floor, x, side, kind[6:]) if decor else g.can_build_at(kind, floor, x, side, w, d):
                    score = abs(x + w / 2 - cx) + (0 if side == want or want is None else 3)
                    if not decor and not g.can_place(kind, floor, x, side, w, d):
                        score += 100  # 更衣室と浴場をずらす置き方は、ほかに空きがないときだけ
                    if best is None or score < best[0]:
                        best = (score, x, side)
        if best is None:
            return False
        self.place = {"kind": kind, "x": best[1], "w": w, "d": d, "side": best[2]}
        self.place["x"] = self._snap(self.place, self.place["x"])
        self.armed = None
        return True

    def _free_run(self, p, side=None):
        """枠のある列をふくむ、空いている列の範囲 [左, 右)（枠そのものはないものとして数える）。"""
        side = side or p["side"]
        g, floor = self.game, self.empty[0]
        y = g.place_y(side, p["d"])

        def free(col):
            if any(d["floor"] == floor and d["side"] == side and d["x"] == col for d in g.decor):
                return False  # 飾りのある列は、空きではない
            return 0 <= col < g.width and not any(
                r["floor"] == floor and r["x"] <= col < r["x"] + r["w"] and r["y"] <= y < r["y"] + r["d"]
                for r in g.rooms)
        left = right = p["x"]
        while free(left - 1):
            left -= 1
        while free(right):
            right += 1
        return left, right

    def _snap(self, p, x):
        """1 列だけのスキマ（何も建てられない）が残るなら、となりの部屋か壁にくっつける。"""
        q = dict(p, x=x)
        if p["kind"].startswith("decor:") or not self._can(q):
            return x
        left, right = self._free_run(q)
        min_w = min(fa.size_limits(k)[0][0] for k in fa.BUILDABLE)
        if 0 < x - left < min_w:
            return left
        moved = right - p["w"]  # 右にくっつける。ただし、そのせいで左に使えないスキマができるならやめる
        if 0 < right - (x + p["w"]) < min_w and not 0 < moved - left < min_w:
            return moved
        return x

    def move_place(self, cx, side=None, grab=0):
        """枠を指の下へ（左右と、上か下か）。置けない場所なら、近くの置ける列にずらす。"""
        p, g = self.place, self.game
        if p["side"] == "hall":  # 名物の部屋は動かせない
            return
        side = side or p["side"]
        x = max(0, min(g.width - p["w"], cx - grab))
        for dx in (0, -1, 1, -2, 2):
            nx = max(0, min(g.width - p["w"], x + dx))
            if self._can(p, nx, side):
                x = nx
                break
        p["x"], p["side"] = self._snap(dict(p, side=side), x), side
        self.armed = None

    def _resize(self, axis, step):
        p = self.place
        if p["kind"].startswith("decor:") or p["side"] == "hall":  # 飾りは 1 列。名物の部屋は大きさが決まっている
            return
        (min_w, _), (max_w, _), _ = fa.size_limits(p["kind"])
        nw = max(min_w, min(max_w, p["w"] + step))
        if step > 0 and not self._can(p, w=nw) and self._can(p, p["x"] - 1, w=nw):
            p["x"] -= 1  # 右がふさがっていたら左へ広げる
        p["w"] = nw
        p["x"] = max(0, min(self.game.width - p["w"], p["x"]))
        self.armed = None

    def _fit(self):
        """枠を、そこの空きいっぱいの幅にする（大きさの上限まで）。"""
        p = self.place
        if p["kind"].startswith("decor:") or p["side"] == "hall":
            return
        (min_w, _), (max_w, _), _ = fa.size_limits(p["kind"])
        left, right = self._free_run(p)
        w = max(min_w, min(max_w, right - left))
        x = left if right - left <= max_w else max(left, min(p["x"], right - w))
        p["x"], p["w"] = x, w
        self.armed = None

    # --- 位置 ---------------------------------------------------------
    def rect(self):
        h = PANEL_H + (TAB_H if self.picking() else 0)  # 建てる一覧は、上にジャンルのタブが乗る
        y = c.HUD_H if self.top_side else c.BAR_Y - h
        return self.lay.ox, y, c.CORE_W, h

    def _card_rect(self, slot):
        """部屋のパネルの slot 番目のカード（すべらせた量をふくむ）。"""
        x, y, _, _ = self.rect()
        return x + ARROW_W + 3 + slot * (CARD_W + CARD_GAP) - self.scroll, y + 6, CARD_W, CARD_H

    def _arrows(self):
        x, y, w, h = self.rect()
        if self.picking():  # タブの下だけ
            y, h = y + TAB_H, h - TAB_H
        return (x, y, ARROW_W + 2, h), (x + w - ARROW_W - 2, y, ARROW_W + 2, h)

    def _place_buttons(self):
        x, y, _, _ = self.rect()
        y += 6
        return {"back": (x + 4, y, 34, 38),
                "w-": (x + 116, y + 20, 18, 18), "w+": (x + 148, y + 20, 18, 18),
                "fit": (x + 170, y + 20, 42, 18),
                "build": (x + 216, y, 36, 38)}

    def _pick_rect(self, i):
        """建てる一覧の i 番目のカード（すべらせた量をふくむ）。"""
        x, y, _, _ = self.rect()
        return x + ARROW_W + 3 + i * (PICK_W + CARD_GAP) - self.scroll, y + TAB_H + 6, PICK_W, CARD_H

    def _pick_area(self):
        x, y, w, _ = self.rect()
        if self.picking():
            y += TAB_H
        return x + ARROW_W + 3, y + 4, w - 2 * ARROW_W - 6, CARD_H + 4

    # --- 建てる一覧のジャンル（サウナ・水風呂・お風呂…）のタブ --------------------
    @staticmethod
    def _genre_of(card):
        action, kind = card
        if action != "build":
            return "look"
        return next((key for key, kinds in GENRES if kind in kinds), "all")

    def _all_builds(self):
        """建てる一覧のカードぜんぶ（ジャンルでしぼる前）。"""
        floor = self.empty[0]  # テントサウナは屋外のあるところでだけ出す
        g = self.game
        outdoor = bool(g.stage.get("outdoor")) and floor == 0
        looks = [("theme", "theme"), ("facade", "facade")] if floor == 0 else [("theme", "theme")]
        if not goals.is_open(g, "decor"):  # 飾りと内装・外観は、目標を進めてから
            looks = []
        builds = [("build", k) for k in fa.BUILDABLE  # 評判でまだ解放していないものも、鍵つきで見せる
                  if (g.buildable(k) or (not g.is_unlocked(k) and (not fa.outdoor_only(k) or g.stage.get("outdoor"))))
                  and fa.landmark(k) in (None, g.location) and not (fa.landmark(k) and fa.landmark(k) in map(fa.landmark, g.kinds))
                  and (outdoor or not fa.outdoor_only(k)) and g.floor_allows(k, floor)]
        here = [card for card in builds if self._fits_here(card[1])]  # えらんだ場所に置けるものを先に
        rest = [card for card in builds if card not in here]
        return here + looks + rest + ([("decor", k) for k in c.DECOR_ORDER] if goals.is_open(g, "decor") else [])

    def genres(self):
        """いま出すタブ（カードが 1 枚もないジャンルは出さない）。"""
        have = {self._genre_of(card) for card in self._all_builds()}
        return [key for key, _ in GENRES if key == "all" or key in have]

    def _tab_rects(self):
        x, y, w, _ = self.rect()
        keys = self.genres()
        tw = (w - 8) // len(keys)
        return [(key, (x + 4 + i * tw, y + 3, tw - 1, TAB_H)) for i, key in enumerate(keys)]

    def set_genre(self, key):
        self.genre, self.scroll, self.armed = key, 0, None

    def point(self, card):
        """目標の案内: そのカードが見えるところまで送って、黄色い枠でさす。一覧になければ False。"""
        if self.picking() and card not in self._cards():  # ほかのジャンルにしぼっていたら、ぜんぶに戻す
            self.genre = "all"
        cards = self._cards()
        if card not in cards:
            return False
        i = cards.index(card)
        self.scroll = max(0, min(self._max_scroll(), max(0, i - 1) * self._pitch()))
        self.pointed = card
        return True

    def _draw_pointer(self, rect, card):
        if self.pointed == card and (pyxel.frame_count // 10) % 2 == 0:
            x, y, w, h = rect
            pyxel.rectb(x, y, w, h, c.YELLOW)
            pyxel.rectb(x - 1, y - 1, w + 2, h + 2, c.YELLOW)

    def _pitch(self):
        return (PICK_W if self.picking() else CARD_W) + CARD_GAP

    def _max_scroll(self):
        n = len(self._cards())
        return max(0, n * self._pitch() - CARD_GAP - self._pick_area()[2])

    def strip_open(self):
        """カードの帯（建てる一覧・部屋のカード）を出しているか。指で横にすべらせられる。"""
        return self.picking() or (self.room_id is not None)

    def scroll_by(self, dx):
        """建てる一覧を指ですべらせる（部品の px）。"""
        self.scroll = max(0, min(self._max_scroll(), self.scroll - dx))

    def picking(self):
        return self.empty is not None and not self.place

    # --- カードの中身 -------------------------------------------------
    def _cards(self):
        """(種類, 引数) の一覧。種類は build / info / upgrade / expand_w / expand_d / demolish。"""
        if self.empty is not None:
            cards = self._all_builds()
            if self.genre != "all":  # ジャンルのタブでしぼる
                cards = [card for card in cards if self._genre_of(card) == self.genre]
            return cards
        room = self.game.room(self.room_id)
        kind = room["kind"]
        cards = [("info", kind)]
        if room["temp"] is not None and fa.fixed_temp(kind) is None:  # サウナ室: 温度とストーブ（スチーム・塩は決まっている）
            cards += [("temp_down", kind), ("temp_up", kind)]
            if self.game.next_stove(self.room_id):  # テントは薪ストーブだけ
                cards += [("stove", kind)]
        if kind in fa.CONVERT:  # ドライサウナ: ロウリュサウナに改修できる
            cards += [("convert", kind)]
        if kind == "water":  # 水風呂: 部屋ごとの水温
            cards += [("temp_down", kind), ("temp_up", kind)]
        if kind == "restaurant":  # 食事処: サ飯（この店だけの名物）の画面へ
            cards += [("sameshi", kind)]
        fixed = bool(fa.landmark(kind))  # 名物設備: グレードも大きさも場所も決まっている
        if not fixed:
            cards += [("upgrade", kind)]
        if kind != "reception" and not fixed:
            cards += [("expand_w", kind)]  # 奥行きは決まっている
        # 安くできること（小物・こだわり）を先に。もう置いた小物は後ろへ
        items = [("item:" + key, kind) for key in c.ITEMS_ORDER if kind in c.ITEMS[key]["rooms"]]
        if not goals.is_open(self.game, "items"):  # 小物・こだわりは、目標を進めてから
            items = []
        cards += [card for card in items if card[0][5:] not in self.game.items]
        if kind in c.STYLE_ROOMS and goals.is_open(self.game, "styles"):  # 部屋ごとのこだわり（木・音… / 深さ… / イス・景色）
            cards += [("style:" + part, kind) for part in self.game.style_parts(self.room_id)  # 選べるものだけ
                      if len(self.game.style_choices(self.room_id, part)) > 1]
            if kind == "loyly":  # ロウリュサウナ: 熱波師（名前・ファン）
                cards += [("master", kind)]
        if kind != "reception" and not fixed:
            cards += [("shrink_w", kind), ("move", kind)]  # 移動は長押しと同じ。カードからも始められる
        cards += [("repair", kind)]
        cards += [card for card in items if card[0][5:] in self.game.items]
        if kind not in ("reception", "locker"):
            cards += [("demolish", kind)]
        return cards

    def _fits_here(self, kind):
        """建てる一覧を開いた場所（ロビー / 浴場の屋内 / 屋外）に、その種類を置けるか。

        ロビーをタップしたら食事処・売店・休憩ラウンジ、浴場の奥ならサウナやお風呂、手前なら外気浴や露天風呂が先に並ぶ。
        「建てる」ボタンから開いたとき（側がない）は、画面の真ん中の列で見る。
        """
        floor, cx, side = self.empty
        if cx is None:
            return False
        sides = (side,) if side in c.ZONES else tuple(c.ZONES)
        return any(self.game.zone_ok(kind, floor, cx, sd, 1) for sd in sides)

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
        if action == "convert":
            return g.convert_cost(self.room_id)
        if action == "repair":
            return g.repair_cost(self.room_id)
        if action == "move":
            return g.move_cost(self.room_id)
        if action == "sameshi":
            return 0
        if action == "shrink_w":  # せまくするのは無料（お金は戻らない）
            return 0 if g.can_shrink(self.room_id) else None
        if action.startswith("item:"):
            return g.item_cost(action[5:])
        if action.startswith("style:"):
            part = action[6:]
            return g.style_cost(self.room_id, part, g.next_style(self.room_id, part))
        return 0

    CHANGES = ("upgrade", "expand_w", "stove", "convert")  # えらんだとき、毎月の費用の増減を操作バーに出すカード

    def _buying(self):
        """いまえらんでいるもの（建てる枠・2 回タップで買うカード）の、払う額 ＋ 毎月ふえる費用。買いものでなければ 0。"""
        g = self.game
        if self.place and not self.place["kind"].startswith("decor:"):
            p = self.place
            return fa.build_cost(p["kind"], p["w"], p["d"]) + g.running_cost(p["kind"], p["w"], p["d"])
        if not self.armed or not isinstance(self.armed, tuple) or self.room_id is None:
            return 0
        action = self.armed[0]
        if action in ("info", "master", "sameshi", "move", "shrink_w", "demolish"):
            return 0
        cost = self._cost(self.armed)
        if not cost:
            return 0
        running = g.change_running(self.room_id, action) if action in self.CHANGES else 0
        return cost + (running or 0)

    def shortage(self):
        """いまえらんでいるものを買うと、月末に足りなくなる額。なければ 0。"""
        buying = self._buying()
        return self.game.short_after(buying) if buying else 0

    def description(self):
        """操作バーに出す一言。買うと月末に足りなくなるなら、その知らせ（shortage）を先に出す。"""
        short = self.shortage()
        if short:
            return t.MSG_SHORT_AFTER.format(v=t.yen_short(short))
        g = self.game
        repay = g.repay_monthly() if self._buying() else 0
        if self.armed and self.armed[0] in self.CHANGES and self.room_id is not None:
            delta = g.change_running(self.room_id, self.armed[0]) or 0
            if repay:  # 借りているときは、来月からも続く返済を添える
                return t.running_delta(delta) + " " + t.REPAY_NOTE.format(v=t.yen_short(repay))
            if self.armed[0] == "stove":
                return t.running_delta(delta) + " " + t.STOVE_HINTS[g.next_stove(self.room_id)]
            if self.armed[0] == "convert":
                return t.running_delta(delta) + " " + t.CONVERT_HINT
            return t.CHANGE_RUNNING.format(v=t.signed_short(delta))
        if repay:  # ほかの買いもの: 返済と、買ったあとの着地
            after = g.landing() - self._buying()
            return t.REPAY_NOTE.format(v=t.yen_short(repay)) + " " + t.LANDING_NOTE.format(v=t.yen_short(after))
        if self.place:
            if self.place["side"] == "hall":
                return t.PLACE_LANDMARK
            return t.MSG_DECOR_HINT if self.place["kind"].startswith("decor:") else t.MSG_PLACE_HINT
        if self.look:
            names = t.THEME_NAMES if self.look["what"] == "theme" else t.FACADE_NAMES
            return names[self.look["option"]][1]
        if self.decor_index is not None:
            return t.DECOR_NAMES[self.game.decor[self.decor_index]["kind"]][1]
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
        if self.look:
            self._tap_look(px, py)
            return True
        if self.decor_index is not None:
            self._tap_decor(px, py)
            return True
        if self.picking():
            return self._tap_pick(px, py)
        left, right = self._arrows()
        if hit(left, px, py) or hit(right, px, py):  # はしの矢印: 3 枚ぶん送る
            step = PER_PAGE * self._pitch()
            self.scroll_by(step if hit(left, px, py) else -step)
            self.armed = None
            return True
        if hit(self._pick_area(), px, py):
            for slot, card in enumerate(self._cards()):
                if hit(self._card_rect(slot), px, py):
                    self._tap_card(card)
                    return True
        self.armed = None
        return True

    def _tap_pick(self, px, py):
        for key, rect in self._tab_rects():  # ジャンルのタブ
            if hit(rect, px, py):
                self.set_genre(key)
                return True
        left, right = self._arrows()
        step = 3 * (PICK_W + CARD_GAP)
        if hit(left, px, py) or hit(right, px, py):
            self.scroll_by(step if hit(left, px, py) else -step)
            return True
        if not hit(self._pick_area(), px, py):
            return True
        for i, card in enumerate(self._cards()):
            if hit(self._pick_rect(i), px, py):
                self._tap_card(card)
                break
        return True

    def _look_options(self):
        table = c.THEMES if self.look["what"] == "theme" else c.FACADES
        return list(table)

    def _look_cost(self):
        g, opt = self.game, self.look["option"]
        return g.theme_cost(opt) if self.look["what"] == "theme" else g.facade_cost(opt)

    def _tap_look(self, px, py):
        b = self._look_buttons()
        opts = self._look_options()
        i = opts.index(self.look["option"])
        if hit(b["back"], px, py):
            self.look, self.armed = None, None
        elif hit(b["prev"], px, py) or hit(b["next"], px, py):
            self.look["option"] = opts[(i + (1 if hit(b["next"], px, py) else -1)) % len(opts)]
            self.armed = None
        elif hit(b["ok"], px, py):
            cost = self._look_cost()
            if cost is None:
                return
            if cost > self.game.funds:
                self.armed = None
                return self.flash(t.MSG_NO_FUNDS)
            if self.armed != "look":
                self.armed = "look"
                return
            what, opt = self.look["what"], self.look["option"]
            done = self.game.set_theme(opt) if what == "theme" else self.game.set_facade(opt)
            if done:
                names = t.THEME_NAMES if what == "theme" else t.FACADE_NAMES
                self.flash(t.MSG_LOOK_SET.format(name=names[opt][0]))
                self.close()

    def _look_buttons(self):
        x, y, _, _ = self.rect()
        y += 6
        return {"back": (x + 4, y, 34, 38), "prev": (x + 42, y + 10, 18, 20), "next": (x + 176, y + 10, 18, 20),
                "ok": (x + 200, y, 52, 38)}

    def _tap_decor(self, px, py):
        x, y, _, _ = self.rect()
        remove = (x + 180, y + 6, 72, 38)
        if hit(remove, px, py):
            if self.armed != "remove":
                self.armed = "remove"
                return
            if self.game.remove_decor(self.decor_index):
                self.flash(t.MSG_DECOR_REMOVED)
            self.close()
        else:
            self.armed = None

    def _tap_place(self, px, py):
        b = self._place_buttons()
        if hit(b["back"], px, py):
            self.place, self.armed = None, None
        elif hit(b["w-"], px, py):
            self._resize("w", -1)
        elif hit(b["w+"], px, py):
            self._resize("w", 1)
        elif hit(b["fit"], px, py):
            self._fit()
        elif hit(b["build"], px, py):
            p, g = self.place, self.game
            floor, side = self.empty[0], p["side"]
            decor = p["kind"][6:] if p["kind"].startswith("decor:") else None
            cost = c.DECOR[decor]["cost"] if decor else fa.build_cost(p["kind"], p["w"], p["d"])
            if not self._can(p):
                self.armed = None
                return self.flash(t.MSG_CANT_PLACE)
            if cost > g.funds:
                self.armed = None
                return self.flash(t.MSG_NO_FUNDS)
            if self.armed != "build":  # 1 回目: えらぶだけ
                self.armed = "build"
                return
            if decor:
                if g.add_decor(decor, floor, p["x"], side):
                    self.flash(t.MSG_BUILT.format(name=t.DECOR_NAMES[decor][0]))
                    self.place = None  # 続けて置けるよう、一覧にもどる
                return
            if g.build(p["kind"], floor, p["x"], side, p["w"], p["d"]):
                msg = t.MSG_LANDMARK_BUILT if fa.landmark(p["kind"]) else t.MSG_BUILT
                self.flash(msg.format(name=t.FACILITIES[p["kind"]][0]))
                self.close()

    def _tap_card(self, card):
        action, kind = card
        self.pointed = None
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
        if action in ("theme", "facade"):  # テーマ・外観: えらぶ画面へ（お店の絵がためしに変わる）
            now = game.theme if action == "theme" else game.facade
            opts = list(c.THEMES if action == "theme" else c.FACADES)
            self.look = {"what": action, "option": opts[(opts.index(now) + 1) % len(opts)]}
            self.armed = None
            return
        if action == "decor":
            if c.DECOR[kind]["cost"] > game.funds:
                return self.flash(t.MSG_NO_FUNDS)
            if not self._start_place("decor:" + kind):
                self.flash(t.MSG_NO_SPACE)
            return
        if action == "build":  # 建てるものをえらんだら、枠を出して大きさを決める
            if not game.is_unlocked(kind):
                return self.flash(t.MSG_LOCKED.format(v=c.UNLOCK_RATING[kind]))
            if game.build_cost(kind) > game.funds:
                return self.flash(t.MSG_NO_FUNDS)
            if not self._start_place(kind):
                self.flash(t.MSG_NO_SPACE)
            return
        if action == "sameshi":  # サ飯の画面へ
            if self.on_sameshi:
                self.on_sameshi()
            return
        if action == "move":  # パネルを閉じて、部屋を持ち上げる（お金は置いたときに払う）
            if self.on_move:
                self.on_move(self.room_id)
            return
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
        elif action == "shrink_w" and game.shrink(self.room_id):
            self.flash(t.MSG_SHRUNK.format(name=name))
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
        elif action == "convert" and game.convert(self.room_id):
            self.flash(t.MSG_CONVERTED.format(name=t.FACILITIES[fa.CONVERT[kind]][0]))
            self.page = 0  # 部屋の種類が変わって、カードの並びも変わる
        elif action == "demolish" and game.demolish(self.room_id):
            self.flash(t.MSG_DEMOLISHED)
            self.close()

    # --- 描画 ---------------------------------------------------------
    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    # --- いまの状況の札（部屋をタップしたとき、パネルのとなりに出す）-------------
    def status(self):
        """えらんだ部屋のいまの状況。部屋のカードを出していないときは None。

        {"kind", "name", "level", "used", "capacity", "queue", "alerts": [文], "chips": [(アイコン, 文, 明るさ)]}
        明るさ: "main"（温度など）/ "on"（変えたこだわり・置いてある小物）/ "off"（まだない小物）
        """
        g = self.game
        room = g.room(self.room_id) if self.room_id is not None else None
        fac = g.world.by_id.get(self.room_id) if room else None
        if fac is None or self.place or self.look or self.picking():
            return None
        kind = room["kind"]
        alerts = [t.STATUS_BROKEN] if fac.broken else []
        if room["wear"] >= STATUS_WEAR:
            alerts.append(t.CARD_WEAR.format(v=round(room["wear"])))
        chips = []
        if fac.group == "warm":  # サウナ室: 温度・ストーブ・ロウリュ・質
            stove = room["stove"]
            chips += [("thermo", f"{room['temp']}℃", "main"),
                      ("warm", t.STOVE_NAMES[stove] if stove == "boiler" else t.STATUS_STOVE.format(name=t.STOVE_NAMES[stove]), "main")]
            if kind == "loyly":
                minutes = c.LOYLY_MINUTES[g.loyly]
                chips.append(("ladle", t.STATUS_LOYLY.format(m=minutes) if minutes else t.STATUS_LOYLY_OFF, "main" if minutes else "off"))
            chips.append(("star", t.STATUS_QUALITY.format(v=round(g.warm_quality(fac) * 100)), "main"))
        elif kind in fa.WATER_KINDS:  # 水風呂: 水温
            chips.append(("water", f"{g.water_temp_of(self.room_id)}℃", "main"))
        elif fac.group == "bath":  # お風呂: 湯温
            chips.append(("bath", f"{g.bath_temp}℃", "main"))
        for part in g.style_parts(self.room_id):  # こだわり（木・音・深さ…）: 標準から変えたものだけ
            pick = g.style(self.room_id)[part]
            if pick != next(iter(c.STYLES[part])):
                chips.append((None, t.STATUS_STYLE.format(part=t.STYLE_PARTS[part], name=t.STYLE_NAMES[part][pick]), "on"))
        if goals.is_open(g, "items"):  # 小物（12 分計・マットなど）が、あるか。目標を進めるまでは出さない
            for key in c.ITEMS_ORDER:
                if kind in c.ITEMS[key]["rooms"]:
                    have = key in g.items
                    chips.append((None, t.ITEMS[key][0] if have else t.STATUS_ITEM_NONE.format(name=t.ITEMS[key][0]),
                                  "on" if have else "off"))
        return dict(kind=kind, name=t.FACILITIES[kind][0], level=room["level"],
                    used=sum(o is not None for o in fac.occupants), capacity=fac.capacity, queue=len(fac.queue),
                    alerts=alerts, chips=chips)

    def _chip_width(self, chip):
        icon, text, _ = chip
        return self.font.text_width(text) + (STATUS_ICON if icon else 0) + 2 * STATUS_PAD

    def _status_rows(self, st):
        """札に入るぶんずつ、行に分けた項目（STATUS_LINES 行まで）。"""
        rows, limit = [[]], c.CORE_W - 14
        for chip in st["chips"]:
            width = sum(self._chip_width(x) + STATUS_GAP for x in rows[-1]) + self._chip_width(chip)
            if rows[-1] and width > limit:
                rows.append([])
            rows[-1].append(chip)
        return [row for row in rows if row][:STATUS_LINES]

    def _status_head(self, st):
        """1 行目の右がわ（人数・待ち・故障など）の文と幅。"""
        count = t.STATUS_NOW.format(a=st["used"], b=st["capacity"])
        extra = ([t.QUEUE_BADGE.format(n=st["queue"])] if st["queue"] else []) + st["alerts"]
        left = STATUS_ICON + self.font.text_width(st["name"]) + 4 + self.font.text_width(f"Lv{st['level']}")
        right = STATUS_ICON + self.font.text_width(count) + 3 + STATUS_BAR_W + sum(self.font.text_width(s) + 4 for s in extra)
        return count, extra, left, right

    def status_rect(self):
        """いまの状況の札の場所（パネルの、部屋が見える側のとなり）。出さないときは None。"""
        st = self.status()
        if st is None:
            return None
        x, y, _, h = self.rect()
        rows = self._status_rows(st)
        _, _, left, right = self._status_head(st)
        inner = max([left + 10 + right] + [sum(self._chip_width(ch) + STATUS_GAP for ch in row) - STATUS_GAP for row in rows])
        sh = 14 + len(rows) * STATUS_ROW + 1
        return x + 2, (y + h + 1 if self.top_side else y - sh - 1), min(c.CORE_W - 4, inner + 10), sh

    def _draw_status(self):
        rect = self.status_rect()
        if rect is None:
            return
        st = self.status()
        x, y, w, _ = rect
        uikit.panel(rect)
        s = c.UI_SCALE
        # 1 行目: 左に名前とグレード、右にいまの人数（棒）と待ち
        count, extra, _, right = self._status_head(st)
        uikit.icon(uikit.facility_icon(st["kind"]), (x + 5) * s, (y + 3) * s + 1)
        tx = x + 5 + STATUS_ICON
        self._text(tx, y + 3, st["name"], c.YELLOW)
        self._text(tx + self.font.text_width(st["name"]) + 4, y + 3, f"Lv{st['level']}", c.GRAY)
        rx = x + w - 5 - right
        uikit.icon("guest", rx * s, (y + 3) * s + 1)
        full = st["used"] >= st["capacity"]
        self._text(rx + STATUS_ICON, y + 3, count, c.YELLOW if full else c.WHITE)
        bx = rx + STATUS_ICON + self.font.text_width(count) + 3
        uikit.bar((bx, y + 5, STATUS_BAR_W, 4), st["used"] / max(1, st["capacity"]),
                  "red" if st["queue"] else "gold" if full else "lime")
        bx += STATUS_BAR_W
        for text in extra:
            self._text(bx + 4, y + 3, text, c.PINK)
            bx += self.font.text_width(text) + 4
        # 2 行目から: 項目の札（温度・ストーブ・こだわり・小物）
        for i, row in enumerate(self._status_rows(st)):
            cx, cy = x + 5, y + 14 + i * STATUS_ROW
            for chip in row:
                icon, text, tone = chip
                cw = self._chip_width(chip)
                X, Y, W, H = cx * s, cy * s, cw * s, (STATUS_ROW - 1) * s
                if tone == "off":  # まだない: ふちだけ
                    uikit._round_border(X, Y, W, H, uikit.C["ui2"], 2)
                else:
                    uikit._round_rect(X, Y, W, H, uikit.C["ui2" if tone == "main" else "ui1"], 2)
                tx = cx + STATUS_PAD
                if icon:
                    uikit.icon(icon, tx * s - 1, cy * s + 4)
                    tx += STATUS_ICON
                self._text(tx, cy + 1, text, {"main": c.WHITE, "on": c.LIME, "off": c.GRAY}[tone])
                cx += cw + STATUS_GAP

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
        if self.look:
            return self._draw_look()
        if self.decor_index is not None:
            return self._draw_decor()
        if self.picking():
            return self._draw_pick()
        self.scroll = max(0, min(self._max_scroll(), self.scroll))
        self._draw_status()
        cy = y + h // 2
        if self.scroll > 0:
            pyxel.tri(x + 12, cy - 6, x + 12, cy + 6, x + 5, cy, c.LBLUE)
        if self.scroll < self._max_scroll():
            pyxel.tri(x + w - 13, cy - 6, x + w - 13, cy + 6, x + w - 6, cy, c.LBLUE)
        ax, ay, aw, ah = self._pick_area()
        pyxel.clip(ax, ay, aw, ah)  # はしのカードは切れて見え、続きがあるとわかる
        for slot, card in enumerate(self._cards()):
            rect = self._card_rect(slot)
            if rect[0] + rect[2] >= ax and rect[0] <= ax + aw:
                self._draw_card(rect, card)
                self._draw_pointer(rect, card)
        pyxel.clip()

    def _draw_pick(self):
        """建てるものの一覧（横にすべる）。はしのカードは切れて見え、続きがあるとわかる。"""
        x, y, w, h = self.rect()
        ax, ay, aw, ah = self._pick_area()
        for key, rect in self._tab_rects():  # ジャンルのタブ（えらんでいるものが明るい）
            uikit.button(rect, t.GENRES[key], self.font.font, "armed" if key == self.genre else "normal")
        self.scroll = max(0, min(self._max_scroll(), self.scroll))
        cy = y + TAB_H + (h - TAB_H) // 2
        if self.scroll > 0:
            pyxel.tri(x + 12, cy - 6, x + 12, cy + 6, x + 5, cy, c.LBLUE)
        if self.scroll < self._max_scroll():
            pyxel.tri(x + w - 13, cy - 6, x + w - 13, cy + 6, x + w - 6, cy, c.LBLUE)
        pyxel.clip(ax, ay, aw, ah)
        g = self.game
        for i, (action, kind) in enumerate(self._cards()):
            rx, ry, rw, rh = self._pick_rect(i)
            if rx + rw < ax or rx > ax + aw:
                continue
            if action != "build":
                self._draw_look_card((rx, ry, rw, rh), action, kind)
                self._draw_pointer((rx, ry, rw, rh), (action, kind))
                continue
            locked = not g.is_unlocked(kind)
            cost = g.build_cost(kind)
            style = "disabled" if locked or cost > g.funds else "normal"
            uikit.button((rx, ry, rw, rh), "", self.font.font, style)
            uikit.icon(uikit.facility_icon(kind), (rx + 3) * c.UI_SCALE, (ry + 3) * c.UI_SCALE)
            name = t.FACILITIES[kind][0]
            self._text(rx + 3, ry + 13, name if self.font.text_width(name) <= rw - 4 else name[:4], c.WHITE)
            if locked:
                self._text(rx + 3, ry + 25, t.CARD_LOCKED.format(v=c.UNLOCK_RATING[kind]), c.GRAY)
            else:
                self._text(rx + 3, ry + 25, t.yen_short(cost), c.YELLOW if cost <= g.funds else c.PINK)
        pyxel.clip()

    def _draw_place_decor(self, p, b, ok):
        g, f, kind = self.game, self.font.font, p["kind"][6:]
        cost = c.DECOR[kind]["cost"]
        uikit.button(b["back"], t.BTN_BACK, f, "tab")
        x, y = b["back"][0] + 40, b["back"][1]
        _decor_icon(kind, x + 2, y + 9)
        self._text(x + 8, y + 1, t.DECOR_NAMES[kind][0], c.WHITE)
        self._text(x, y + 13, t.DECOR_PLACE, c.LBLUE)
        self._text(x, y + 25, t.CARD_PRICE.format(cost=t.yen(cost)), c.YELLOW if cost <= g.funds else c.PINK)
        style = "armed" if self.armed == "build" else ("primary" if ok and cost <= g.funds else "disabled")
        uikit.button(b["build"], t.BTN_AGAIN if self.armed == "build" else t.BTN_PUT, f, style)
        if not ok:
            self._text(b["w-"][0], b["back"][1] + 1, t.MSG_CANT_PLACE, c.PINK)

    def _cant_text(self):
        """置けない理由: 種類と場所が合わないなら、置ける場所を教える。"""
        p, g = self.place, self.game
        if g.zone_ok(p["kind"], self.empty[0], p["x"], p["side"], p["w"]):
            return t.MSG_CANT_PLACE
        return t.ZONE_HINT[fa.zone(p["kind"])]

    def _draw_look_card(self, rect, action, kind):
        """建てる一覧の、テーマ・外観・飾りのカード。"""
        rx, ry, rw, rh = rect
        g = self.game
        if action == "decor":
            cost = c.DECOR[kind]["cost"]
            uikit.button(rect, "", self.font.font, "normal" if cost <= g.funds else "disabled")
            _decor_icon(kind, rx + 6, ry + 9)
            self._text(rx + 3, ry + 13, t.DECOR_NAMES[kind][0], c.WHITE)
            self._text(rx + 3, ry + 25, t.yen_short(cost), c.YELLOW if cost <= g.funds else c.PINK)
            return
        uikit.button(rect, "", self.font.font, "tab")
        names = t.THEME_NAMES if action == "theme" else t.FACADE_NAMES
        now = g.theme if action == "theme" else g.facade
        self._text(rx + 3, ry + 1, t.LOOK_LABEL[action], c.LBLUE)
        self._text(rx + 3, ry + 13, names[now][0][:5], c.WHITE)
        self._text(rx + 3, ry + 25, t.LOOK_CHANGE, c.YELLOW)

    def _draw_look(self):
        b, g, f = self._look_buttons(), self.game, self.font.font
        what, opt = self.look["what"], self.look["option"]
        names = t.THEME_NAMES if what == "theme" else t.FACADE_NAMES
        uikit.button(b["back"], t.BTN_BACK, f, "tab")
        uikit.button(b["prev"], "<", f, "normal")
        uikit.button(b["next"], ">", f, "normal")
        mid = (b["prev"][0] + 20, 0, b["next"][0] - b["prev"][0] - 22, 0)
        self._center_text(mid, b["back"][1], t.LOOK_LABEL[what], c.LBLUE)
        self._center_text(mid, b["back"][1] + 13, names[opt][0], c.WHITE)
        match = g.theme_matches_option(opt) if what == "theme" else g.location in c.FACADES[opt]["stages"]
        if opt != "standard":
            self._center_text(mid, b["back"][1] + 26, t.LOOK_MATCH if match else t.LOOK_PLAIN,
                              c.LIME if match else c.GRAY)
        cost = self._look_cost()
        if cost is None:
            uikit.button(b["ok"], t.LOOK_NOW, f, "disabled")
        else:
            armed = self.armed == "look"
            style = "armed" if armed else ("primary" if cost <= g.funds else "disabled")
            uikit.button(b["ok"], t.BTN_AGAIN if armed else t.yen_short(cost), f, style)

    def _draw_decor(self):
        x, y, _, _ = self.rect()
        kind = self.game.decor[self.decor_index]["kind"]
        _decor_icon(kind, x + 14, y + 22)
        self._text(x + 26, y + 10, t.DECOR_NAMES[kind][0], c.WHITE)
        self._text(x + 26, y + 24, t.DECOR_PLACE, c.LBLUE)
        armed = self.armed == "remove"
        uikit.button((x + 180, y + 6, 72, 38), t.BTN_AGAIN if armed else t.DECOR_REMOVE, self.font.font,
                     "armed" if armed else "normal")

    def _draw_place(self):
        p, g, f = self.place, self.game, self.font.font
        b = self._place_buttons()
        ok = self._can(p)
        if p["kind"].startswith("decor:"):
            return self._draw_place_decor(p, b, ok)
        cost = fa.build_cost(p["kind"], p["w"], p["d"])
        uikit.button(b["back"], t.BTN_BACK, f, "tab")
        x, y = b["back"][0] + 40, b["back"][1]
        name = t.FACILITIES[p["kind"]][0]
        uikit.icon(uikit.facility_icon(p["kind"]), x * c.UI_SCALE, y * c.UI_SCALE + 5)
        self._text(x + 8, y + 1, name, c.WHITE)
        cap = fa.capacity(p["kind"], 1, p["w"], p["d"])
        self._text(x, y + 13, t.PLACE_SIZE.format(w=p["w"], n=cap), c.LBLUE)
        price = t.CARD_PRICE.format(cost=t.yen(cost))
        self._text(x, y + 25, price, c.YELLOW if cost <= g.funds else c.PINK)
        running = t.PLACE_RUNNING.format(cost=t.yen(g.running_cost(p["kind"], p["w"], p["d"])))  # 毎月ふえる費用
        self._text(x + self.font.text_width(price) + 3, y + 25, running, c.GRAY)
        fixed = p["side"] == "hall"  # 名物の部屋: 場所も大きさも決まっている
        if fixed and ok:
            self._text(b["w-"][0], b["back"][1] + 1, t.PLACE_LANDMARK, c.LBLUE)
        else:
            uikit.button(b["fit"], t.BTN_FIT, f, "normal" if not fixed else "disabled")
        pushed = ok and not g.can_place(p["kind"], self.empty[0], p["x"], p["side"], p["w"], p["d"])
        for axis, label, value in (() if fixed else (("w", t.PLACE_W, p["w"]),)):
            minus, plus = b[axis + "-"], b[axis + "+"]
            if ok and not pushed:  # 置けない理由・ずれる知らせを出すときは、同じ行の「幅」を出さない
                self._center_text((minus[0], 0, plus[0] + plus[2] - minus[0], 0), minus[1] - 15, label, c.GRAY)
            uikit.button(minus, "-", f)
            uikit.button(plus, "+", f)
            self._center_text((minus[0] + minus[2], 0, plus[0] - minus[0] - minus[2], 0), minus[1] + 4,
                              str(value), c.WHITE)
        style = "armed" if self.armed == "build" else ("primary" if ok and cost <= g.funds else "disabled")
        uikit.button(b["build"], t.BTN_AGAIN if self.armed == "build" else t.BTN_BUILD, f, style)
        if not ok:
            self._text(b["w-"][0], b["back"][1] + 1, self._cant_text(), c.PINK)
        elif pushed:
            self._text(b["w-"][0], b["back"][1] + 1, t.MSG_PUSH_HINT, c.LBLUE)

    def _capacity_to(self, room, fac, step):
        """幅を step マス変えたときの定員（「定員4→6」）。"""
        return t.CARD_CAPACITY_TO.format(a=fac.capacity, b=self.game.capacity_at(room["id"], room["w"] + step))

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
                lines = [name, t.CARD_PRICE.format(cost=t.yen(cost)), f"{dw}×{dd}～"]
            else:
                lines = [name, t.CARD_LOCKED.format(v=c.UNLOCK_RATING[kind]), f"{dw}×{dd}～"]
        elif action.startswith("style:"):
            part = action[6:]
            now, nxt = game.style(self.room_id)[part], game.next_style(self.room_id, part)
            waiting = game.style_waiting(self.room_id, part)  # 熱波師がいない・腕が足りない: いまは効いていない
            lines = [t.CARD_STYLE.format(part=t.STYLE_PARTS[part], now=t.STYLE_NAMES[part][now]),
                     t.CARD_STYLE_WAITING.format(n=waiting) if waiting else t.CARD_STYLE_NEXT.format(name=t.STYLE_NAMES[part][nxt]),
                     t.yen(cost) if cost else "¥0"]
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
                fans = t.CARD_MASTER_FANS.format(n=int(game.fans), limit=game.fans_limit())
                tips = "・".join(t.FANS_TIPS_SHORT[k] for k in game.fans_tips())  # まだ打てる手があれば、それを先に見せる
                last = t.CARD_MASTER_GROW.format(tips=tips) if tips else (
                    t.CARD_MASTER_RENAME if device.can_type() else f"Lv{s['level']}")
                lines = [(t.CARD_MASTER_STAR if game.star_master() else t.CARD_MASTER).format(name=t.master_name(s)),
                         fans, last]
            else:
                lines = [t.CARD_MASTER_NONE, t.CARD_MASTER_HIRE, ""]
        elif action == "info":
            lines = [name, t.CARD_LEVEL.format(level=room["level"], n=fac.capacity),
                     f"{room['w']}×{room['d']} " + t.CARD_WEAR.format(v=round(room["wear"]))]
        elif action == "repair":
            lines = [t.CARD_REPAIR, t.CARD_NO_WEAR if cost is None else t.CARD_PRICE.format(cost=t.yen(cost)),
                     t.CARD_WEAR.format(v=round(room["wear"]))]
        elif action == "upgrade":
            lines = [up_name, t.CARD_MAX if cost is None else t.CARD_PRICE.format(cost=t.yen(cost)),
                     f"Lv{room['level']}" if cost is None else
                     f"Lv{room['level'] + 1} " + t.running_delta(game.change_running(self.room_id, "upgrade") or 0)]
        elif action in ("expand_w", "expand_d"):
            label = t.CARD_EXPAND_W if action == "expand_w" else t.CARD_EXPAND_D
            if cost is None:  # なぜ広げられないかを出す
                lines = [label, t.CARD_NO_ROOM, t.CARD_BLOCK.get(game.expand_block(self.room_id), "")]
            else:
                lines = [label, t.CARD_PRICE.format(cost=t.yen(cost)), self._capacity_to(room, fac, 1)]
        elif action == "shrink_w":
            lines = [t.CARD_SHRINK_W, t.CARD_SHRINK_MIN if cost is None else t.CARD_NO_REFUND,
                     "" if cost is None else self._capacity_to(room, fac, -1)]
        elif action == "move":
            lines = [t.CARD_MOVE, t.CARD_PRICE.format(cost=t.yen(cost)), t.CARD_MOVE_HOW]
        elif action == "sameshi":
            dish = game.sameshi[0] if game.sameshi else None
            lines = [t.SAMESHI_CARD, t.sameshi_name(dish) if dish else t.SAMESHI_CARD_NONE,
                     t.SAMESHI_STAGES[sameshi.stage(dish)] if dish else t.SAMESHI_CARD_OPEN]
        elif action in ("temp_down", "temp_up"):
            water = room["kind"] == "water"
            low, high, step = c.WATER_RANGE if water else c.SAUNA_RANGE
            now = game.water_temp_of(self.room_id) if water else room["temp"]
            new = max(low, min(high, now + (step if action == "temp_up" else -step)))
            label = t.CARD_TEMP_UP if action == "temp_up" else t.CARD_TEMP_DOWN
            lines = [label, t.CARD_TEMP.format(v=now, n=new),
                     t.running_delta(game.change_running(self.room_id, action) or 0) if new != now else ""]
            cost = 0 if new != now else None
        elif action == "stove":
            nxt = game.next_stove(self.room_id)
            lines = [t.CARD_STOVE, t.CARD_STOVE_NEXT.format(name=t.STOVE_NAMES[nxt]) + " " + t.yen(cost),
                     t.CARD_STOVE_NOW.format(name=t.STOVE_NAMES[room["stove"]])]
        elif action == "convert":
            lines = [t.CARD_CONVERT, t.CARD_PRICE.format(cost=t.yen(cost)),
                     t.CARD_CONVERT_TO.format(name=t.FACILITIES[fa.CONVERT[kind]][0])]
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


def _decor_icon(kind, x, y):
    """飾りの小さな絵（部品の座標）。"""
    from view.palette import C
    if kind == "plant":
        pyxel.rect(x - 2, y, 5, 3, C["pot"])
        pyxel.circ(x, y - 2, 2, C["plant1"])
    elif kind == "bench":
        pyxel.rect(x - 3, y - 1, 7, 2, C["deck2"])
        pyxel.rect(x - 3, y + 1, 1, 2, C["deck0"])
        pyxel.rect(x + 3, y + 1, 1, 2, C["deck0"])
    elif kind == "lantern":
        pyxel.rect(x - 2, y - 3, 5, 6, C["red"])
        pyxel.line(x - 2, y, x + 2, y, C["glow"])
    elif kind == "jar":
        pyxel.circ(x, y, 3, C["stone1"])
        pyxel.line(x - 2, y - 2, x + 2, y - 2, C["water2"])
    elif kind == "hats":
        pyxel.rect(x - 4, y - 4, 9, 8, C["cedar2"])  # 板に、サウナハットを 2 つかけてある
        pyxel.tri(x - 3, y + 2, x - 1, y + 2, x - 2, y - 2, C["felt1"])
        pyxel.tri(x + 1, y + 2, x + 3, y + 2, x + 2, y - 2, C["hatred"])
    elif kind == "fan":
        pyxel.circb(x, y - 1, 3, C["metal2"])
        pyxel.line(x - 2, y - 1, x + 2, y - 1, C["water2"])
        pyxel.line(x, y - 3, x, y + 1, C["water2"])
        pyxel.line(x, y + 2, x, y + 4, C["metal2"])
    elif kind == "scale":
        pyxel.rect(x - 3, y + 2, 7, 2, C["metal2"])
        pyxel.circ(x, y - 1, 2, C["text"])
        pyxel.pset(x + 1, y - 2, C["red"])
    elif kind == "milk":
        pyxel.rect(x - 2, y - 1, 4, 5, C["text"])
        pyxel.rect(x - 1, y - 3, 2, 2, C["text"])
        pyxel.rect(x - 1, y - 4, 2, 1, C["red"])
    elif kind == "massage":
        pyxel.rect(x - 3, y - 4, 3, 8, C["sumi2"])
        pyxel.rect(x, y, 4, 4, C["sumi2"])
        pyxel.rect(x - 2, y - 3, 1, 2, C["accent0"])
    elif kind == "vihta":
        pyxel.line(x, y - 4, x, y - 2, C["cedar1"])
        pyxel.tri(x - 3, y + 3, x + 3, y + 3, x, y - 2, C["plant1"])
    else:  # のぼり
        pyxel.line(x - 2, y - 4, x - 2, y + 3, C["metal1"])
        pyxel.rect(x - 1, y - 4, 3, 6, C["noren1"])
