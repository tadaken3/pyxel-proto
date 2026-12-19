"""思い出の画面: これまでに開いたお店を 1 件ずつ、その姿（部屋の並び）とどこまでいったかで見せる。

記録は sim/archive.py。お店の姿は、記録の部屋の並びからお店の絵を描き直す（メイン画面と同じ描き方）。
"""

import pyxel as px

import const as c
import text_ja as t
from sim import archive
from view import iso as isov
from view import uikit
from view.layout import hit
from view.palette import C


CONFIRM_FRAMES = 90


class Memories:
    def __init__(self, ui_w, screen_w, font, small_font, entries, live=()):
        self.w, self.screen_w = ui_w, screen_w
        self.ox = (ui_w - c.CORE_W) // 2
        self.font, self.small = font, small_font
        self.entries = list(entries)
        self.live = set(live)  # いま枠にあるお店の id（遊んでいる店の思い出は消せない: セーブのたびに書き直すので）
        self.changed = False   # 思い出を消した（app が保存する）
        self.confirm_until = 0  # 「けす」を 1 回押したあとの、確かめの期限
        self.page = 0
        self.image = None      # いまのページのお店の絵（描き直すのは、めくったときだけ）
        self.image_page = None

    def _buttons(self):
        right = self.ox + c.CORE_W
        return {"close": (right - 54, 2, 50, 14), "prev": (right - 112, 2, 26, 14),
                "next": (right - 84, 2, 26, 14), "erase": (right - 58, 126, 54, 14)}

    def can_erase(self):
        """いまのページの思い出を消せるか（枠にあるお店は消せない）。"""
        return bool(self.entries) and self.entries[self.page].get("id") not in self.live

    def tap(self, tx, ty):
        """閉じるが押されたら True。"""
        b = self._buttons()
        if hit(b["close"], tx, ty):
            return True
        if hit(b["erase"], tx, ty) and self.can_erase():  # 2 回押して確定
            if px.frame_count < self.confirm_until:
                del self.entries[self.page]
                self.page = min(self.page, max(0, len(self.entries) - 1))
                self.image_page = None
                self.changed = True
                self.confirm_until = 0
            else:
                self.confirm_until = px.frame_count + CONFIRM_FRAMES
            return False
        self.confirm_until = 0
        n = len(self.entries)
        if n and hit(b["prev"], tx, ty):
            self.page = (self.page - 1) % n
        elif n and hit(b["next"], tx, ty):
            self.page = (self.page + 1) % n
        return False

    def _scene(self, item):
        """そのお店の絵（記録から描き直す）。描けなければ None。"""
        if self.image_page == self.page:
            return self.image
        game = archive.rebuild(item)
        self.image_page = self.page
        if game is None:
            self.image = None
            return None
        iso = isov.Iso(self.screen_w, gw=game.full_width)
        isov.draw_building(iso, game, 0, self.small)
        self.image = self.image or px.Image(self.screen_w, c.SCREEN_H)
        self.image.blt(0, 0, px.screen, 0, 0, self.screen_w, c.SCREEN_H)
        return self.image

    def draw(self):
        S = c.UI_SCALE
        font = self.font.font
        if not self.entries:
            px.cls(C["bp0"])
            msg = t.MEMORIES_EMPTY
            px.text((self.screen_w - font.text_width(msg)) // 2, c.SCREEN_H // 2 - 6, msg, C["bpline"], font)
        else:
            item = self.entries[self.page]
            image = self._scene(item)
            if image is not None:
                px.blt(0, 0, image, 0, 0, self.screen_w, c.SCREEN_H)
            else:
                px.cls(C["bp0"])
            self._card(item)
        # 上の帯: 見出し・ページ・めくる・とじる
        px.rect(0, 0, self.screen_w, 18 * S // 2 + 14, C["ui0"])
        px.text(self.ox * S + 8, 8, t.MEMORIES_TITLE, C["gold"], font)
        b = self._buttons()
        many = len(self.entries) > 1
        uikit.button(b["prev"], "<", font, "normal" if many else "disabled")  # ◀ ▶ はフォントにない
        uikit.button(b["next"], ">", font, "normal" if many else "disabled")
        uikit.button(b["close"], t.MEMORIES_CLOSE, font, "primary")
        if self.entries:
            armed = px.frame_count < self.confirm_until
            style = "armed" if armed else ("normal" if self.can_erase() else "disabled")
            uikit.button(b["erase"], t.BTN_AGAIN if armed else t.MEMORIES_ERASE, font, style)
            note = t.MEMORIES_ERASE_CONFIRM if armed else (None if self.can_erase() else t.MEMORIES_ERASE_LIVE)
            if note:
                x, y, w, _ = b["erase"]
                tw = font.text_width(note)
                tx, ty = (x + w) * S - tw, y * S - 20
                px.rect(tx - 6, ty - 4, tw + 12, 20, C["ui0"])
                px.text(tx, ty, note, C["pink"] if armed else C["muted"], font)
        if self.entries:
            page = t.MEMORIES_PAGE.format(i=self.page + 1, n=len(self.entries))
            px.text((b["prev"][0] - 4) * S - font.text_width(page), 8, page, C["text"], font)

    def _card(self, item):
        """左下の、図面のメモ風のカード: ロゴ・名前・ステージと年・成績・いまの状態。"""
        S = c.UI_SCALE
        font = self.font.font
        x, y, w, h = (self.ox + 8) * S, c.SCREEN_H - 124, 208, 116
        px.rect(x, y, w, h, C["bp0"])
        px.rectb(x, y, w, h, C["bpline"])
        px.rectb(x + 3, y + 3, w - 6, h - 6, C["bp2"])
        brand = dict(item.get("brand", {}))
        try:
            uikit.logo(x + 8, y + 8, 28, brand)
        except (KeyError, IndexError, TypeError):
            pass
        px.text(x + 42, y + 10, str(item.get("name", "")), C["bpline"], font)
        stage = t.LOCATIONS.get(item.get("stage"), ("?",))[0]
        season = t.SEASONS[item.get("season", 0) % 4]
        px.text(x + 42, y + 24, t.MEMORIES_WHERE.format(stage=stage, year=item.get("year", 1), season=season),
                C["bpdim"], font)
        rows = []
        if item.get("best_rank"):
            rows.append((t.MEMORIES_RANK.format(rank=f"{item['best_rank']:,}"), C["bpline"]))
        else:
            rows.append((t.MEMORIES_NO_RANK, C["bpdim"]))
        if item.get("title") in t.TITLES:  # 店の称号
            rows.append((t.SHARE_TITLE.format(title=t.TITLES[item["title"]][0]), C["lime"]))
        if item.get("selected"):
            rows.append((t.MEMORIES_SELECTED, C["gold"]))
        rows.append((t.MEMORIES_HATS.format(n=item.get("hats", 0), a=item.get("awards", 0)), C["bpdim"]))
        if item.get("ending"):
            rows.append((t.ENDINGS.get(item["ending"], ("",))[0], C["gold"]))
        if item.get("bankrupt"):
            state = (t.MEMORIES_BANKRUPT, C["pink"])
        else:
            state = (t.MEMORIES_CLOSED if item.get("closed") else t.MEMORIES_OPEN,
                     C["bpdim"] if item.get("closed") else C["lime"])
        rows.append((t.MEMORIES_FUNDS.format(funds=t.yen(item.get("funds", 0))) + "  " + state[0], state[1]))
        for i, (text, col) in enumerate(rows[:5]):
            px.text(x + 10, y + 42 + i * 14, text, col, font)
