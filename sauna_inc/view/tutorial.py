"""チュートリアル（研修）: 開店直後に、操作を 1 つずつ頼みながらお店の回し方を案内する。

章のデータ（STEPS）と、画面へのかぶせ（見せるところ以外を暗くして、図面のメモ風のカードを出す）。
判定はゲームと画面の状態を見るだけで、sim は変えない。進み具合（index）は app が meta に残す。

研修のあいだは、枠の中（見せるところ）と研修のカードのボタンしか押せない。ほかの所を押したり、
画面を動かしたり拡大したりできると、頼んだ場所がかくれたり、枠が別のものを指したりするため。
章が始まるたびに、画面をはじめの見え方にもどす（MainView.tutorial_reset）。
"""

import pyxel as px

import const as c
import text_ja as t
from sim import goals
from view import iso as isov
from view import uikit
from view.layout import hit
from view.palette import C

STAFF_TAB = 3                     # 経営メニューのタブ（text_ja.TABS の順）
MANAGE_STEPS = ("staff",)         # 経営メニューの中を案内する章
CARD_H = 34
TARGET_WEIGHT = 8                  # カードの置き場所: 見せるところにかぶる広さは、この倍の重さで数える
MIN_SIDE = 6                       # 枠にする四角の、いちばん小さい辺
REST = ("rest", "indoor_rest")    # やすむ部屋（都心は開業時が内気浴。外気浴は屋上）
EXPAND_CARDS = tuple(("expand_w", k) for k in REST)
WATER_CARD = ("build", "water")


# --- 見せるところ（部品の座標の (x, y, w, h)。なければ None）-----------------
def _hud(view):
    return view.lay.ox, 0, c.CORE_W, c.HUD_H


def _msg(view):
    return view.lay.msg_area


def _scene(view):
    return view.lay.ox, c.HUD_H, c.CORE_W, c.BAR_Y - c.HUD_H


def _focus(view):
    return view.focus.rect() if view.focus.is_open else None


