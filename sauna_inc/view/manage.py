"""経営メニュー（全画面）: せってい / 損益 / スタッフ / 銀行。開いている間は時間が止まる。"""

from view import gfx as pyxel

import audio
import const as c
import device
import text_ja as t
from sim import economy as eco
from sim import goals
from sim import sameshi
from view import goods_art
from view import iso as isov
from view import naming
from view import uikit
from view.layout import hit
from view.palette import C

SETTING_ICONS = {"price": "coin", "sauna_temp": "thermo", "water_temp": "water", "bath_temp": "bath",
                 "loyly": "ladle"}

TAB_WIDTHS = (44, 26, 26, 38, 26, 38, 26)  # 料金・温度 / 方針 / 損益 / スタッフ / 銀行 / ブランド / その他
TAB_FEATURES = {"方針": "policy", "スタッフ": "staff", "ブランド": "brand"}  # 目標を進めると開くタブ（sim/goals.FEATURES）
CLOSE_W = 20
BRAND_ROW = 14
GOODS_ROW = 24
GOODS_VIEW_ROW = 16  # グッズの画面の 1 行（2 行の字とボタン）
ROW_H = 16
GOODS_CHART_ROW = 18  # グッズのグラフの 1 品
SAMESHI_ROW = 44  # サ飯の画面の 1 品（4 行の字とボタン）
PL_ROW = 8   # 損益の 1 行（売上 3 行・費用 8 行・利益を 1 画面に収める）
STAFF_ROW_H = 27
TOP = c.HUD_H + 2


