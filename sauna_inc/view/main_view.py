"""メイン画面: 敷地・施設・HUD・操作バーの描画と、タップの処理。"""

import pyxel

import audio
import const as c
import text_ja as t
from sim import goals, judging
from view import rooms, sprites
from view.layout import Layout, hit
from view.focus import Focus
from view.manage import Manage
from view.panel import Panel


_ERROR_MESSAGES = (t.MSG_NO_FUNDS, t.MSG_CANNOT_DEMOLISH, t.MSG_LOAN_LIMIT, t.MSG_NO_LOAN,
                   t.MSG_EVENT_NO_STAFF, t.MSG_EVENT_BUSY)
_GOOD_ENDINGS = ("完成！", "増設！", "できた！")
CONFIRM_FRAMES = 90   # 「もう一度タップ」を待つ長さ
TOAST_FRAMES = 75
GOAL_SWITCH_FRAMES = 90  # 操作バーで「業態と順位」と「いまの目標」を切り替える間隔


class MainView:
    def __init__(self, game, screen_w, font):
        self.game = game
        self.font = font
        self.lay = Layout(screen_w)
        self.floor = 0            # 表示している階
        self.selected = None      # 選択中の区画（階をまたいだ通し番号）
        self.speed_index = 0
        self.message = None       # 画面に一時的に出す知らせ
        self.message_until = 0
        self.confirm = None       # (ボタン名, 期限のフレーム): 1 回押されて確定待ち
        self.overlay = None       # "win" / "over" / "ceremony" / "ending": 画面全体に重ねる知らせ
        self.overlay_data = None  # ceremony なら発表の結果、ending ならエンディングのキー
        self.overlay_queue = []   # 重ねる順番を待っている知らせ [(種類, データ)]
        self.popups = []          # [x, y, 文, 色, 残りフレーム, 階]
        self.panel = Panel(game, self.lay, font, self.flash)
        self.manage = Manage(game, self.lay, font, self.flash)
        self.focus = Focus(game, self.lay, font)

    @property
    def speed(self):
        """1 フレームに進めるティック数。パネルや知らせを開いている間は止まる。"""
        if self.panel.is_open or self.manage.is_open or self.overlay:
            return 0
        return c.SPEEDS[self.speed_index]

    # --- 入力 ---------------------------------------------------------
    def tap(self, px, py):
        """タップを処理する。最初からやり直すときだけ "restart" を返す。"""
        lay = self.lay
        if self.overlay:
            if hit(self._overlay_button(), px, py):
                kind = self.overlay
                self.overlay, self.overlay_data = self.overlay_queue.pop(0) if self.overlay_queue else (None, None)
                return "restart" if kind == "over" else None
            return None
        if self.manage.is_open:
            return self.manage.tap(px, py)
        if self.panel.tap(px, py):
            return None
        if hit(lay.btn_speed, px, py):
            self.speed_index = (self.speed_index + 1) % len(c.SPEEDS)
        elif hit(lay.btn_manage, px, py):
            self._close_panels()
            self.manage.open()
        elif hit(lay.btn_event, px, py):
            self._tap_event()
        elif hit(lay.btn_floor, px, py):
            self._tap_floor()
        elif not self.panel.is_open and self.focus.pick(px, py, self.floor):
            self.selected = None
        else:
            self.focus.close()
            local = lay.lot_at(px, py)  # 区画の外なら選択解除
            if local is None:
                self.selected = None
                self.panel.close()
            else:
                self.selected = self.floor * c.LOTS_PER_FLOOR + local
                self.panel.open(self.selected)
        return None

    def _confirmed(self, name, prompt):
        """2 タップで確定するボタン。1 回目は確認を出して False、期限内の 2 回目で True。"""
        if self.confirm and self.confirm[0] == name and pyxel.frame_count < self.confirm[1]:
            self.confirm = None
            return True
        self.confirm = (name, pyxel.frame_count + CONFIRM_FRAMES)
        self.flash(prompt, CONFIRM_FRAMES)
        return False

    def _tap_event(self):
        g = self.game
        if g.boost is not None:
            self.flash(t.MSG_EVENT_BUSY)
        elif g.staff["aufguss"] is None:
            self.flash(t.MSG_EVENT_NO_STAFF)
        elif g.event_wait:
            self.flash(t.MSG_EVENT_WAIT.format(n=g.event_wait))
        elif g.funds < c.AUFGUSS_EVENT["cost"]:
            self.flash(t.MSG_NO_FUNDS)
        elif self._confirmed("event", t.MSG_EVENT_CONFIRM):
            g.hold_event()

    def _tap_floor(self):
        g = self.game
        if g.has_2f:
            self._close_panels()
            self.floor = 1 - self.floor
        elif g.funds < c.SECOND_FLOOR_COST:
            self.flash(t.MSG_FLOOR_CONFIRM.split(" もう")[0] + " " + t.MSG_NO_FUNDS)
        elif self._confirmed("floor", t.MSG_FLOOR_CONFIRM) and g.buy_second_floor():
            self._close_panels()
            self.floor = 1
            self.flash(t.MSG_FLOOR_BUILT)

    def _close_panels(self):
        self.selected = None
        self.panel.close()
        self.focus.close()

    def flash(self, text, frames=TOAST_FRAMES):
        if text in _ERROR_MESSAGES:
            audio.play("error")
        elif text.endswith(_GOOD_ENDINGS):
            audio.play("build")
        self.message = text
        self.message_until = pyxel.frame_count + frames

    def on_events(self, events):
        """sim で起きたことを画面の演出にする。"""
        for kind, x, y, amount in events:
            if kind == "pay":
                # 同じ階の金額表示は 1 つだけ。速度を上げても重なって読めなくならないように
                floor = 1 if any(cu.floor == 1 and abs(cu.x - x) < 1 and abs(cu.y - y) < 1
                                 for cu in self.game.customers) else 0
                self.popups = [p for p in self.popups if p[3] != c.YELLOW or p[5] != floor]
                self.popups.append([x - 8, y - 8, t.POP_PAY.format(amount=amount), c.YELLOW, 30, floor])
            elif kind == "totonou":
                floor = 1 if any(cu.floor == 1 and abs(cu.x - x) < 1 and abs(cu.y - y) < 1
                                 for cu in self.game.customers) else 0
                self.popups.append([x - 20, y - 12, t.POP_TOTONOU, c.WHITE, 60, floor])
            elif kind == "business":
                self.flash(t.MSG_BUSINESS.format(name=t.BUSINESS[amount]), 90)
            elif kind == "quit":
                self.flash(t.MSG_QUIT.format(role=t.ROLES[amount]), 120)
            elif kind == "low_morale":
                self.flash(t.MSG_LOW_MORALE.format(role=t.ROLES[amount]), 120)
            elif kind == "breakdown":
                self.flash(t.MSG_BREAKDOWN.format(cost=amount), 120)
            elif kind == "goal":
                reward = next(r for k, _, r in goals.GOALS if k == amount)
                self.flash(t.MSG_GOAL_REWARD.format(reward=reward) if reward else t.MSG_GOAL, 120)
            elif kind == "rank":
                old, new = x, y
                fmt = t.MSG_RANK_UP if new < old else (t.MSG_RANK_DOWN if new > old else t.MSG_RANK_SAME)
                self.flash(fmt.format(old=old, new=new), 120)
            elif kind == "inspector":
                self.flash(t.MSG_INSPECTOR, 150)
            elif kind == "win":
                self._show_overlay("win")
            elif kind == "judging":
                self._show_overlay("ceremony", self.game.judgments[amount])
            elif kind == "ending":
                self._show_overlay("ending", amount)

    def _show_overlay(self, kind, data=None):
        self._close_panels()
        self.manage.close()
        if self.overlay:
            self.overlay_queue.append((kind, data))
        else:
            self.overlay, self.overlay_data = kind, data

    def show_game_over(self):
        self.overlay_queue.clear()
        self.overlay = None
        self._show_overlay("over")

    # --- 描画 ---------------------------------------------------------
    def draw(self):
        if self.manage.is_open:
            showing = self.message and pyxel.frame_count < self.message_until
            return self.manage.draw(self.message if showing else None)
        pyxel.cls(c.TEAL)
        self._draw_ground()
        self._draw_corridor()
        for i in self._floor_lots():
            kind = self.game.lots[i]
            x, y, w, h = self.lay.lot(i)
            if kind is None:
                rooms.empty(x, y, w, h, i)
            else:
                rooms.DRAWERS[kind](x, y, w, h, pyxel.frame_count, self.game.levels[i])
        self._draw_guests()
        self._draw_popups()
        if self.selected is not None:
            self._draw_selection(self.selected)
        self._draw_banner()
        self.panel.draw()
        self.focus.draw(self.floor)
        self._draw_hud()
        self._draw_bar()
        self._draw_toast()
        if self.overlay:
            self._draw_overlay()

    def _floor_lots(self):
        first = self.floor * c.LOTS_PER_FLOOR
        return range(first, first + c.LOTS_PER_FLOOR)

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
        if self.floor == 0:
            pyxel.rect(0, y + 3, 3, h - 6, c.RED)  # 入口のマット
        if self.game.has_2f:  # 廊下の右端の階段
            sx = self.lay.ox + c.STAIRS_X
            for k in range(4):
                pyxel.rect(sx + k * 3, y + 2 + k * 2, 3, h - 4 - k * 2, c.GRAY if k % 2 else c.BROWN)
        for i in self._floor_lots():  # 施設と廊下をつなぐ出入口
            kind = self.game.lots[i]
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
        here = [cu for cu in self.game.customers if cu.floor == self.floor]
        for cu in sorted(here, key=lambda cu: cu.y):
            in_water = cu.state == "use" and cu.facility.group in ("water", "bath")
            sprites.draw_guest(ox + round(cu.x), round(cu.y), cu.look, in_water)

    def _draw_popups(self):
        ox = self.lay.ox
        for p in self.popups:
            x, y, text, col, left, floor = p
            x, y = ox + round(x), round(y)
            if floor == self.floor:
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
        self._button(lay.btn_event, t.BTN_EVENT, c.DBLUE if self.game.can_hold_event() else c.NAVY)
        if self.game.has_2f:
            self._button(lay.btn_floor, t.BTN_FLOOR[self.floor], c.PURPLE if self.floor else c.DBLUE)
        else:
            self._button(lay.btn_floor, t.BTN_ADD_FLOOR, c.NAVY)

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
        g = self.game
        # 「業態と順位」「いまの目標」「ムシュランまでの残り」を順に切り替えて出す
        shown = [(t.BAR_RANK.format(business=t.BUSINESS[g.business], rank=g.rank), c.LIME)]
        goal = goals.current(g)
        if goal:
            shown.append((t.GOALS[goal[0]], c.YELLOW))
        if g.years_left > 1:
            shown.append((t.BAR_DEADLINE.format(n=g.years_left), c.PINK))
        elif g.years_left == 1:
            shown.append((t.BAR_DEADLINE_LAST, c.PINK))
        if self.panel.is_open:
            text, col = self.panel.description(), c.WHITE
        else:
            text, col = shown[(pyxel.frame_count // GOAL_SWITCH_FRAMES) % len(shown)]
        self._text(mx + (mw - self.font.text_width(text)) // 2, my + 3, text, col)

    def _draw_banner(self):
        """開催中のイベントを上に出す（ムービーの「熱波師イベント開催中！」）。"""
        boost = self.game.boost
        if boost is None:
            return
        text = t.EVENTS[boost["name"]]
        tw = self.font.text_width(text)
        x = self.lay.ox + (c.CORE_W - tw) // 2
        pyxel.rect(x - 4, c.HUD_H + 1, tw + 8, 13, c.RED)
        pyxel.rectb(x - 4, c.HUD_H + 1, tw + 8, 13, c.WHITE)
        self._text(x, c.HUD_H + 2, text, c.WHITE)

    def _draw_toast(self):
        if not self.message or pyxel.frame_count >= self.message_until:
            return
        tw = self.font.text_width(self.message)
        x = self.lay.ox + (c.CORE_W - tw) // 2
        # パネルが下に出ているときは上、それ以外は操作バーのすぐ上に出す
        bottom_panel = (self.panel.is_open and self.panel.rect()[1] > c.HUD_H) or \
                       (self.focus.is_open and self.focus.rect()[1] > c.HUD_H)
        y = c.HUD_H + 16 if bottom_panel else c.BAR_Y - 15
        pyxel.rect(x - 4, y - 1, tw + 8, 13, c.NAVY)
        pyxel.rectb(x - 4, y - 1, tw + 8, 13, c.PINK)
        self._text(x, y, self.message, c.PINK)

    # --- 画面全体に重ねる知らせ（1 位 / 倒産 / ムシュランの発表 / エンディング）------
    def _overlay_rect(self):
        if self.overlay == "ceremony":
            return self.lay.ox + 8, 12, 240, 120
        if self.overlay == "ending":
            return self.lay.ox + 12, 30, 232, 84
        return self.lay.ox + 28, 30, 200, 84

    def _overlay_button(self):
        x, y, w, h = self._overlay_rect()
        if self.overlay == "ceremony":
            return x + 10, y + h - 22, 96, 18
        return x + (w - 100) // 2, y + h - 24, 100, 18

    def _draw_overlay(self):
        g = self.game
        x, y, w, h = self._overlay_rect()
        good = self.overlay in ("win", "ceremony", "ending")
        frame = c.YELLOW if good else c.RED
        pyxel.rect(x, y, w, h, c.BLACK)
        pyxel.rectb(x, y, w, h, frame)
        pyxel.rectb(x + 2, y + 2, w - 4, h - 4, frame)
        label = t.WIN_CONTINUE
        if self.overlay == "ceremony":
            self._draw_ceremony(x, y, w, h, self.overlay_data)
        else:
            if self.overlay == "win":
                tx, ty = x + 14, y + 12  # トロフィー
                pyxel.rect(tx, ty, 14, 10, c.YELLOW)
                pyxel.rect(tx - 3, ty + 1, 3, 5, c.ORANGE)
                pyxel.rect(tx + 14, ty + 1, 3, 5, c.ORANGE)
                pyxel.rect(tx + 5, ty + 10, 4, 4, c.ORANGE)
                pyxel.rect(tx + 2, ty + 14, 10, 3, c.YELLOW)
                title, sub = t.WIN_TITLE, t.WIN_SUB.format(business=t.BUSINESS[g.business])
            elif self.overlay == "ending":
                title, sub = t.ENDINGS[self.overlay_data]
                for i in range(3):
                    self._hat(x + 8 + i * 18, y + 6, c.YELLOW if i < g.best_hats else c.NAVY)
                self._text(x + (w - self.font.text_width(t.ENDING_NOTE)) // 2, y + 44, t.ENDING_NOTE, c.GRAY)
            else:
                title, label = t.OVER_TITLE, t.OVER_RETRY
                sub = t.OVER_SUB.format(year=g.year, season=t.SEASONS[g.season], rank=g.rank)
            cx = x + w // 2 + (12 if self.overlay == "win" else 0)
            self._text(cx - self.font.text_width(title) // 2, y + 12, title, c.YELLOW if good else c.PINK)
            self._text(cx - self.font.text_width(sub) // 2, y + 28, sub, c.WHITE)
        bx, by, bw, bh = self._overlay_button()
        pyxel.rect(bx, by, bw, bh, c.DBLUE)
        pyxel.rectb(bx, by, bw, bh, c.LBLUE)
        self._text(bx + (bw - self.font.text_width(label)) // 2, by + 4, label, c.WHITE)

    @staticmethod
    def _hat(x, y, col):
        """サウナハット（16×13）: 丸いフェルトの山と、広いつば。"""
        pyxel.circ(x + 8, y + 5, 5, col)
        pyxel.rect(x + 3, y + 5, 11, 5, col)
        pyxel.rect(x, y + 10, 16, 3, col)
        pyxel.pset(x + 8, y, c.WHITE if col == c.YELLOW else col)  # てっぺんのつまみ

    def _draw_ceremony(self, x, y, w, h, result):
        title = t.CEREMONY_TITLE.format(n=result["year"])
        self._text(x + (w - self.font.text_width(title)) // 2, y + 6, title, c.YELLOW)
        bar_w = 60
        for i, key in enumerate(judging.ASPECTS):  # 観点ごとの点（各 20 点満点）
            ry = y + 22 + i * 12
            score = result["scores"][key]
            self._text(x + 8, ry, t.ASPECTS[key], c.WHITE)
            pyxel.rect(x + 32, ry + 2, bar_w, 7, c.NAVY)
            pyxel.rect(x + 32, ry + 2, bar_w * score // c.ASPECT_MAX, 7,
                       c.YELLOW if score >= c.AWARD_ASPECT else c.LBLUE)
            self._text(x + 36 + bar_w, ry, str(score), c.WHITE)
        self._text(x + 10, y + 84, t.CEREMONY_TOTAL.format(total=result["total"]), c.WHITE)

        rx = x + 116
        for i in range(3):
            self._hat(rx + i * 20, y + 22, c.YELLOW if i < result["hats"] else c.NAVY)
        hats = t.CEREMONY_HATS.format(n=result["hats"]) if result["hats"] else t.CEREMONY_NO_HAT
        self._text(rx, y + 40, hats, c.YELLOW if result["hats"] else c.GRAY)
        awards = result["awards"] or [None]
        for i, key in enumerate(awards):
            text, col = (t.AWARDS[key], c.LIME) if key else (t.CEREMONY_NO_AWARD, c.GRAY)
            self._text(rx, y + 56 + i * 11, text, col)
