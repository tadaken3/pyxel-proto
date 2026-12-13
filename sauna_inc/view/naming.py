"""お店の名前を決める画面。立地をえらんだあと、開店の前に出る。

名前は自分で入力する（アプリとブラウザ）か、「おまかせ」で店名の部品から選ぶ。ロゴのマークと色も選べる。
入力した名前のうち、フォントにない字はのぞく（看板に描けないので）。
"""

import random

import const as c
import device
import text_ja as t
from view import gfx as pyxel
from view import uikit
from view.layout import hit

_GLYPHS = None


def glyphs():
    """フォント（12px）にある字の集まり。最初に使うときに読む。"""
    global _GLYPHS
    if _GLYPHS is None:
        found = set()
        try:
            with open("assets/umplus_j12r.bdf", encoding="latin-1") as f:
                for line in f:
                    if line.startswith("ENCODING "):
                        found.add(int(line.split()[1]))
        except OSError:
            return None  # フォントが読めない（テストなど）ときは、字をのぞかない
        _GLYPHS = found
    return _GLYPHS


def fit_font(name):
    """フォントにない字をのぞく。(のぞいたあとの名前, のぞいた字があったか)。"""
    known = glyphs()
    if known is None:
        return name, False
    kept = "".join(ch for ch in name if ord(ch) in known)
    return kept, kept != name


def ask_name(game):
    """名前を入力してもらって、お店の名前にする。結果の一言（なければ None）を返す。"""
    answer = device.ask_name(t.NAMING_PROMPT.format(n=c.NAME_MAX), game.shop_name)
    if answer is None:
        return None
    kept, dropped = fit_font(game.clean_name(answer))
    game.rename(kept)
    return t.NAMING_DROPPED if dropped else None


class Naming:
    def __init__(self, screen_w, font, game, rng=None):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.game = game
        self.rng = rng or random.Random()
        self.note = None  # 一言（使えない字をのぞいた など）

    def _buttons(self):
        ox = self.ox
        out = {"input": (ox + 24, 74, 100, 18), "random": (ox + 132, 74, 100, 18),
               "start": (ox + 68, 120, 120, 20), "back": (ox + 4, 2, 40, 14)}
        for row, (part, _) in enumerate(t.NAMING_LOGO):
            y = 96 + row * 0
            x = ox + 24 + row * 108
            out[part + "-"] = (x + 38, y, 18, 16)
            out[part + "+"] = (x + 82, y, 18, 16)
        return out

    def tap(self, tx, ty):
        """「この名前で開店」が押されたら True。「もどる」なら "back"。"""
        b, g = self._buttons(), self.game
        if hit(b["back"], tx, ty):
            return "back"
        if hit(b["input"], tx, ty) and device.can_type():
            self.note = ask_name(g)
        elif hit(b["random"], tx, ty):
            g.brand["name_a"] = self.rng.randrange(len(t.NAME_A))
            g.brand["name_b"] = self.rng.randrange(len(t.NAME_B))
            g.shop_name = ""
            self.note = None
        for part, _ in t.NAMING_LOGO:
            for sign, step in (("-", -1), ("+", 1)):
                if hit(b[part + sign], tx, ty):
                    g.change_brand(part, step)
        return hit(b["start"], tx, ty)

    def _center(self, y, s, col):
        pyxel.text(self.ox + (c.CORE_W - self.font.text_width(s)) // 2, y, s, col, self.font)

    def draw(self):
        from view import iso as isov
        from view.palette import C
        g, S, ox = self.game, c.UI_SCALE, self.ox
        pyxel.cls(C["ui4"])
        self._center(6, t.NAMING_TITLE, c.YELLOW)
        uikit.panel((ox + 24, 20, 208, 48), border="gold", bg="ui0")
        uikit.logo((ox + 32) * S, 26 * S, 72, g.brand)
        name = isov.store_name(g)
        pyxel.text(ox + 72, 30, name, c.YELLOW, self.font)
        place = t.NAMING_PLACE.format(stage=t.LOCATIONS[g.location][0])
        pyxel.text(ox + 72, 46, place, c.LBLUE, self.font)
        b = self._buttons()
        uikit.button(b["input"], t.NAMING_INPUT, self.font.font, "normal" if device.can_type() else "disabled")
        uikit.button(b["random"], t.NAMING_RANDOM, self.font.font, "normal")
        for row, (part, label) in enumerate(t.NAMING_LOGO):
            minus, plus = b[part + "-"], b[part + "+"]
            pyxel.text(minus[0] - 36, minus[1] + 3, label, c.WHITE, self.font)
            uikit.button(minus, "-", self.font.font, "normal")
            uikit.button(plus, "+", self.font.font, "normal")
            if part == "color":
                fg, bg = c.LOGO_COLORS[g.brand["color"]]
                pyxel.rect(minus[0] + 22, minus[1] + 3, 9, 10, C[bg])
                pyxel.rect(minus[0] + 31, minus[1] + 3, 9, 10, C[fg])
            else:
                s = t.LOGO_MARKS[g.brand["mark"]]
                pyxel.text(minus[0] + 31 - self.font.text_width(s) // 2, minus[1] + 3, s, c.YELLOW, self.font)
        if self.note:
            self._center(112, self.note, c.PINK)
        else:
            self._center(112, t.NAMING_NOTE, c.GRAY)
        uikit.button(b["start"], t.NAMING_START, self.font.font, "primary")
        uikit.button(b["back"], t.BTN_BACK, self.font.font, "normal")