def _bounds(view, px0, py0, px1, py1, z=24):
    """平面図の範囲（px）を、画面の部品の座標の四角に。"""
    pts = [view.iso.plan(x, y, h) for x in (px0, px1) for y in (py0, py1) for h in (0, z)]
    if hasattr(view, "to_screen"):  # 拡大しているときは画面の点に
        pts = [view.to_screen(*pt) for pt in pts]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    S = c.UI_SCALE
    return int(min(xs) // S), int(min(ys) // S), int((max(xs) - min(xs)) // S + 1), int((max(ys) - min(ys)) // S + 1)


def _clip(rect, area):
    """2 つの四角の重なり。小さすぎて枠にならなければ None。"""
    if rect is None:
        return None
    x0, y0 = max(rect[0], area[0]), max(rect[1], area[1])
    x1, y1 = min(rect[0] + rect[2], area[0] + area[2]), min(rect[1] + rect[3], area[1] + area[3])
    return (x0, y0, x1 - x0, y1 - y0) if x1 - x0 >= MIN_SIDE and y1 - y0 >= MIN_SIDE else None


def _open_area(view):
    """お店の絵のうち、パネルや客のカードにかくれていない範囲（どちらも上か下の帯）。"""
    top, bottom = c.HUD_H, c.BAR_Y
    for r in (view.panel.rect() if view.panel.is_open else None, view.focus.rect() if view.focus.is_open else None):
        if r is None:
            continue
        if r[1] <= c.HUD_H:
            top = max(top, r[1] + r[3])
        else:
            bottom = min(bottom, r[1])
    return 0, top, view.lay.w, max(0, bottom - top)


def _rest(view):
    """いま見ている階の外気浴（なければ None）。"""
    return next((r for r in view.game.rooms if r["kind"] in REST and r["floor"] == view.floor), None)


def _room_on_screen(view, room):
    """その部屋の、画面に見えている部分。画面の外なら「もどす」ボタン（なければお店の絵ぜんぶ）。"""
    on_screen = _clip(_bounds(view, *isov.room_rect(room)), (0, c.HUD_H, view.lay.w, c.BAR_Y - c.HUD_H))
    if on_screen is None:  # 拡大したり動かしたりして、画面の外にある
        return view._zoom_buttons()["reset"] if getattr(view, "zoom_buttons", False) else _scene(view)
    return _clip(on_screen, _open_area(view))  # パネルにかくれて見えなければ None（枠を出さない）


def _rest_room(view):
    """外気浴の部屋。タップしてパネルを開いたら、その中の「横に広げる」のカード。"""
    room = _rest(view)
    if room is None:  # ほかの階を見ている: 階のボタンへ
        return view.lay.btn_floor if any(r["kind"] in REST for r in view.game.rooms) else None
    panel = view.panel
    if panel.room_id == room["id"]:
        cards = panel._cards()
        found = next((k for k in EXPAND_CARDS if k in cards), None)
        if found is not None:
            card = _clip(panel._card_rect(cards.index(found)), panel._pick_area())
            if card is not None:
                return card
        return panel.rect()
    return _room_on_screen(view, room)


def _guests(view):
    """お店の絵ぜんぶ。客をうすくしているあいだはタップできないので、［客］ボタン。"""
    if getattr(view, "guests_hidden", False) and getattr(view, "zoom_buttons", False):
        return view._zoom_buttons()["guests"]
    return _scene(view)


def _ghost(view):
    """建てる枠（置き場所をえらんでいる部屋）の、画面の上の四角。えらんでいなければ None。"""
    p = getattr(view.panel, "place", None)
    if not p or not hasattr(view, "iso") or p.get("side") is None:
        return None
    y = view.game.place_y(p["side"], p["d"])
    room = dict(x=p["x"], y=y, w=p["w"], d=p["d"])
    return _clip(_bounds(view, *isov.room_rect(room)), (0, c.HUD_H, view.lay.w, c.BAR_Y - c.HUD_H))


def _build_target(view):
    """「建てる」のボタン。一覧を開いたら一覧、枠を出したら空きのあるところ。"""
    if view.panel.place:
        return view.panel.rect()
    if view.panel.empty is not None:
        return view.panel.rect()
    return view.lay.btn_build


def _water_target(view):
    """「建てる」→ 一覧の水風呂のカード → 枠（置き場所）と、押すところを順に見せる。"""
    panel = view.panel
    ghost = _ghost(view)
    if panel.place and ghost is not None:  # 置き場所をえらんでいる: パネルと枠をいっしょに見せる
        rx, ry, rw, rh = panel.rect()
        x0, y0 = min(rx, ghost[0]), min(ry, ghost[1])
        x1, y1 = max(rx + rw, ghost[0] + ghost[2]), max(ry + rh, ghost[1] + ghost[3])
        return x0, y0, x1 - x0, y1 - y0
    if panel.empty is not None and not panel.place:
        cards = panel._cards()
        if WATER_CARD in cards:
            card = _clip(panel._pick_rect(cards.index(WATER_CARD)), panel._pick_area())
            if card is not None:
                return card
    return _build_target(view)


def _staff_target(view):
    """経営 → スタッフ → 清掃の「えらぶ」→ 応募者の「やとう」と、押すところを順に見せる。"""
    m = view.manage
    if not m.is_open:
        return view.lay.btn_manage
    if m.tab != STAFF_TAB:
        return m._tab_rect(STAFF_TAB)
    if m.pick is not None:  # 応募者をえらぶ画面: 全部を見せる
        return view.lay.ox, c.HUD_H, c.CORE_W, c.BAR_Y - c.HUD_H
    return m._staff_buttons(c.STAFF_ROLES.index("clean"))["hire"]


# --- できたかの判定（snap は章を始めたときに取っておいた値）---------------------
def _goal(key):
    """目標（sim/goals.GOALS）と同じ条件で「できた」を決める章。研修で終えたことが、そのまま目標の達成になる。"""
    return lambda v, s: goals.met(v.game, key)


def _has_water(game):
    return bool({"water", "single"} & set(game.kinds))


# 章: (キー, 見せるところ, できたかの判定 or None（「次へ」で進む）, 時間を止めるか, 始めるときに取っておく値)
STEPS = (
    ("ask", None, None, True, None),
    ("welcome", _hud, None, True, None),
    ("award", _hud, None, True, None),
    ("goal", _msg, None, True, None),
    ("water", _water_target, lambda v, s: _has_water(v.game), False, None),
    ("guest", _guests, lambda v, s: v.focus.is_open, False, None),
    ("totonou", _focus, None, True, None),
    ("expand", _rest_room, _goal("chairs"), False, None),    # 目標 1 つめ → スタッフが開く
    ("staff", _staff_target, _goal("cleaner"), False, None),  # 目標 2 つめ
    ("end", None, None, True, None),
)
KEYS = tuple(s[0] for s in STEPS)


class Tutorial:
    def __init__(self, view, index=0, replay=False):
        self.replay = replay  # 経営メニューからのやり直し（いまのお店のまま。水風呂はとりのぞかない）
        self.index = max(0, min(index, len(STEPS) - 1))
        self.done = False
        self.snap = None
        self.placed = False   # 水風呂の枠を、もとの場所に出したか（出し直すたびに 1 回）
        self.pointed = False  # パネルで、頼んだカード（「横に広げる」・水風呂）まで送ったか
        self._begin(view)

    @property
    def key(self):
        return STEPS[self.index][0]

    @property
    def pausing(self):
        return not self.done and STEPS[self.index][3]

    def _begin(self, view):
        if hasattr(view, "tutorial_reset"):  # 画面をはじめの見え方に（前の章で開いたものを閉じる）
            view.tutorial_reset(keep_focus=self.key == "totonou", keep_manage=self.key in MANAGE_STEPS,
                                show=_rest(view) if self.key == "expand" else None)
        take = STEPS[self.index][4]
        self.snap = take(view) if take else None

    def _cannot(self, view):
        """この章の操作が、いまのお店ではできない（研修をやり直したときなど）。飛ばす。"""
        g = view.game
        if self.key == "water":  # 研修のはじめに水風呂をとりのぞいたときだけ
            return not self._lent(g)
        if self.key == "staff":  # もうやとっている・スタッフがまだ開いていない（押せないところは案内しない）
            return goals.met(g, "cleaner") or not goals.is_open(g, "staff")
        if self.key == "expand":  # もう広げてある・休憩所がない・これ以上広げられない
            room = next((r for r in g.rooms if r["kind"] in REST and r["floor"] == 0), None)
            return goals.met(g, "chairs") or room is None or g.expand_cost(room["id"], "w") is None
        return False

    def advance(self, view):
        if self.key == "totonou" and hasattr(view.focus, "close"):  # お客さんの説明を閉じて、画面をあける
            view.focus.close()
        if self.index + 1 >= len(STEPS):
            self.done = True
            return
        if hasattr(view.game, "check_goal"):  # 章でやったことを、すぐ目標に数える（次の章で使う機能を開けておく）
            view.game.check_goal()
        self.index += 1
        if self._cannot(view):
            return self.advance(view)
        self._begin(view)

    def _lent(self, game):
        """開業時の水風呂を、研修で建ててもらうためにとりのぞいている（まだ建てていない）。"""
        return not self.replay and game.month == 0 and not _has_water(game) and game.start_water() is not None

    def accept(self, view):
        """「受ける」: 開業時の水風呂をとりのぞいて（工事費は資金にもどす）、自分で建ててもらう。"""
        view.game.lend_water()
        self.advance(view)

    def finish(self, view=None):
        """やめる・とばす。水風呂を建てる前なら、もとの場所にもどす（とばした人は、いままでどおりの店で始まる）。"""
        if view is not None and self.index <= KEYS.index("water") and self._lent(view.game):
            view.game.return_water()
        self.done = True

    def update(self, view):
        """毎フレーム: 頼んだ操作ができていたら次の章へ。"""
        if self.done:
            return
        if hasattr(view, "panel") and hasattr(view, "floor"):
            self._guide_panel(view)
        check = STEPS[self.index][2]
        if check is not None and check(view, self.snap):
            self.advance(view)

    # --- カード ---------------------------------------------------------
    def _hidden(self, view):
        """カードを出さないとき: 応募者をえらぶ画面は、札とボタンで画面がいっぱい（カードを置く場所がない）。
        水風呂の枠を動かしているあいだも（パネルと下の帯に「動かして、たてる」と出ている）。"""
        if self.key == "water" and view.panel.place:  # 枠を動かしているあいだは、枠がかくれないようにしまう
            return True
        return self.key == "staff" and view.manage.is_open and view.manage.pick is not None

    def _card(self, view):
        """カードは上・下・真ん中のうち、押すところ（見せるところ・開いているパネル・客のカード）にかさならない所に。"""
        target = self._target(view)
        avoid = [r for r in (target, view.panel.rect() if view.panel.is_open else None,
                             view.focus.rect() if view.focus.is_open else None, _ghost(view)) if r]
        x, w = view.lay.ox + 8, c.CORE_W - 16
        top, bottom = c.HUD_H + 3, c.BAR_Y - CARD_H - 3

        def overlap(cy):
            total = 0
            for rx, ry, rw, rh in avoid:
                area = max(0, min(x + w, rx + rw) - max(x, rx)) * max(0, min(cy + CARD_H, ry + rh) - max(cy, ry))
                total += area * (TARGET_WEIGHT if (rx, ry, rw, rh) == target else 1)  # 見せるところは、なるべくかくさない
            return total

        y = min((bottom, top, (top + bottom) // 2), key=overlap)  # 同じなら下、次に上
        return x, y, w, CARD_H

    def _buttons(self, view):
        x, y, w, h = self._card(view)
        by = y + h - 17  # ボタンは右下に横ならび
        if self.key == "ask":
            return {"yes": (x + w - 104, by, 48, 14), "skip": (x + w - 52, by, 48, 14)}
        out = {"skip": (x + w - 52, by, 48, 14)}
        if STEPS[self.index][2] is None:
            out["next"] = (x + w - 104, by, 48, 14)
        if self.key == "end":
            out = {"next": (x + w - 52, by, 48, 14)}
        return out

    def _target(self, view):
        """見せるところ。画面の外にはみ出したぶんは切る。"""
        find, check = STEPS[self.index][1], STEPS[self.index][2]
        if find is None:
            return None
        close = self._menu_close(view)
        if close is not None:  # 関係のないメニューを開いている: 下の画面の場所を指さない
            return close if check is not None else None
        return _clip(find(view), (0, 0, view.lay.w, c.CORE_H))

    def _menu_close(self, view):
        """画面をおおうメニューを開いていて、いまの章がその中の話でなければ、その「とじる」ボタン。"""
        if view.scorecard.is_open:
            return view.scorecard._close_button()
        if view.ads.is_open:
            return view.ads._close_button()
        if view.manage.is_open and self.key not in MANAGE_STEPS:
            return view.manage._close_rect()
        return None

    def panel_side(self, view):
        """パネルと客のカードを上に出すか（True / False）。おまかせなら None。
        外気浴を広げる章で、ほかの部屋のパネルや客のカードを開いたとき、外気浴がかくれない側に出す。"""
        if self.done or self.key != "expand":
            return None
        room, panel = _rest(view), view.panel
        covered = view.focus.is_open or (panel.is_open and panel.room_id != room["id"]) if room is not None else False
        if not covered:
            return None
        x, y, w, h = _bounds(view, *isov.room_rect(room))
        return y + h / 2 > (c.HUD_H + c.BAR_Y) / 2

    def _guide_panel(self, view):
        """外気浴のパネルを開いたら「横に広げる」、建てる一覧を開いたら水風呂のカードが見えるところまで送る（開くたびに 1 回）。"""
        panel = view.panel
        if self.key == "water":
            opened, card = panel.empty is not None and not panel.place, WATER_CARD
        else:
            room = _rest(view) if self.key == "expand" else None
            opened, card = room is not None and panel.room_id == room["id"], ("expand_w", room["kind"]) if room else EXPAND_CARDS[0]
        if opened and not self.pointed:
            panel.point(card)
        self.pointed = opened
        if self.key == "water" and panel.place and not self.placed:  # 枠ははじめ、もとの水風呂の場所（サウナのとなり）に出す
            self.placed = True
            spot = view.game.start_water()
            if spot is not None and panel.place["kind"] == "water" and panel.empty[0] == spot[0] \
                    and view.game.can_build_at("water", *spot):
                panel.place.update(x=spot[1], side=spot[2], w=spot[3], d=spot[4])
        elif not panel.place:
            self.placed = False

    def tap(self, view, tx, ty):
        """カードのボタンなら処理して True。カードの上のタップも、ここで止める。"""
        if self.done or self._hidden(view):
            return False
        b = self._buttons(view)
        if "yes" in b and hit(b["yes"], tx, ty):
            self.accept(view)
        elif "skip" in b and hit(b["skip"], tx, ty):
            self.finish(view)
        elif "next" in b and hit(b["next"], tx, ty):
            self.advance(view)
        elif not hit(self._card(view), tx, ty):
            return False
        return True

    def gate(self, view, tx, ty, sx, sy):
        """研修のカード以外へのタップ（tx, ty は部品の座標、sx, sy は実際の画面の点）。
        "pass": 枠の中なので、ふつうに処理してよい。"done": ここで処理した。"block": 枠の外なので受けない。"""
        target, check = self._target(view), STEPS[self.index][2]
        if target is None or check is None or not hit(target, tx, ty):
            if target is not None and check is not None:
                view.flash(t.TUTORIAL_HINT, 60)
            return "block"
        if self.key == "guest" and target == _scene(view):  # どこをタップしても、いちばん近いお客さんをえらぶ
            view.select_nearest_guest(sx, sy)
            return "done"
        room = _rest(view) if self.key == "expand" else None
        if room is not None and view.panel.room_id != room["id"] and target == _room_on_screen(view, room):
            view.open_room(room["id"])  # 外気浴の中のお客さんではなく、部屋を開く
            return "done"
        return "pass"

    def allows_drag(self, mode):
        """なぞる操作: 建てる枠を動かすのと、建てる一覧をすべらせるのだけ。画面は動かさない。"""
        return mode == "ghost" or (mode == "strip" and self.key == "water")

    def draw(self, view):
        if self.done:
            return
        S = c.UI_SCALE
        target = self._target(view)
        W, H = view.lay.w * S, c.SCREEN_H
        px.dither(0.55)  # 見せるところ以外を暗く
        if target is None:
            px.rect(0, 0, W, H, C["dark0"])
        else:
            x, y, w, h = (v * S for v in target)
            px.rect(0, 0, W, y, C["dark0"])
            px.rect(0, y + h, W, H - y - h, C["dark0"])
            px.rect(0, y, x, h, C["dark0"])
            px.rect(x + w, y, W - x - w, h, C["dark0"])
        px.dither(1.0)
        if target is not None:  # 点線の枠
            x, y, w, h = (v * S for v in target)
            col = C["gold"] if (px.frame_count // 15) % 2 else C["bpline"]
            for k in range(0, w, 6):
                px.line(x + k, y - 2, x + min(k + 3, w), y - 2, col)
                px.line(x + k, y + h + 1, x + min(k + 3, w), y + h + 1, col)
            for k in range(0, h, 6):
                px.line(x - 2, y + k, x - 2, y + min(k + 3, h), col)
                px.line(x + w + 1, y + k, x + w + 1, y + min(k + 3, h), col)
        if self._hidden(view):
            return
        cx, cy, cw, ch = (v * S for v in self._card(view))
        px.rect(cx, cy, cw, ch, C["bp0"])
        px.rectb(cx, cy, cw, ch, C["bpline"])
        px.rectb(cx + 3, cy + 3, cw - 6, ch - 6, C["bp2"])
        font = view.font.font
        step = f"{self.index}/{len(STEPS) - 1}" if self.index else ""
        lines = t.TUTORIAL[self.key]
        for i, line in enumerate(lines):
            px.text(cx + 9, cy + 8 + i * 15, line, C["bpline"] if i == 0 else C["bpdim"], font)
        if step:  # 章の番号は右上
            px.text(cx + cw - 9 - font.text_width(step), cy + 7, step, C["bpdim"], font)
        labels = {"yes": t.TUTORIAL_YES, "skip": t.TUTORIAL_SKIP if self.key != "ask" else t.TUTORIAL_NO,
                  "next": t.TUTORIAL_END if self.key == "end" else t.TUTORIAL_NEXT}
        for name, rect in self._buttons(view).items():
            uikit.button(rect, labels[name], font, "primary" if name in ("yes", "next") else "normal")