class Manage:
    def __init__(self, game, lay, font, flash):
        self.game, self.lay, self.font, self.flash = game, lay, font, flash
        self.is_open = False
        self.tab = 0
        self.fresh = set()   # 目標を進めて開いたばかりで、まだ見ていない機能（黄色い点を出す）
        self.armed = None  # 2 タップで確定するボタン（研修・解雇）のうち、1 回押されたもの
        self.to_title = False  # 「タイトルにもどる」が押された（app が見て処理する）
        self.share_requested = False  # 「お店をシェア」が押された（MainView が見て、閉じてから画像を作る）
        self.show_achievements = False  # 「実績」が押された（app が見て、実績の画面を出す）
        self.show_licenses = False    # 「ライセンス」が押された（app が見て、ライセンスの画面を出す）
        self.replay_tutorial = False  # 「研修」が押された（MainView が見て、研修をはじめからする）
        self.contact_result = None    # 「お問い合わせ」を押した結果（開けた True / だめ False。MainView が見て知らせる）
        self.sound_changed = False    # 音・画面を消さない の設定が変わった（App が見て、保存する）
        self.pick = None              # 応募者をえらんでいる役職（スタッフのタブ）
        self.lot = "normal"           # グッズを仕入れる量（少なめ・ふつう・大量）
        self.goods = False            # グッズの仕入れ・売れ行きの画面を開いている（ブランドのタブ）
        self.goods_view = None        # 大きな見本を出しているグッズ（見本をタップで開く。どこかをタップで閉じる）
        self.guests = False           # 客層の内わけの画面を開いている（方針のタブ）
        self.chart = False            # グッズの画面: 仕入れのかわりに、月ごとの売れた数のグラフを出している
        self.meal = None              # サ飯の画面: None（閉じている）/ "list" / 開発中の {"slot", "main", "taste", "extra"}
        self.bill = False             # 損益のタブ: 先月の損益のかわりに、今月末の支払いの見こみを出している

    def open(self):
        self.is_open, self.armed, self.pick, self.goods, self.meal = True, None, None, False, None
        self.guests, self.goods_view = False, None

    def open_sameshi(self):
        """サ飯の画面を開く（食事処のパネル・『サ飯の開発』のカードから）。"""
        self.open()
        self.meal = "list"

    def close(self):
        self.is_open = False

    # --- 位置 ---------------------------------------------------------
    def _tab_rect(self, i):
        x = self.lay.ox + 2 + sum(TAB_WIDTHS[:i]) + i
        return x, c.BAR_Y, TAB_WIDTHS[i], c.BAR_H

    def _other_buttons(self):
        x = self.lay.ox
        return {"bgm": (x + 150, TOP + 1, 60, 16), "se": (x + 150, TOP + 18, 60, 16), "awake": (x + 150, TOP + 35, 60, 16),
                "share": (x + 68, TOP + 54, 130, 18), "title": (x + 68, TOP + 74, 130, 18),
                "licenses": (x + 202, TOP + 74, 52, 18), "tutorial": (x + 202, TOP + 54, 52, 18),
                # 左の列は「LINEでお問い合わせ」が入る幅（ほかの列より少し広い）
                "achievements": (x + 2, TOP + 54, 62, 18), "contact": (x + 2, TOP + 74, 62, 18)}

    def _close_rect(self):
        return self.lay.ox + c.CORE_W - CLOSE_W - 2, c.BAR_Y, CLOSE_W, c.BAR_H

    def _stepper(self, row):
        """設定 1 行の [−] と [＋]。"""
        x, y = self.lay.ox, TOP + row * ROW_H
        return (x + 110, y, 18, ROW_H), (x + 196, y, 18, ROW_H)

    def _staff_buttons(self, row):
        x, y = self.lay.ox, TOP + row * STAFF_ROW_H
        return {"minus": (x + 100, y + 4, 16, 18), "plus": (x + 162, y + 4, 16, 18),
                "train": (x + 182, y + 1, 42, 24), "fire": (x + 228, y + 1, 26, 24),
                "hire": (x + 182, y + 1, 72, 24)}

    def _pick_buttons(self):
        """応募者をえらぶ画面: もどる と、応募者ごとの札・やとうボタン。"""
        x = self.lay.ox
        cards = [(x + 4 + i * 126, TOP + 18, 122, c.BAR_Y - TOP - 22) for i in range(c.CANDIDATES_MAX)]
        return {"back": (x + 206, TOP + 1, 48, 15), "jobs": (x + 100, TOP + 1, 102, 15), "cards": cards,
                "hire": [(cx + 6, cy + ch - 24, cw - 12, 20) for cx, cy, cw, ch in cards]}

    def _bank_buttons(self):
        x = self.lay.ox
        return (x + 6, TOP + 88, 118, 20), (x + 132, TOP + 88, 118, 20)

    def _shark_buttons(self):
        x = self.lay.ox
        return (x + 150, TOP + 66, 48, 16), (x + 202, TOP + 66, 48, 16)

    # --- 入力 ---------------------------------------------------------
    def tap(self, px, py):
        if self.goods_view:  # グッズの大きな見本: どこをタップしても閉じる
            self.goods_view = None
            return
        if hit(self._close_rect(), px, py):
            return self.close()
        for i in range(len(t.TABS)):
            if hit(self._tab_rect(i), px, py):
                feature = TAB_FEATURES.get(t.TABS[i])
                if feature and not goals.is_open(self.game, feature):  # まだ開いていないタブ
                    return self.flash(t.MSG_FEATURE_LOCKED.format(goal=t.GOALS[goals.needs(feature)]))
                self.tab, self.armed, self.pick, self.goods, self.meal = i, None, None, False, None
                self.guests = False
                self.fresh.discard(feature)
                return
        if self.meal:
            return self._tap_sameshi(px, py)
        (self._tap_settings, self._tap_policy, self._tap_pl, self._tap_staff, self._tap_bank,
         self._tap_brand, self._tap_other)[self.tab](px, py)

    def _pl_button(self):
        """損益のタブ: 先月の損益 ⇄ 今月末の支払い の切りかえ。"""
        return self.lay.ox + 138, TOP + 97, 112, 15

    def _tap_pl(self, px, py):
        if hit(self._pl_button(), px, py):
            self.bill = not self.bill

    # --- 方針（客層・営業時間・マナーのルール）--------------------------
    POLICY_ROWS = ("lean", "hours") + c.RULES

    def _pstep(self, row):
        """方針タブの 1 行の [−] と [＋]（右に一言を出すので、設定タブより左に置く）。"""
        x, y = self.lay.ox, TOP + row * ROW_H
        return (x + 80, y, 18, ROW_H), (x + 152, y, 18, ROW_H)

    def _guests_button(self):
        return self.lay.ox + 204, TOP + len(self.POLICY_ROWS) * ROW_H, 50, 13

    def _guests_back(self):
        return self.lay.ox + 206, TOP + 1, 48, 15

    def _draw_guests(self):
        """どんなお客さんが多かったか（先月。客層と慣れごとの割合・人数・★の平均）。"""
        ox, rep = self.lay.ox, self.game.guest_report()
        self._text(ox + 6, TOP + 3, t.GUESTS_TITLE[rep["month"]].format(n=rep["total"]), c.WHITE)
        self._button(self._guests_back(), t.BTN_BACK)
        if not rep["total"]:
            self._text(ox + 6, TOP + 24, t.GUESTS_EMPTY, c.GRAY)
            return self._text(ox + 6, TOP + 100, self._lean_why(), c.GRAY)
        left = [(t.CUSTOMER_TYPES[k], n, share, stars) for k, n, share, stars in rep["types"]]
        left += [None] + [(t.GUESTS_VISITS[k], n, share, stars) for k, n, share, stars, _ in rep["visits"]]
        right = [(t.SKILLS[k], n, share, stars) for k, n, share, stars in rep["skills"]]
        for x, rows in ((ox + 6, left), (ox + 134, right)):  # 左: 客層と 新規・リピーター、右: 慣れ
            y = TOP + 19
            for row in rows:
                if row is None:
                    y += 5
                    continue
                name, n, share, stars = row
                self._text(x, y, name, c.WHITE if n else c.GRAY)
                uikit.bar((x + 42, y + 2, 34, 6), share, "gold")
                self._text(x + 79, y, f"{round(share * 100)}%", c.YELLOW if n else c.GRAY)
                if n:
                    self._text(x + 100, y, t.GUESTS_STARS.format(v=stars), c.LIME if stars >= 4 else (c.WHITE if stars >= 3 else c.PINK))
                y += 11
        for i, (k, n, _, _, back) in enumerate(rep["visits"]):  # リピーターになるハードル: また来たいと思った割合
            if n:
                self._text(ox + 134, TOP + 68 + i * 11, t.GUESTS_BACK[k].format(v=round(back * 100), n=c.RETURN_STARS[k]),
                           c.LIME if back >= 0.5 else c.PINK)
        y = TOP + 96
        self._text(ox + 6, y + 3, self._lean_why(), c.GRAY)

    def _lean_why(self):
        """客層がかたむいている理由（効き目の大きいものから 3 つ）。"""
        g = self.game
        lean = g.guest_lean()
        if abs(lean) <= c.LEAN_NAME:
            return t.LEAN_WHY_NONE
        parts = sorted((p for p in g.guest_lean_parts() if p[2] * lean > 0), key=lambda p: -abs(p[2]))[:3]
        return t.LEAN_WHY.format(name=t.LEAN_NAMES[2 if lean > 0 else 0],
                                 parts="・".join(t.LEAN_PARTS[k].format(v=v) for k, v, _ in parts))

    def _tap_policy(self, px, py):
        g = self.game
        if self.guests:
            if hit(self._guests_back(), px, py):
                self.guests = False
            return
        if hit(self._guests_button(), px, py):
            self.guests = True
            return
        for row, name in enumerate(self.POLICY_ROWS):
            minus, plus = self._pstep(row)
            if name == "lean":  # 客層のかたむきは、見るだけ（店の中身で決まる）
                continue
            if name == "hours":
                step = -1 if hit(minus, px, py) else (1 if hit(plus, px, py) else 0)
                if step:
                    g.change_hours(step)
            elif hit((minus[0], minus[1], plus[0] + plus[2] - minus[0], ROW_H), px, py):
                g.toggle_rule(name)

    def _draw_policy(self):
        g, ox = self.game, self.lay.ox
        if self.guests:
            return self._draw_guests()
        for row, name in enumerate(self.POLICY_ROWS):
            y = TOP + row * ROW_H
            minus, plus = self._pstep(row)
            if name == "lean":  # 左がビギナー寄り、右がガチ勢寄り
                lean = g.guest_lean()
                i = 0 if lean < -c.LEAN_NAME else (2 if lean > c.LEAN_NAME else 1)
                self._text(ox + 6, y + 3, t.LEAN_LABEL, c.WHITE)
                uikit.bar((minus[0], y + 5, plus[0] + plus[2] - minus[0], 6), (lean + 1) / 2, "gold")
                self._text(ox + 176, y + 3, t.LEAN_NAMES[i] + t.LEAN_HINTS[i], c.YELLOW)
                continue
            if name == "hours":
                label, value, hint = t.HOURS_LABEL, t.HOURS_NAMES[g.hours], t.HOURS_HINTS[g.hours]
                self._text(ox + 6, y + 3, label, c.WHITE)
                self._button(minus, "-")
                self._button(plus, "+")
                self._center((ox + 98, y, 54, ROW_H), value, c.YELLOW)
            else:
                on = g.rules[name]
                off_on = t.RULE_STATES.get(name, (t.OFF, t.ON))
                self._text(ox + 6, y + 3, t.RULE_NAMES[name], c.WHITE)
                self._button((minus[0], minus[1] + 1, plus[0] + plus[2] - minus[0], ROW_H - 2), off_on[on],
                             enabled=on)
                hint = t.RULE_HINTS[name]
            if hint:
                self._text(ox + 176, y + 3, hint, c.GRAY)
        y = TOP + len(self.POLICY_ROWS) * ROW_H + 2  # いまのマナー
        self._text(ox + 6, y, t.MANNERS_LABEL.format(v=round(g.manners)), c.WHITE)
        m = g.manners / 100
        uikit.bar((ox + 60, y + 2, 136, 6), m, "lime" if m >= 0.6 else ("gold" if m >= 0.4 else "red"))
        self._button(self._guests_button(), t.GUESTS_OPEN)

    # --- ブランド（店名・ロゴ・グッズ）-----------------------------------
    def _brand_buttons(self, row):
        x, y = self.lay.ox, TOP + 30 + row * BRAND_ROW
        return (x + 46, y, 14, BRAND_ROW - 1), (x + 106, y, 14, BRAND_ROW - 1)

    def _name_button(self):
        return self.lay.ox + 34, TOP + 14, 64, 13

    def _tap_brand(self, px, py):
        g = self.game
        if self.goods:
            return self._tap_goods(px, py)
        if device.can_type() and hit(self._name_button(), px, py):
            note = naming.ask_name(g)
            if note:
                self.flash(note)
            return
        for row, (part, _) in enumerate(t.BRAND_PARTS):
            minus, plus = self._brand_buttons(row)
            if hit(minus, px, py):
                g.change_brand(part, -1)
            elif hit(plus, px, py):
                g.change_brand(part, 1)
        if hit(self._goods_open_button(), px, py):
            self.goods, self.armed = True, None
        for row, item in enumerate(c.GOODS_ORDER):  # 見本をタップ: 大きな絵で見る
            if hit(self._goods_icon_rect(row), px, py):
                self.goods_view = item

    def _goods_icon_rect(self, row):
        """見本をタップできる範囲（見本と名前）。ブランドのタブと、仕入れの画面でちがう。"""
        if self.goods:
            return self.lay.ox + 4, TOP + 31 + row * GOODS_VIEW_ROW, 66, GOODS_VIEW_ROW
        return self.lay.ox + 130, TOP + 2 + row * 20, 122, 19

    def _draw_goods_view(self):
        """グッズの大きな見本: 自分の店の色とロゴで作ったドット絵と、売値・人気の客層・在庫。"""
        g, ox, item, S = self.game, self.lay.ox, self.goods_view, c.UI_SCALE
        rect = (ox + 30, TOP + 6, 196, 94)
        uikit.panel(rect, border="gold")
        x, y = rect[0] + 6, rect[1] + 6
        pyxel.rect(x, y, 82, 82, C["wall2"])           # 生成りの台紙（暗い色の品でも形が見える）
        pyxel.rectb(x, y, 82, 82, C["ui3"])
        goods_art.draw(item, g.brand, (x + 9) * S, (y + 9) * S, 2)
        tx = x + 90
        self._text(tx, y + 2, t.GOODS_ART_BY.format(shop=isov.store_name(g)), c.LBLUE)
        self._text(tx, y + 13, t.GOODS_NAMES[item], c.YELLOW)
        self._text(tx, y + 30, t.GOODS_ART_PRICE.format(price=c.GOODS[item]["price"]), c.WHITE)
        self._text(tx, y + 41, t.GOODS_STOCK.format(n=f"{g.stock[item]:,}"), c.WHITE if g.stock[item] else c.GRAY)
        self._text(tx, y + 52, t.GOODS_FANS[item], c.LIME)
        self._text(tx, y + 72, t.GOODS_ART_CLOSE, c.GRAY)

    def _goods_open_button(self):
        return self.lay.ox + 132, TOP + 88, 122, 20

    def _goods_buttons(self):
        """グッズの画面: もどる・グラフ、仕入れる量の 3 つ、品ごとの発注と毎月の発注。"""
        x = self.lay.ox
        rows = [TOP + 32 + row * GOODS_VIEW_ROW for row in range(len(c.GOODS_ORDER))]
        return {"back": (x + 206, TOP + 1, 48, 15), "chart": (x + 156, TOP + 1, 48, 15),
                "lots": [(x + 52 + i * 34, TOP + 17, 33, 13) for i in range(len(c.GOODS_LOTS))],
                "order": [(x + 156, y, 52, GOODS_VIEW_ROW - 2) for y in rows],
                "auto": [(x + 210, y, 44, GOODS_VIEW_ROW - 2) for y in rows]}

    def _tap_goods(self, px, py):
        g, b = self.game, self._goods_buttons()
        if hit(b["back"], px, py):
            self.goods, self.armed, self.chart = False, None, False
            return
        if hit(b["chart"], px, py):  # 仕入れ ⇔ グラフ
            self.chart, self.armed = not self.chart, None
            return
        if self.chart:
            return
        for (size, _, _), rect in zip(c.GOODS_LOTS, b["lots"]):
            if hit(rect, px, py):
                self.lot, self.armed = size, None
                return
        for row, item in enumerate(c.GOODS_ORDER):  # 見本をタップ: 大きな絵で見る
            if hit(self._goods_icon_rect(row), px, py):
                self.goods_view, self.armed = item, None
                return
        for row, item in enumerate(c.GOODS_ORDER):
            if hit(b["auto"][row], px, py):  # 毎月の発注: 押すたびに OFF → 8 割 → 同じ → 1.2 倍 → OFF
                self.armed = None
                modes = [""] + [row[0] for row in c.GOODS_AUTO]
                mode = modes[(modes.index(g.goods_auto[item]) + 1) % len(modes)]
                if mode and "shop" not in g.kinds:
                    return self.flash(t.MSG_GOODS_NO_SHOP)
                g.set_goods_auto(item, mode)
                if mode:
                    self.flash(t.MSG_AUTO_ON.format(name=t.GOODS_NAMES[item], mode=t.GOODS_AUTO[mode]))
                else:
                    self.flash(t.MSG_AUTO_OFF.format(name=t.GOODS_NAMES[item]))
                return
            if not hit(b["order"][row], px, py):
                continue
            cost = g.order_cost(item, self.lot)
            if cost is None:
                return
            if cost > g.funds:
                self.armed = None
                return self.flash(t.MSG_NO_FUNDS)
            if self.armed != ("order", item):  # 1 回目: えらぶだけ
                self.armed = ("order", item)
                return
            self.armed = None
            new = item in c.GOODS_SEASONAL and g.new_season_goods()
            if g.order(item, self.lot):
                self.flash((t.MSG_ORDERED_NEW if new else t.MSG_ORDERED).format(name=t.GOODS_NAMES[item]))
            return
        self.armed = None

    def _goods_hint(self, item):
        """その品の、いま気をつけること（品切れ・型落ち・期限切れ・あと何か月ぶん）と色。"""
        g = self.game
        new = item in c.GOODS_SEASONAL and g.new_season_goods()  # 2 月・3 月: いま仕入れるぶんは来年度の新作
        if g.stock[item] == 0:
            return (t.GOODS_EMPTY_NEW if new else t.GOODS_EMPTY), c.PINK
        if new:
            old = g.goods_old(item)
            return (t.GOODS_SEASONAL_OLD.format(n=old), c.PINK) if old else (t.GOODS_NEW, c.LIME)
        if item in c.GOODS_SEASONAL:
            left = 12 - g.month % 12
            if left <= 3:
                return t.GOODS_SEASONAL.format(n=left), c.PINK
        if g.goods_auto[item]:  # 毎月の発注: 来月とどく数と値段（今月の売れ行きで変わるので、先月の数での見こみ）
            units = g.auto_units(item)
            if units == 0:
                return t.GOODS_AUTO_NONE, c.GRAY
            return t.GOODS_AUTO_NEXT.format(n=units, cost=t.yen_short(g.auto_cost(item))), c.YELLOW
        months = g.goods_months_left(item)
        if item in c.GOODS_SPOIL and (months is None or months > 3):
            return t.GOODS_SPOIL, c.PINK
        if months is None:
            return (t.GOODS_SEASONAL.format(n=12 - g.month % 12), c.GRAY) if item in c.GOODS_SEASONAL else (t.GOODS_FANS[item], c.GRAY)
        return t.GOODS_MONTHS.format(v=f"{months:.1f}" if months < 10 else "10"), c.LBLUE

    def _draw_goods(self):
        g, ox = self.game, self.lay.ox
        b = self._goods_buttons()
        self._text(ox + 6, TOP + 3, t.GOODS_TITLE, c.WHITE)
        if "shop" in g.kinds:
            self._text(ox + 34, TOP + 3, t.GOODS_APPEAL.format(v=round(g.goods_appeal() * 100)), c.YELLOW)
            storage = g.goods_storage()
            self._text(ox + 96, TOP + 3, t.GOODS_STORAGE.format(cost=t.yen_short(storage)), c.PINK if storage else c.GRAY)
        else:
            self._text(ox + 40, TOP + 3, t.GOODS_NO_SHOP, c.PINK)
        self._button(b["back"], t.BTN_BACK)
        self._button(b["chart"], t.GOODS_CHART_OFF if self.chart else t.GOODS_CHART_ON)
        if self.chart:
            return self._draw_goods_chart()
        self._text(ox + 6, TOP + 20, t.GOODS_LOT_LABEL, c.WHITE)
        for (size, _, _), rect in zip(c.GOODS_LOTS, b["lots"]):
            uikit.button(rect, t.GOODS_LOTS[size], self.font.font, "tab_on" if size == self.lot else "tab")
        self._text(ox + 158, TOP + 20, t.GOODS_LOT_NOTES[self.lot], c.LBLUE)
        for row, item in enumerate(c.GOODS_ORDER):
            y = TOP + 32 + row * GOODS_VIEW_ROW
            uikit.goods_icon(item, (ox + 5) * c.UI_SCALE, y * c.UI_SCALE, 28, g.brand)  # 自分の店のデザイン
            self._text(ox + 22, y - 1, t.GOODS_NAMES[item], c.WHITE)
            self._text(ox + 22, y + 7, t.GOODS_STOCK.format(n=f"{g.stock[item]:,}"), c.LBLUE if g.stock[item] else c.GRAY)
            price, sold = c.GOODS[item]["price"], g.goods_last[item]
            wanted = g.goods_wanted_last[item]
            if wanted > sold:  # 品切れで買えなかった人がいた: ほしがられた数を出す
                self._text(ox + 72, y - 1, t.GOODS_LAST_WANTED.format(n=sold, w=wanted), c.PINK)
            elif sold:
                self._text(ox + 72, y - 1, t.GOODS_LAST.format(price=price, n=sold), c.LIME)
            else:
                self._text(ox + 72, y - 1, t.GOODS_LAST_NONE.format(price=price), c.GRAY)
            hint, col = self._goods_hint(item)
            self._text(ox + 72, y + 7, hint, col)
            cost = g.order_cost(item, self.lot)
            armed = self.armed == ("order", item)
            if cost is None:
                self._button(b["order"][row], t.GOODS_FULL, enabled=False)
            else:
                label = t.BTN_AGAIN if armed else t.BTN_ORDER.format(n=g.order_units(item, self.lot), cost=t.yen_short(cost))
                self._button(b["order"][row], label, cost <= g.funds, armed)
            auto = g.goods_auto[item]
            uikit.button(b["auto"][row], t.GOODS_AUTO[auto] if auto else t.BTN_AUTO_OFF, self.font.font, "tab_on" if auto else "tab")
        y = TOP + 99
        if g.goods_missed_last:
            self._text(ox + 6, y, t.GOODS_MISSED.format(n=g.goods_missed_last), c.PINK)
        if self.goods_view:
            self._draw_goods_view()

    def _sameshi_buttons(self):
        x = self.lay.ox
        out = {"back": (x + 206, TOP + 1, 48, 15),
               "new": [(x + 130, TOP + 34 + i * SAMESHI_ROW, 124, 18) for i in range(2)],
               "redo": [(x + 200, TOP + 23 + i * SAMESHI_ROW, 54, 16) for i in range(2)],
               "name": [(x + 200, TOP + 41 + i * SAMESHI_ROW, 54, 14) for i in range(2)],
               "develop": (x + 124, TOP + 92, 130, 18)}
        for row, (part, _) in enumerate(t.SAMESHI_ROWS):
            out[part] = [(x + 46 + i * 52, TOP + 18 + row * 17, 50, 15) for i in range(4)]
        return out

    @staticmethod
    def _sameshi_choices(part):
        return {"main": c.SAMESHI_MAINS, "taste": c.SAMESHI_TASTES, "extra": c.SAMESHI_EXTRAS}[part]

    def _tap_sameshi(self, px, py):
        g, b = self.game, self._sameshi_buttons()
        if hit(b["back"], px, py):
            self.armed = None
            if self.meal == "list":
                return self.close()  # 店の画面から開いたので、店にもどる
            self.meal = "list"
            return
        if self.meal == "list":
            for slot in range(2):
                if slot < len(g.sameshi):
                    if hit(b["redo"][slot], px, py) and slot < g.sameshi_slots():
                        d = g.sameshi[slot]
                        self.meal = {"slot": slot, "main": d["main"], "taste": d["taste"], "extra": d["extra"]}
                    elif hit(b["name"][slot], px, py) and device.can_type():
                        d = g.sameshi[slot]
                        answer = device.ask_name(t.SAMESHI_PROMPT.format(n=c.SAMESHI_NAME_MAX), d["name"])
                        if answer is not None:
                            kept, dropped = naming.fit_font(g.clean_name(answer))
                            g.rename_sameshi(slot, kept)
                            if dropped:
                                self.flash(t.NAMING_DROPPED)
                elif slot == len(g.sameshi) and slot < g.sameshi_slots() and hit(b["new"][slot], px, py):
                    self.meal = {"slot": slot, "main": c.SAMESHI_MAINS[0], "taste": c.SAMESHI_TASTES[0], "extra": "none"}
            return
        m = self.meal
        for part, _ in t.SAMESHI_ROWS:
            for key, rect in zip(self._sameshi_choices(part), b[part]):
                if hit(rect, px, py):
                    if part == "extra" and key != "none" and not g.sameshi_extras_open():
                        return self.flash(t.SAMESHI_EXTRA_LOCKED.format(level=c.SAMESHI["extra_level"]))
                    m[part], self.armed = key, None
                    return
        if hit(b["develop"], px, py):
            block = g.sameshi_block(m["slot"], m["main"], m["taste"], m["extra"])
            if block:
                self.armed = None
                return self.flash(t.MSG_NO_FUNDS if block == "funds" else t.SAMESHI_SAME)
            if self.armed != "sameshi":  # 1 回目: えらぶだけ
                self.armed = "sameshi"
                return
            self.armed = None
            if g.develop_sameshi(m["slot"], m["main"], m["taste"], m["extra"]):
                self.flash(t.MSG_SAMESHI_DONE.format(name=t.sameshi_name(g.sameshi[m["slot"]])))
                self.meal = "list"
            return
        self.armed = None

    def _dish_icon(self, x, y, dish):
        """サ飯の小さな絵（16×12）: 主役で器が、味で具の色が変わる。"""
        food = {"spicy": c.RED, "salty": c.WHITE, "light": c.LIME, "rich": c.ORANGE}[dish["taste"]]
        main = dish["main"]
        if main == "curry":  # 皿にごはんとルー
            pyxel.rect(x, y + 8, 16, 3, c.GRAY)
            pyxel.rect(x + 1, y + 4, 7, 4, c.WHITE)
            pyxel.rect(x + 8, y + 4, 7, 4, c.BROWN)
            pyxel.rect(x + 10, y + 5, 2, 1, food)
        elif main == "teishoku":  # お盆に、ごはん・汁・おかず
            pyxel.rect(x, y + 2, 16, 10, c.BROWN)
            pyxel.rect(x + 1, y + 7, 5, 4, c.WHITE)
            pyxel.rect(x + 7, y + 7, 4, 4, c.RED)
            pyxel.rect(x + 2, y + 3, 12, 3, food)
        else:  # ラーメン・丼: どんぶり
            pyxel.rect(x + 1, y + 4, 14, 5, c.RED if main == "ramen" else c.NAVY)
            pyxel.rect(x + 3, y + 9, 10, 2, c.RED if main == "ramen" else c.NAVY)
            pyxel.rect(x + 2, y + 3, 12, 2, c.YELLOW if main == "ramen" else c.WHITE)
            pyxel.rect(x + 5, y + 2, 6, 2, food)
        if dish["extra"] == "cold":  # 冷やし: 氷
            pyxel.rect(x + 13, y, 3, 3, c.LBLUE)
        elif dish["extra"] == "large":  # 大盛り: 湯気
            pyxel.rect(x + 7, y, 2, 2, c.WHITE)
        elif dish["extra"] == "local":  # ご当地: 葉
            pyxel.rect(x + 13, y, 3, 2, c.TEAL)

    def _sameshi_marks(self, dish):
        """客層ごとの頼まれやすさの印（◎○△×。まだ数が少なければ ？）。"""
        out = []
        for ctype in sameshi.TYPES:
            rate = sameshi.order_rate(dish, ctype)
            mark = t.SAMESHI_MARK_UNKNOWN if rate is None else next(m for low, m in t.SAMESHI_MARKS if rate >= low)
            out.append(t.SAMESHI_TYPES[ctype] + mark)
        return " ".join(out)

    def _draw_sameshi(self):
        g, ox = self.game, self.lay.ox
        b = self._sameshi_buttons()
        self._text(ox + 6, TOP + 3, t.SAMESHI_TITLE, c.YELLOW)
        self._button(b["back"], t.BTN_BACK)
        if self.meal != "list":
            return self._draw_sameshi_editor(b)
        k, level = c.SAMESHI, g.cook_level()
        self._text(ox + 30, TOP + 3, t.SAMESHI_SUB, c.LBLUE)
        if "restaurant" not in g.kinds:
            self._text(ox + 6, TOP + 13, t.SAMESHI_NO_RESTAURANT, c.PINK)
        elif level == 0:
            self._text(ox + 6, TOP + 13, t.SAMESHI_WEAK if g.sameshi else t.SAMESHI_NO_COOK.format(level=k["level"]), c.PINK)
        elif level < k["level"]:
            self._text(ox + 6, TOP + 13, t.SAMESHI_WEAK if g.sameshi
                       else t.SAMESHI_NEED_LEVEL.format(level=k["level"], now=level), c.PINK)
        for slot in range(2):
            y = TOP + 23 + slot * SAMESHI_ROW
            pyxel.line(ox + 4, y - 2, ox + c.CORE_W - 5, y - 2, c.NAVY)
            if slot < len(g.sameshi):
                d = g.sameshi[slot]
                stage = sameshi.stage(d)
                self._dish_icon(ox + 6, y + 2, d)
                name = t.sameshi_name(d)
                self._text(ox + 26, y, name, c.YELLOW)
                self._text(ox + 30 + self.font.text_width(name), y, t.SAMESHI_STAGES[stage], c.LIME)
                self._right(ox + 196, y, t.SAMESHI_PRICE.format(price=t.yen(g.sameshi_price(d))), c.WHITE)
                left = sameshi.to_next(d)
                if left is None:
                    self._text(ox + 26, y + 10, t.SAMESHI_TOP, c.YELLOW)
                else:
                    self._text(ox + 26, y + 10, t.SAMESHI_NEXT.format(stage=t.SAMESHI_STAGES[stage + 1], n=f"{left:,}"), c.LBLUE)
                if d["last"]:
                    sales = t.yen(d["last"] * g.sameshi_price(d))
                    self._text(ox + 26, y + 20, t.SAMESHI_LAST.format(n=f"{d['last']:,}", sales=sales), c.LIME)
                else:
                    self._text(ox + 26, y + 20, t.SAMESHI_LAST_NONE, c.GRAY)
                self._text(ox + 6, y + 30, self._sameshi_marks(d), c.WHITE)
                self._button(b["redo"][slot], t.SAMESHI_REDO, slot < g.sameshi_slots())
                if device.can_type():
                    self._button(b["name"][slot], t.SAMESHI_RENAME)
            elif slot < g.sameshi_slots():
                self._text(ox + 6, y + 15, t.SAMESHI_SLOT.format(n=slot + 1), c.WHITE)
                cost = g.sameshi_cost()
                self._button(b["new"][slot], t.SAMESHI_NEW.format(cost=t.yen(cost)), cost <= g.funds)
            elif slot == 1:
                self._text(ox + 6, y + 15, t.SAMESHI_SLOT_LOCKED.format(level=k["second_level"]), c.GRAY)
            elif "restaurant" in g.kinds:
                self._text(ox + 6, y + 15, t.SAMESHI_SLOT.format(n=1), c.GRAY)

    def _draw_sameshi_editor(self, b):
        g, ox, m = self.game, self.lay.ox, self.meal
        names = {"main": t.SAMESHI_MAINS, "taste": t.SAMESHI_TASTES, "extra": t.SAMESHI_EXTRAS}
        for row, (part, label) in enumerate(t.SAMESHI_ROWS):
            self._text(ox + 6, TOP + 21 + row * 17, label, c.WHITE)
            for key, rect in zip(self._sameshi_choices(part), b[part]):
                locked = part == "extra" and key != "none" and not g.sameshi_extras_open()
                uikit.button(rect, names[part][key], self.font.font,
                             "disabled" if locked else ("tab_on" if m[part] == key else "tab"))
        for i, ctype in enumerate(sameshi.TYPES):  # 好みのヒント（味だけ。主役は、頼まれ方から探る）
            self._text(ox + 6 + (i % 2) * 124, TOP + 70 + (i // 2) * 10, t.SAMESHI_HINTS[ctype], c.LBLUE)
        dish = sameshi.new(m["main"], m["taste"], m["extra"])
        self._dish_icon(ox + 6, TOP + 94, dish)
        self._text(ox + 26, TOP + 92, t.sameshi_name(dish), c.YELLOW)
        if not g.sameshi_extras_open():
            note, col = t.SAMESHI_EXTRA_NOTE.format(level=c.SAMESHI["extra_level"]), c.GRAY
        else:
            note, col = "", c.GRAY
        if m["slot"] < len(g.sameshi):
            note, col = t.SAMESHI_REDO_NOTE, c.PINK
        self._text(ox + 26, TOP + 102, note, col)
        cost = g.sameshi_cost()
        armed = self.armed == "sameshi"
        block = g.sameshi_block(m["slot"], m["main"], m["taste"], m["extra"])
        label = t.BTN_AGAIN if armed else (t.SAMESHI_SAME if block == "same" else t.SAMESHI_DEVELOP.format(cost=t.yen(cost)))
        self._button(b["develop"], label, block is None, armed)

    def _draw_goods_chart(self):
        """グッズの売れ行きのグラフ: 品ごとに、月ごとの売れた数の棒（左が古い月。右はしの明るい棒が今月の途中）。"""
        g, ox = self.game, self.lay.ox
        months = g.goods_history[-c.GOODS_HISTORY:]
        self._text(ox + 6, TOP + 17, t.GOODS_CHART_NOTE.format(n=c.GOODS_HISTORY), c.LBLUE)
        gx, bw = ox + 66, 9   # 棒の左はし、1 か月の幅
        total_profit = 0
        for row, item in enumerate(c.GOODS_ORDER):
            y = TOP + 27 + row * GOODS_CHART_ROW
            values = [m[item] for m in months]
            now = g.goods_month[item]
            top = max(values + [now, 1])
            self._text(ox + 6, y, t.GOODS_NAMES[item], c.WHITE)
            self._text(ox + 6, y + 8, t.GOODS_CHART_SUM.format(n=sum(values)), c.LBLUE if sum(values) else c.GRAY)
            base, height = y + GOODS_CHART_ROW - 4, GOODS_CHART_ROW - 6
            pyxel.line(gx, base, gx + (c.GOODS_HISTORY + 1) * bw - 1, base, c.NAVY)
            first = c.GOODS_HISTORY - len(values)  # 月がまだ少ないときは、右に寄せる
            for i, v in enumerate(values):
                h = round(height * v / top)
                if v and not h:
                    h = 1
                col = c.YELLOW if v == max(values) and v else c.ORANGE
                pyxel.rect(gx + (first + i) * bw, base - h, bw - 2, h, col)
            h = round(height * now / top)
            pyxel.rect(gx + c.GOODS_HISTORY * bw, base - h, bw - 2, h, c.CYAN)  # 今月（途中）
            profit = sum(values) * g.goods_margin(item)
            total_profit += profit
            last = values[-1] if values else 0
            self._right(ox + c.CORE_W - 4, y, t.GOODS_CHART_LAST.format(n=last), c.LIME if last else c.GRAY)
            self._right(ox + c.CORE_W - 4, y + 8, t.GOODS_CHART_BEST.format(n=max(values + [0])), c.YELLOW if values else c.GRAY)
        y = TOP + 28 + 4 * GOODS_CHART_ROW
        if months:
            self._text(ox + 6, y, t.GOODS_CHART_PROFIT.format(profit=t.yen(total_profit)), c.LIME)
        else:
            self._text(ox + 6, y, t.GOODS_CHART_EMPTY, c.GRAY)

    def _brand_value(self, part):
        b = self.game.brand
        return {"mark": t.LOGO_MARKS, "frame": t.LOGO_FRAMES, "name_a": t.NAME_A, "name_b": t.NAME_B}.get(
            part, [f"{i + 1}" for i in range(len(c.LOGO_COLORS))])[b[part]]

    def _draw_brand(self):
        g, ox, S = self.game, self.lay.ox, c.UI_SCALE
        if self.goods:
            return self._draw_goods()
        uikit.logo((ox + 6) * S, (TOP + 2) * S, 48, g.brand)  # 見本
        self._text(ox + 34, TOP + 4, isov.store_name(g), c.YELLOW)
        if device.can_type():
            self._button(self._name_button(), t.NAMING_INPUT)
        for row, (part, label) in enumerate(t.BRAND_PARTS):
            minus, plus = self._brand_buttons(row)
            y = minus[1]
            self._text(ox + 6, y + 2, label, c.WHITE)
            self._button(minus, "-")
            self._button(plus, "+")
            if part == "color":  # 色は見本の四角で見せる
                fg, bg = c.LOGO_COLORS[g.brand["color"]]
                pyxel.rect(ox + 74, y + 2, 10, 9, C[bg])
                pyxel.rect(ox + 84, y + 2, 10, 9, C[fg])
            else:
                self._center((ox + 60, y, 46, BRAND_ROW - 1), self._brand_value(part), c.YELLOW)
        pyxel.line(ox + 126, TOP, ox + 126, c.BAR_Y - 4, c.NAVY)
        for row, item in enumerate(c.GOODS_ORDER):  # グッズ: 在庫と、先月の売れた数だけ。くわしくは下のボタンから
            y = TOP + 2 + row * 20
            on = g.stock[item] > 0
            uikit.goods_icon(item, (ox + 131) * S, (y + 1) * S + 1, 32, g.brand)  # いまのロゴで作ると、こうなる
            self._text(ox + 150, y + 1, t.GOODS_NAMES[item], c.WHITE if on else c.GRAY)
            brief = t.GOODS_BRIEF.format(n=g.stock[item], sold=g.goods_last[item]) if on else t.GOODS_BRIEF_EMPTY
            self._text(ox + 150, y + 10, brief, c.LBLUE if on else c.PINK)
        self._button(self._goods_open_button(), t.GOODS_OPEN)
        if self.goods_view:
            self._draw_goods_view()

    def _tap_other(self, px, py):
        b = self._other_buttons()
        if hit(b["bgm"], px, py):
            audio.bgm_on = not audio.bgm_on
            self.sound_changed = True
        elif hit(b["se"], px, py):
            audio.se_on = not audio.se_on
            self.sound_changed = True
        elif hit(b["awake"], px, py):  # 画面を消さない（放っておいても店を眺めていられる）
            device.set_keep_awake(not device.awake_on)
            self.sound_changed = True
        elif hit(b["share"], px, py):
            self.share_requested = True
        elif hit(b["title"], px, py):
            self.to_title = True
        elif hit(b["licenses"], px, py):
            self.show_licenses = True
        elif hit(b["achievements"], px, py):
            self.show_achievements = True
        elif hit(b["tutorial"], px, py):
            self.replay_tutorial = True
        elif c.CONTACT_LINE_URL and hit(b["contact"], px, py):  # お問い合わせ: LINE を開く
            self.contact_result = device.open_url(c.CONTACT_LINE_URL)

    def _tap_settings(self, px, py):
        for row, (name, _) in enumerate(t.SETTINGS):
            minus, plus = self._stepper(row)
            if hit(minus, px, py):
                self.game.change(name, -1)
            elif hit(plus, px, py):
                self.game.change(name, 1)

    def _tap_staff(self, px, py):
        game = self.game
        if self.pick:  # 応募者をえらぶ画面
            b = self._pick_buttons()
            cands = game.candidates.get(self.pick) or []
            if hit(b["back"], px, py) or game.staff[self.pick] or not cands:
                self.pick = None
                return
            if hit(b["jobs"], px, py) and goals.is_open(game, "ads"):  # 気に入らない: 求人広告で入れかえる
                if not game.can_run_ad("jobs"):
                    self.armed = None
                    self.flash(t.BTN_JOBS_AD_RUNNING if "jobs" in game.ads else t.MSG_NO_FUNDS)
                elif self.armed != ("jobs", self.pick):
                    self.armed = ("jobs", self.pick)
                elif game.run_ad("jobs"):
                    self.armed = None
                    self.flash(t.MSG_JOBS_AD)
                return
            self.armed = None
            for i in range(len(cands)):
                if hit(b["hire"][i], px, py) and game.hire(self.pick, i):
                    self.pick = None
            return
        for row, role in enumerate(c.STAFF_ROLES):
            b = self._staff_buttons(row)
            if not game.staff[role]:
                if hit(b["hire"], px, py) and game.candidates.get(role) and game.can_recruit(role):
                    self.pick, self.armed = role, None  # 応募者の特徴を見て、えらぶ
                continue
            if hit(b["minus"], px, py):
                game.change_wage(role, -1)
            elif hit(b["plus"], px, py):
                game.change_wage(role, 1)
            for action in ("train", "fire"):
                if not hit(b[action], px, py):
                    continue
                if action == "train":
                    cost = game.train_cost(role)
                    if cost is None:
                        return
                    if cost > game.funds:
                        self.armed = None
                        return self.flash(t.MSG_NO_FUNDS)
                if self.armed != (action, role):
                    self.armed = (action, role)
                    if action == "fire" and role == "aufguss" and int(game.fans):  # 失うものを、決める前に見せる
                        self.flash(t.MSG_FIRE_MASTER.format(n=int(game.fans)))
                    return
                self.armed = None
                game.train(role) if action == "train" else game.fire(role)
                return

    def _tap_bank(self, px, py):
        g = self.game
        s_borrow, s_repay = self._shark_buttons()
        if g.bank_refuses() or g.shark:
            if hit(s_borrow, px, py):
                return self.flash(t.MSG_SHARK if g.borrow_shark() else t.MSG_SHARK_LIMIT)
            if hit(s_repay, px, py):
                return None if g.repay_shark() else self.flash(t.MSG_NO_LOAN)
        borrow, repay = self._bank_buttons()
        if hit(borrow, px, py) and not self.game.borrow():
            self.flash(t.MSG_LOAN_LIMIT)
        elif hit(repay, px, py) and not self.game.repay():
            self.flash(t.MSG_NO_LOAN)

    # --- 描画 ---------------------------------------------------------
    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    def _right(self, x, y, s, col):
        self._text(x - self.font.text_width(s), y, s, col)

    def _center(self, rect, s, col, dy=0):
        x, y, w, h = rect
        self._text(x + (w - self.font.text_width(s)) // 2, y + (h - 10) // 2 + dy, s, col)

    def _button(self, rect, label, enabled=True, armed=False, label2=None):
        style = "armed" if armed else ("normal" if enabled else "disabled")
        uikit.button(rect, label, self.font.font, style, sub=label2)

    def draw(self, message, look=("pink", c.PINK)):
        """look: 知らせの (わくの色, 字の色)。メイン画面の知らせの重さに合わせる。"""
        g, ox = self.game, self.lay.ox
        pyxel.cls(C["ui4"])
        pyxel.rect(0, 0, self.lay.w, c.HUD_H, c.BLACK)
        pyxel.line(0, c.HUD_H, self.lay.w, c.HUD_H, c.DBLUE)
        self._text(ox + 3, 2, t.MENU_TITLE, c.WHITE)
        uikit.icon("coin", (ox + 76) * c.UI_SCALE, 6)
        self._text(ox + 84, 2, t.HUD_FUNDS.format(funds=t.yen(g.funds)), c.YELLOW)
        self._right(ox + c.CORE_W - 3, 2, t.date(g), c.LBLUE)
        if self.meal:
            self._draw_sameshi()
        else:
            (self._draw_settings, self._draw_policy, self._draw_pl, self._draw_staff, self._draw_bank,
             self._draw_brand, self._draw_other)[self.tab]()
        pyxel.rect(0, c.BAR_Y, self.lay.w, c.BAR_H, c.BLACK)
        for i, name in enumerate(t.TABS):
            x, y, w, h = self._tab_rect(i)
            feature = TAB_FEATURES.get(name)
            locked = bool(feature) and not goals.is_open(g, feature)
            uikit.button((x, y + 1, w, h - 1), name, self.font.font,
                         "disabled" if locked else ("tab_on" if i == self.tab and not self.meal else "tab"))
            if feature in self.fresh:  # 開いたばかりのタブ: 黄色い点
                pyxel.circ(x + w - 3, y + 4, 2, c.YELLOW)
        x, y, w, h = self._close_rect()
        uikit.button((x, y + 1, w, h - 1), t.TAB_CLOSE, self.font.font, "primary")
        if message:  # 資金不足などの知らせ
            tw = self.font.text_width(message)
            mx, my = ox + (c.CORE_W - tw) // 2, 1  # 上の帯に出す（ボタンや数字にかぶらない）
            uikit.panel((mx - 5, my - 2, tw + 10, 14), border=look[0], shadow=False)
            self._text(mx, my, message, look[1])

    def _draw_other(self):
        ox = self.lay.ox
        b = self._other_buttons()
        for key, label, on in (("bgm", t.OTHER_BGM, audio.bgm_on), ("se", t.OTHER_SE, audio.se_on),
                               ("awake", t.OTHER_AWAKE, device.awake_on)):
            self._text(ox + 46, b[key][1] + 3, label, c.WHITE)
            self._button(b[key], t.ON if on else t.OFF, enabled=on)
        self._button(b["share"], t.BTN_SHARE)
        self._button(b["title"], t.BTN_TO_TITLE)
        self._button(b["licenses"], t.LICENSES_BUTTON)
        self._button(b["achievements"], t.BTN_ACHIEVEMENTS)
        self._button(b["tutorial"], t.TUTORIAL_BUTTON)
        if c.CONTACT_LINE_URL:
            self._button(b["contact"], t.BTN_CONTACT)
        self._text(ox + 6, TOP + 95, t.OTHER_NOTE, c.GRAY)

    def _value_text(self, name):
        g = self.game
        if name == "price":
            return t.FMT_PRICE.format(v=g.price)
        if name == "loyly":
            minutes = c.LOYLY_MINUTES[g.loyly]
            return t.FMT_LOYLY.format(v=minutes) if minutes else t.LOYLY_OFF
        return t.FMT_TEMP.format(v=getattr(g, name))

    def _draw_settings(self):
        g, ox = self.game, self.lay.ox
        kinds = g.world.kinds()
        used = {"price": True, "sauna_temp": bool(kinds & {"sauna", "loyly", "tent", "theater"}), "water_temp": "water" in kinds,
                "bath_temp": any(k in kinds for k in ("bath", "open_bath", "soda", "jet")),
                "loyly": "loyly" in kinds and bool(g.staff["aufguss"])}
        for row, (name, label) in enumerate(t.SETTINGS):
            y = TOP + row * ROW_H
            minus, plus = self._stepper(row)
            col = c.WHITE if used[name] else c.GRAY  # いまの店で効かない設定は灰色
            uikit.icon(SETTING_ICONS[name], (ox + 6) * c.UI_SCALE, (y + 3) * c.UI_SCALE + 3)
            self._text(ox + 16, y + 3, label, col)
            self._button(minus, "-")
            self._button(plus, "+")
            self._center((ox + 128, y, 68, ROW_H), self._value_text(name),
                         c.YELLOW if used[name] else c.GRAY)
        demand = g.demand()
        main = max(demand, key=demand.get)  # いちばん多い客層が納得する額を目安に出す
        self._text(ox + 218, TOP + 3, t.FAIR_HINT.format(v=round(g.fair_price(main))), c.LBLUE)

        y = TOP + len(t.SETTINGS) * ROW_H + 4
        pyxel.line(ox + 4, y - 2, ox + c.CORE_W - 5, y - 2, c.DBLUE)
        latest = g.latest_comment()  # 最新の口コミだけ（★と不満のまとめは、上の帯 → 店の評価にある）
        if latest is None:
            self._text(ox + 6, y + 4, t.REVIEW_NONE, c.GRAY)
            return
        self._text(ox + 6, y + 4, t.REVIEW_LATEST.format(text=t.COMMENTS[latest[1]]), c.WHITE)

    def _draw_bill(self):
        """今月末に払う見こみ: 内訳・合計・払ったあとの資金（建てる・雇う前の目安）。"""
        g, ox = self.game, self.lay.ox
        self._text(ox + 6, TOP, t.PL_BILL_TITLE, c.LBLUE)
        bill = g.month_bill()
        y = TOP + 10
        for key, label in t.PL_COSTS:
            if key in ("ads", "goods") or (key == "repay" and not bill["repay"]):  # 広告費・仕入れは払ったときに引いてある
                continue
            self._text(ox + 10, y, label, c.WHITE)
            self._right(ox + 126, y, t.yen(-bill[key]), c.PINK)
            y += PL_ROW
        pyxel.line(ox + 6, y + 1, ox + 126, y + 1, c.GRAY)
        total = sum(bill.values())
        self._text(ox + 10, y + 2, t.PL_BILL_TOTAL, c.YELLOW)
        self._right(ox + 126, y + 2, t.yen(-total), c.YELLOW)
        after = g.funds - total
        self._text(ox + 10, y + 11, t.PL_BILL_AFTER, c.WHITE)
        self._right(ox + 126, y + 11, t.yen(after), c.WHITE if after >= 0 else c.RED)
        forecast = g.month_forecast()  # 売上も入れた、月末の着地（いまのペースが続いたら）
        self._text(ox + 10, y + 20, t.PL_FORECAST_SALES, c.WHITE)
        self._right(ox + 126, y + 20, "+" + t.yen(forecast["sales"]), c.LIME)
        self._text(ox + 10, y + 29, t.PL_FORECAST_AFTER, c.YELLOW)
        self._right(ox + 126, y + 29, t.yen(forecast["after"]), c.YELLOW if forecast["after"] >= 0 else c.RED)
        self._text(ox + 6, y + 38, t.PL_BILL_NOTE, c.GRAY)

    def _draw_pl(self):
        g, ox = self.game, self.lay.ox
        self._button(self._pl_button(), t.BTN_PL_LAST if self.bill else t.BTN_PL_BILL)
        if self.bill:
            self._draw_bill()
        else:
            self._draw_last_month()

        # 売上のグラフ（過去の月 + 今月）
        gx, gy, gw, gh = ox + 138, TOP + 14, 112, 68
        if g.history:  # 先月の来店（実際の人数。客の絵 1 人 = GROUP 人）
            guests = g.history[-1].get("guests", 0)
            self._right(gx + gw, gy + gh + 3, t.PL_GUESTS.format(n=guests, d=guests // c.DAYS_PER_MONTH), c.GRAY)
        self._right(gx + gw, TOP, t.PL_THIS_MONTH.format(v=t.yen(sum(g.sales.values()))), c.YELLOW)
        pyxel.line(gx, gy + gh, gx + gw, gy + gh, c.GRAY)
        bars = [m["sales_total"] for m in g.history] + [sum(g.sales.values())]
        top = max(max(bars), 1)
        bw = gw // (c.SALES_HISTORY + 1)
        for i, v in enumerate(bars):
            h = round(v / top * (gh - 2))
            col = c.YELLOW if i == len(bars) - 1 else c.LBLUE  # 今月だけ金色
            pyxel.rect(gx + i * bw + 1, gy + gh - h, bw - 2, h, col)
        for i, month in enumerate(g.history):  # 過去の月の利益: 黒字は棒の中に緑の線、赤字は軸の下に赤い印
            profit = month["profit"]
            if profit >= 0:
                py = gy + gh - round(min(profit, top) / top * (gh - 2))
                pyxel.rect(gx + i * bw + 1, py - 1, bw - 2, 2, c.LIME)
            else:
                pyxel.rect(gx + i * bw + 1, gy + gh + 1, bw - 2, 2, c.RED)
        if g.history:
            self._text(gx, TOP, t.PL_PROFIT_MARK, c.LIME)

    def _draw_last_month(self):
        g, ox = self.game, self.lay.ox
        self._text(ox + 6, TOP, t.PL_TITLE, c.LBLUE)
        if not g.history:
            self._text(ox + 6, TOP + 14, t.PL_NONE, c.GRAY)
        else:
            last = g.history[-1]
            y = TOP + 10
            rows = []  # (名前, 額, 色)。ない月は行を出さない（画面に収める）
            for key, label in t.PL_SALES:
                value = last['sales'].get(key, 0)  # サ飯ができる前の月には、サ飯の行がない
                if value or key in ("bath", "meal"):
                    rows.append((label, value, c.WHITE))
            for key, label in t.PL_COSTS:
                if key in ("ads", "repay", "goods") and not last['costs'].get(key):
                    continue
                rows.append((label, -last['costs'].get(key, 0), c.PINK))
            pitch = min(PL_ROW, (c.BAR_Y - 11 - y) // len(rows))  # 行が多い月は、少し詰める
            for label, value, col in rows:
                self._text(ox + 10, y, label, c.WHITE)
                self._right(ox + 126, y, t.yen(value), col)
                y += pitch
            pyxel.line(ox + 6, y + 1, ox + 126, y + 1, c.GRAY)
            profit = last["profit"]
            self._text(ox + 10, y + 2, t.PL_PROFIT, c.YELLOW)
            self._right(ox + 126, y + 2, t.yen(profit), c.YELLOW if profit >= 0 else c.RED)

    def _draw_pick(self):
        """応募者をえらぶ画面: 1 人ずつの札に、特徴・腕・希望の時給・効き目。"""
        g, ox = self.game, self.lay.ox
        b = self._pick_buttons()
        self._text(ox + 6, TOP + 3, t.STAFF_PICK_TITLE.format(role=t.ROLES[self.pick]), c.WHITE)
        self._button(b["back"], t.BTN_BACK)
        if goals.is_open(g, "ads"):  # 気に入らなければ、求人広告で入れかえられる（宣伝が開いてから）
            armed = self.armed == ("jobs", self.pick)
            label = t.BTN_AGAIN if armed else t.BTN_JOBS_AD.format(cost=t.yen_short(g.ad_cost("jobs")))
            self._button(b["jobs"], label, g.can_run_ad("jobs"), armed)
        for i, cand in enumerate(g.candidates.get(self.pick) or []):
            x, y, w, h = b["cards"][i]
            uikit.panel((x, y, w, h), shadow=False)
            name, effect = t.TRAITS.get(cand.get("trait"), (t.STAFF_NO_TRAIT, ""))
            who = cand.get("who")
            monthly = t.STAFF_MONTHLY.format(v=t.yen(g.staff_monthly(cand["ask"])))  # 雇うと毎月いくらかかるか
            if who is not None and self.pick != "aufguss":  # 受付・清掃・調理: 名前と顔、腕と時給、特徴
                isov.staff_portrait((x + w - 28) * c.UI_SCALE, (y + 4) * c.UI_SCALE, self.pick, who)
                self._text(x + 6, y + 4, t.staff_name(self.pick, who), c.YELLOW)
                self._text(x + 6, y + 16, t.STAFF_CANDIDATE.format(**cand), c.WHITE)
                self._text(x + 6, y + 27, monthly, c.GRAY)
                self._text(x + 6, y + 38, name, c.LBLUE)
                self._text(x + 6, y + 49, effect, c.LBLUE)
            elif who is None:
                self._text(x + 6, y + 5, name, c.YELLOW)
                self._text(x + 6, y + 17, t.STAFF_CANDIDATE.format(**cand), c.WHITE)
                self._text(x + 6, y + 28, monthly, c.GRAY)
                self._text(x + 6, y + 39, effect, c.LBLUE)
            else:  # 熱波師: 名前・人となり・腕と時給・特徴
                isov.master_portrait((x + w - 28) * c.UI_SCALE, (y + 4) * c.UI_SCALE, who)  # 顔の絵（右上）
                self._text(x + 6, y + 4, t.MASTER_NAMES[who], c.YELLOW)
                self._text(x + 6, y + 15, t.MASTER_PROFILES[who], c.GRAY)
                self._text(x + 6, y + 26, t.STAFF_CANDIDATE.format(**cand), c.WHITE)
                self._text(x + 6, y + 37, monthly, c.GRAY)
                self._text(x + 6, y + 48, t.STAFF_TRAIT_LINE.format(name=name, effect=effect), c.LBLUE)
            self._button(b["hire"][i], t.BTN_HIRE)

    def _draw_staff(self):
        g, ox = self.game, self.lay.ox
        if self.pick and (g.staff[self.pick] or not g.candidates.get(self.pick)):
            self.pick = None  # 月が変わって応募者がいなくなった
        if self.pick:
            return self._draw_pick()
        for row, role in enumerate(c.STAFF_ROLES):
            y = TOP + row * STAFF_ROW_H
            b = self._staff_buttons(row)
            s = g.staff[role]
            if row:
                pyxel.line(ox + 4, y - 1, ox + c.CORE_W - 5, y - 1, c.NAVY)
            self._text(ox + 6, y + 2, t.ROLES[role], c.WHITE)
            if not s:
                cands = g.candidates.get(role) or []
                self._text(ox + 40, y + 2, t.STAFF_VACANT, c.GRAY)
                if not g.can_recruit(role):  # 調理は、食事処が建ってから
                    self._text(ox + 6, y + 14, t.STAFF_NEEDS[c.ROLE_NEEDS[role]], c.GRAY)
                    self._button(b["hire"], t.BTN_CHOOSE, enabled=False)
                    continue
                self._text(ox + 80, y + 2, t.STAFF_TURNOVER, c.GRAY)  # いつ変わるか（月末）
                if not cands:  # 人の集まりにくいステージでは、応募のない月がある
                    self._text(ox + 6, y + 14, t.STAFF_NO_APPLICANT, c.GRAY)
                    self._button(b["hire"], t.BTN_CHOOSE, enabled=False)
                    continue
                names = "・".join((t.MASTER_NAMES[cd["who"]] if role == "aufguss" else t.staff_name(role, cd["who"]))
                                 if cd.get("who") is not None
                                 else t.TRAITS.get(cd.get("trait"), (t.STAFF_NO_TRAIT,))[0] for cd in cands)
                self._text(ox + 6, y + 14, t.STAFF_APPLICANTS.format(n=len(cands)), c.LBLUE)
                self._text(ox + 46, y + 14, names, c.YELLOW)
                self._button(b["hire"], t.BTN_CHOOSE)
                continue
            self._text(ox + 44, y + 2, t.STAFF_LEVEL.format(level=s["level"]), c.YELLOW)
            if role == "aufguss":  # 熱波師は呼び名も
                self._text(ox + 62, y + 2, t.master_name(s)[:6], c.LBLUE)
            elif s.get("nick") is not None:  # 受付・清掃・調理: 応募のときの名前
                self._text(ox + 62, y + 2, t.staff_name(role, s["nick"]).replace(" ", "")[:6], c.LBLUE)
            self._text(ox + 6, y + 14, t.STAFF_MORALE, c.GRAY)
            m = s["morale"]
            trait = t.TRAITS.get(s.get("trait"))
            uikit.bar((ox + 34, y + 16, 26 if trait else 56, 6), m / 100, "lime" if m >= 50 else ("gold" if m >= 30 else "red"))
            if trait:  # 特徴（雇うときにえらんだ人がら）
                self._text(ox + 64, y + 14, trait[0], c.LBLUE)
            self._button(b["minus"], "-")
            self._button(b["plus"], "+")
            wage_col = c.WHITE if s["wage"] >= s["ask"] else c.PINK  # 希望より低いと、やる気が下がる
            self._center((ox + 116, y + 1, 46, 12), f"時給¥{s['wage']:,}", wage_col)
            self._center((ox + 116, y + 13, 46, 12), t.STAFF_ASK.format(v=s["ask"]), c.GRAY)
            cost = g.train_cost(role)
            armed_train, armed_fire = self.armed == ("train", role), self.armed == ("fire", role)
            if cost is None:
                self._button(b["train"], t.BTN_TRAIN_MAX, enabled=False)
            else:
                self._button(b["train"], t.BTN_TRAIN, cost <= g.funds, armed_train,
                             t.BTN_AGAIN if armed_train else t.yen(cost))
            self._button(b["fire"], t.BTN_FIRE, True, armed_fire)

    def _draw_bank(self):
        g, ox = self.game, self.lay.ox
        principal, interest = eco.loan_payment(g.loan)
        rows = ((t.BANK_LOAN, t.yen(g.loan), c.YELLOW if g.loan else c.WHITE),
                (t.BANK_LIMIT, t.yen(g.loan_limit()), c.WHITE),
                (t.BANK_MONTHLY, f"{t.yen(principal)} + 利息 {t.yen(interest)}", c.WHITE))
        for i, (label, value, col) in enumerate(rows):
            self._text(ox + 6, TOP + 4 + i * 14, label, c.LBLUE)
            self._right(ox + c.CORE_W - 8, TOP + 4 + i * 14, value, col)
        self._text(ox + 6, TOP + 44, t.BANK_NOTE_2 if g.debt_months else t.BANK_NOTE_1, c.GRAY)
        if g.debt_months:
            self._right(ox + c.CORE_W - 8, TOP + 44, t.BANK_DEBT.format(n=g.debt_months), c.RED)
        else:  # 借りる前に、月末にいくら残るか（損益の「月末の着地」と同じ数）
            landing = g.month_forecast()["after"]
            self._right(ox + c.CORE_W - 8, TOP + 44, t.BANK_LANDING.format(v=t.yen_short(landing)),
                        c.YELLOW if landing >= 0 else c.RED)
        if g.bank_refuses() or g.shark:  # 銀行がもう貸さない: まちかど金融が出てくる
            pyxel.rectb(ox + 4, TOP + 54, c.CORE_W - 8, 33, c.RED)
            if g.bank_refuses():
                self._text(ox + 8, TOP + 56, t.BANK_REFUSE, c.GRAY)
            self._text(ox + 8, TOP + 66, t.SHARK_NAME + "  " + t.SHARK_DEBT.format(v=t.yen(g.shark)), c.PINK)
            self._text(ox + 8, TOP + 76, t.SHARK_NOTE, c.GRAY)
            s_borrow, s_repay = self._shark_buttons()
            self._button(s_borrow, t.BTN_SHARK_BORROW, g.can_borrow_shark())
            self._button(s_repay, t.BTN_SHARK_REPAY, 0 < min(c.SHARK["unit"], g.shark) <= g.funds)
        borrow, repay = self._bank_buttons()
        self._button(borrow, t.BTN_BORROW, g.loan + c.LOAN_UNIT <= g.loan_limit())
        self._button(repay, t.BTN_REPAY, 0 < min(c.LOAN_UNIT, g.loan) <= g.funds)
