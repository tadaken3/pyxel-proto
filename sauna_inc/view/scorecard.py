"""店の評価カード（上の帯の★をタップ）: 3 つのタブ。部品の座標（256×144）で描く。

やること: 今やるべきこと（いちばん重い減点・いちばん低い観点・いちばん待たせている部屋など）
評価: 観点ごとの点と上げ方、減点のもとと直し方
数字: 経営の数字（先月の利益・客単価・常連・入浴料と目安など）
"""

import const as c
import text_ja as t
from sim import scorecard
from view import gfx as ui
from view import uikit
from view.layout import hit

ROW = 8          # 観点 1 行の高さ
MROW = 10        # 減点のもと 1 行の高さ
MINUS_ROWS = 4   # 減点のもとは重いものから 4 件


class Scorecard:
    def __init__(self, game, lay, font):
        self.game, self.lay, self.font = game, lay, font
        self.is_open = False
        self.selected = None   # ("aspect", キー) / ("minus", キー)
        self.tab = "todo"
        self.quote = 0           # 迷言のタブでえらんでいる行
        self.share_quote = None  # シェアを押した迷言 [キー, ★]（メイン画面が拾う）
        self.go = None           # やることの行をタップ: 直せるところ（sim/scorecard.fix_place。メイン画面が拾う）

    def open(self):
        self.is_open, self.tab = True, "todo"
        weak = scorecard.weakest(self.game)
        minus = scorecard.minus(self.game, MINUS_ROWS)
        if minus:
            self.selected = ("minus", minus[0][0])
        elif weak:
            self.selected = ("aspect", weak)
        else:
            self.selected = None

    def close(self):
        self.is_open = False

    def rect(self):
        return self.lay.ox + 6, c.HUD_H + 2, c.CORE_W - 12, c.BAR_Y - c.HUD_H - 4

    def _close_button(self):
        x, y, w, h = self.rect()
        return x + w - 40, y + 3, 36, 13

    def _tab_button(self, i):
        x, y, w, h = self.rect()
        return x + 4 + i * 39, y + 3, 38, 13  # 5 つ（やること・できること・評価・数字・迷言）

    def _aspect_row(self, i):
        x, y, w, h = self.rect()
        return x + 4, y + 26 + i * ROW, 118, ROW

    def _todo_row(self, i):
        x, y, w, h = self.rect()
        return x + 6, y + 30 + i * 22, w - 12, 21

    def _minus_row(self, i):
        x, y, w, h = self.rect()
        return x + 128, y + 26 + i * MROW, w - 132, MROW

    def tap(self, px, py):
        """カードの上のタップは、ここで受けて True。"""
        if not self.is_open:
            return False
        if hit(self._close_button(), px, py) or not hit(self.rect(), px, py):
            self.close()
            return True
        for i, (key, _) in enumerate(t.SCORE_TABS):
            if hit(self._tab_button(i), px, py):
                self.tab = key
                return True
        if self.tab == "quotes":
            for i in range(len(self._quotes())):
                if hit(self._quote_row(i), px, py):
                    self.quote = i
            if self._quotes() and hit(self._quote_share(), px, py):
                self.share_quote = self._quotes()[min(self.quote, len(self._quotes()) - 1)]
            return True
        if self.tab == "todo":
            for i, (kind, key, _) in enumerate(scorecard.todo(self.game)):
                if hit(self._todo_row(i), px, py):
                    place = scorecard.fix_place(self.game, kind, key)
                    if place[0] == "score":  # 直す場所がない: 評価のタブで上げ方を見せる
                        self.tab = "score"
                        self.selected = ("aspect" if kind == "aspect" else "minus", place[1])
                    else:
                        self.go = place
            return True
        if self.tab != "score":
            return True
        from sim import judging
        for i, key in enumerate(judging.ASPECTS):
            if hit(self._aspect_row(i), px, py):
                self.selected = ("aspect", key)
        for i, (key, _, _) in enumerate(scorecard.minus(self.game, MINUS_ROWS)):
            if hit(self._minus_row(i), px, py):
                self.selected = ("minus", key)
        return True

    def _text(self, x, y, s, col):
        ui.text(x, y, s, col, self.font)

    def _quotes(self):
        return list(reversed(self.game.quotes))[:5]  # 新しいものから 5 つ

    def _quote_row(self, i):
        x, y, w, h = self.rect()
        return x + 6, y + 30 + i * 12, w - 12, 12

    def _quote_share(self):
        x, y, w, h = self.rect()
        return x + w - 76, y + h - 20, 70, 16

    def _draw_quotes(self, x, y, w, h):
        self._text(x + 8, y + 18, t.QUOTES_TITLE, c.LBLUE)
        items = self._quotes()
        if not items:
            self._text(x + 8, y + 36, t.QUOTES_NONE[:21], c.GRAY)
            self._text(x + 8, y + 48, t.QUOTES_NONE[21:], c.GRAY)
            return
        self.quote = min(self.quote, len(items) - 1)
        for i, (key, stars) in enumerate(items):
            rx, ry, rw, rh = self._quote_row(i)
            if i == self.quote:
                ui.rect(rx, ry, rw, rh, c.NAVY)
            self._text(rx + 3, ry + 1, "★" + str(stars), c.YELLOW if stars >= 4 else c.PINK)
            self._text(rx + 22, ry + 1, "「" + t.QUOTES[key] + "」", c.WHITE)
        self._text(x + 8, y + h - 16, t.QUOTES_HINT, c.GRAY)
        uikit.button(self._quote_share(), t.QUOTES_SHARE, self.font.font, "normal")

    def _draw_title(self, x, y, w, h):
        """いまの店の称号と、その理由（パネルの下のはし）。"""
        from sim import titles
        name, why = t.TITLES[titles.title(self.game)]
        label = t.SHARE_TITLE.format(title=name)
        self._text(x + 8, y + h - 13, label, c.LIME)
        self._text(x + 12 + self.font.text_width(label), y + h - 13, why, c.GRAY)

    def _draw_todo(self, x, y, w, h):
        from sim import judging  # noqa: F401
        target = scorecard.star_target(self.game)  # 次にめざす★
        if target:
            now = f"{self.game.rating:.1f}"
            if target[1]:
                line = t.STAR_TARGET_UNLOCK.format(now=now, v=target[0], name=t.FACILITIES[target[1]][0])
            else:
                line = t.STAR_TARGET.format(now=now, v=target[0])
            self._text(x + 8, y + 18, line, c.YELLOW)
        items = scorecard.todo(self.game)
        if not items:
            self._text(x + 8, y + 32, t.TODO_NONE, c.LIME)
            return
        for i, (kind, key, value) in enumerate(items):
            bx, by, bw, bh = self._todo_row(i)
            ui.rect(bx, by, bw, bh, c.BLACK)
            ui.rectb(bx, by, bw, bh, c.DBLUE)
            ui.tri(bx + bw - 8, by + 7, bx + bw - 8, by + 13, bx + bw - 4, by + 10, c.LBLUE)  # タップで直すところへ
            if kind == "minus":
                name = t.MINUS_LABELS.get(key) or t.COMMENTS.get(key, key)
                title, note = t.TODO_TITLES["minus"].format(name=name, v=value), t.MINUS_HINTS[key][0]
            elif kind == "aspect":
                title = t.TODO_TITLES["aspect"].format(name=t.ASPECTS[key], v=value)
                note = t.SCORE_HINTS[key][0]
            elif kind == "goal":
                title, note = t.TODO_TITLES["goal"].format(name=t.GOALS[key]), t.GOAL_HINTS.get(key, t.TODO_GOAL_NOTE)
            elif kind == "crowded":
                title = t.TODO_TITLES["crowded"].format(name=t.FACILITIES[key][0], v=value)
                note = t.TODO_CROWDED_NOTE
            else:
                title, note = t.TODO_TITLES["want"].format(name=t.FACILITIES[key][0]), t.FACILITIES[key][1]
            self._text(bx + 5, by + 1, title, c.YELLOW if i == 0 else c.WHITE)
            self._text(bx + 9, by + 11, "> " + note, c.LBLUE)

    def _draw_steps(self, x, y, w, h):
        """できること: 開いた機能にはチェック、次に開くものは名前と条件、その先は「？？？」。右に、★で建てられる施設。"""
        from sim import goals
        rows = goals.steps(self.game)
        self._text(x + 8, y + 19, t.STEPS_TITLE, c.LBLUE)
        self._text(x + 132, y + 19, t.STEPS_FACILITIES, c.LBLUE)
        fy, ky = y + 30, y + 30
        for i, (kind, key, state, need) in enumerate(rows):
            if kind == "feature":
                cx, cy = x + 8, fy
                name = t.FEATURES[key] if state != "later" else t.STEPS_SECRET
                fy += 10
            else:
                cx, cy = x + 132, ky
                name = t.FACILITIES[key][0]
                ky += 10
            if state == "open":  # チェックの印
                ui.line(cx, cy + 5, cx + 2, cy + 7, c.LIME)
                ui.line(cx + 2, cy + 7, cx + 6, cy + 2, c.LIME)
            else:
                ui.rectb(cx, cy + 2, 6, 6, c.GRAY)
            col = c.WHITE if state == "open" else (c.YELLOW if state == "next" else c.GRAY)
            self._text(cx + 10, cy, name, col)
            if kind == "facility" and state != "open":
                self._text(cx + 80, cy, t.STEPS_NEED_RATING.format(v=need), c.YELLOW)
            together = rows[i + 1][:1] + rows[i + 1][2:] == ("feature", "next", need) if i + 1 < len(rows) else False
            if kind == "feature" and state == "next" and not together:  # 条件を、すぐ下の行に（一緒に開くものは、まとめて 1 行）
                self._text(cx + 10, fy, t.STEPS_NEED_GOAL.format(goal=t.GOALS[need]), c.GRAY)
                fy += 10

    def _draw_numbers(self, x, y, w, h):
        rows = scorecard.numbers(self.game)
        col_w = (w - 16) // 2
        for i, (key, value) in enumerate(rows):
            cx = x + 6 + (i // 3) * (col_w + 4)
            cy = y + 24 + (i % 3) * 24
            label, note = t.NUMBERS[key]
            self._text(cx, cy, label, c.GRAY)
            if value is None:
                text, col = t.NUMBERS_NONE, c.GRAY
            elif key == "price":
                text, col = f"{t.yen(value[0])} / {t.yen(value[1])}", (c.PINK if value[0] > value[1] * 1.1 else c.WHITE)
            elif key == "per_day":
                text, col = f"{value:,}{note}", c.WHITE
            elif key == "regulars":
                text, col = f"{value}%", c.WHITE
            else:
                text = t.yen(value)
                col = c.PINK if (key in ("profit", "profit3") and value < 0) else c.WHITE
            self._text(cx + col_w - 2 - self.font.text_width(text), cy + 8, text, col)
            ui.line(cx, cy + 16, cx + col_w - 2, cy + 16, c.DBLUE)

    def draw(self):
        if not self.is_open:
            return
        g = self.game
        x, y, w, h = self.rect()
        uikit.panel((x, y, w, h), border="gold")
        for i, (key, label) in enumerate(t.SCORE_TABS):
            uikit.button(self._tab_button(i), label, self.font.font, "tab_on" if key == self.tab else "tab")
        uikit.button(self._close_button(), t.SCORE_CLOSE, self.font.font, "primary")
        if self.tab == "todo":
            self._draw_title(x, y, w, h)
            return self._draw_todo(x, y, w, h)
        if self.tab == "steps":
            return self._draw_steps(x, y, w, h)
        if self.tab == "numbers":
            return self._draw_numbers(x, y, w, h)
        if self.tab == "quotes":
            return self._draw_quotes(x, y, w, h)
        # 左: 観点ごとの点（いちばん新しい発表）
        sub = t.SCORE_LAST.format(n=len(g.judgments)) if g.judgments else t.SCORE_BEFORE
        self._text(x + 6, y + 15, sub, c.GRAY)
        for i, (key, value) in enumerate(scorecard.aspects(g)):
            rx, ry, rw, rh = self._aspect_row(i)
            chosen = self.selected == ("aspect", key)
            if chosen:
                ui.rect(rx - 2, ry - 1, rw + 2, rh, c.NAVY)
            self._text(rx, ry, t.ASPECTS[key], c.YELLOW if chosen else c.WHITE)
            frac = 0 if value is None else value / c.ASPECT_MAX
            style = "gold" if value is not None and value >= c.AWARD_ASPECT else "ui3"
            uikit.bar((rx + 30, ry + 2, 64, 4), frac, style)
            self._text(rx + 100, ry, "-" if value is None else str(value),
                       c.GRAY if value is None else (c.PINK if value < c.COMMENT_LOW else c.WHITE))
        # 右: 減点のもと
        mx = x + 128
        self._text(mx, y + 15, t.SCORE_MINUS, c.PINK)
        items = scorecard.minus(g, MINUS_ROWS)
        if not items:
            self._text(mx, y + 26, t.SCORE_MINUS_NONE, c.LIME)
        for i, (key, amount, _) in enumerate(items):
            rx, ry, rw, rh = self._minus_row(i)
            chosen = self.selected == ("minus", key)
            if chosen:
                ui.rect(rx - 2, ry - 1, rw + 2, rh, c.NAVY)
            label = t.MINUS_LABELS.get(key) or t.COMMENTS.get(key, key)
            self._text(rx, ry + 1, label, c.YELLOW if chosen else c.WHITE)
            self._text(rx + rw - 4 - self.font.text_width(amount), ry + 1, amount, c.PINK)
        # 右下: 上げ方
        hy = y + h - 26
        ui.line(mx, hy - 3, x + w - 6, hy - 3, c.DBLUE)
        if self.selected is None:
            self._text(mx, hy, t.SCORE_TAP, c.GRAY)
            return
        kind, key = self.selected
        lines = (t.SCORE_HINTS if kind == "aspect" else t.MINUS_HINTS).get(key, ("", ""))
        for k, line in enumerate(lines):
            self._text(mx, hy + k * 11, line, c.LBLUE if k == 0 else c.WHITE)
