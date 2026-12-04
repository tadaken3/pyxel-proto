"""タイトル画面: アイコンとそろえた図面（青焼き）。紺の紙に方眼、白い線のサウナ室の断面図、点で書いたロゴ。

ボタンの位置とタップは部品の座標（256×144）、絵は実際の画面の解像度で描く。
"""

import pyxel as px

import const as c
import text_ja as t
from view import blueprint as bp
from view import uikit
from view.layout import hit
from view.palette import C

# ロゴ用の 5×7 ドット文字
_GLYPHS = {
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "N": ("10001", "11001", "10101", "10101", "10011", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10000", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000",) * 7,
}
LOGO, LOGO_PX = t.GAME_TITLE, 5  # ロゴの 1 ドット = 5px
CONFIRM_FRAMES = 90


class Title:
    def __init__(self, screen_w, font, has_save, shop=None):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.has_save = has_save
        # 表題欄: (お店の名前, サウナ室の温度, 水風呂の温度)。セーブがなければ開業時の温度
        self.shop = shop or ("THE SAUNA", c.START_SAUNA_TEMP, c.START_WATER_TEMP)
        self.confirm_until = 0  # 「はじめから」でセーブを消す確認の期限

    def _buttons(self):
        lic = {"licenses": (self.ox + c.CORE_W - 56, 2, 52, 14),  # 右上の小さいボタン
               "memories": (self.ox + c.CORE_W - 56, 18, 52, 14),  # ロゴにかからないよう、たてに並べる
               "achievements": (self.ox + c.CORE_W - 56, 34, 52, 14)}
        if self.has_save:
            return {"continue": (self.ox + 46, 118, 78, 20), "new": (self.ox + 132, 118, 78, 20), **lic}
        return {"new": (self.ox + 89, 118, 78, 20), **lic}

    def tap(self, tx, ty):
        """"continue" / "new" / "licenses" / "memories" を返す。セーブがあるときの「はじめから」は 2 タップで確定。

        px はこのファイルでは pyxel のことなので、タップの位置は tx, ty で受け取る。
        """
        for name, rect in self._buttons().items():
            if not hit(rect, tx, ty):
                continue
            if name == "new" and self.has_save and px.frame_count >= self.confirm_until:
                self.confirm_until = px.frame_count + CONFIRM_FRAMES
                return None
            return name
        self.confirm_until = 0
        return None

    # --- 描画（実際の画面の解像度で描く）------------------------------
    def draw(self):
        S = c.UI_SCALE
        W, H, f = self.w * S, c.SCREEN_H, px.frame_count
        ox = self.ox * S  # 基準 512 幅の左端
        font = self.font.font
        # 紺の紙と方眼、図面の枠
        bp.sheet(W, H)
        px.rectb(6, 6, W - 12, H - 12, C["bpline"])
        px.rectb(9, 9, W - 18, H - 18, C["bp2"])
        # ロゴ（点で書いた THE SAUNA）と副題
        logo_w = len(LOGO) * 6 * LOGO_PX - LOGO_PX
        lx = ox + (c.CORE_W * S - logo_w) // 2
        self._logo(lx, 22, C["bpline"])
        sub = t.TITLE_SUB
        tw = font.text_width(sub)
        px.text(ox + (c.CORE_W * S - tw) // 2, 62, sub, C["bpdim"], font)
        # サウナ室の断面図と寸法線
        dr = bp.Drawing(ox + c.CORE_W * S // 2, 138, 9.0, 4.5, 9.0)
        bp.sauna_room(dr, f)
        if px.frame_count >= self.confirm_until:  # 「いまの店は消えます」を出している間は、寸法（3,700 = サウナ）をかくす（重なる）
            bp.dimension(dr, (0, 10, -0.8), (10, 10, -0.8), (-7, 7), "3,700", font)
            bp.dimension(dr, (10, 0, -0.8), (10, 10, -0.8), (7, 7), "3,700", font)
        # 表題欄（部屋の絵の左）: お店の名前、サウナ室と水風呂の温度
        name, sauna, water = self.shop
        rows = (name, t.TITLE_SAUNA_TEMP.format(v=sauna), t.TITLE_WATER_TEMP.format(v=water))
        width = max(font.text_width(r) for r in rows) + 12
        bp.title_block(max(16, ox + 20), 96, width, rows, font)

        confirming = px.frame_count < self.confirm_until
        for name, rect in self._buttons().items():
            armed = name == "new" and confirming
            if name in ("licenses", "memories", "achievements"):
                label = {"licenses": t.LICENSES_BUTTON, "memories": t.MEMORIES_BUTTON,
                         "achievements": t.BTN_ACHIEVEMENTS}[name]
                uikit.button(rect, label, self.font.font, "normal")
                continue
            label = t.TITLE_CONTINUE if name == "continue" else (t.TITLE_NEW if self.has_save else t.TITLE_START)
            if armed:
                label = t.BTN_AGAIN
            style = "armed" if armed else ("primary" if name == "continue" or not self.has_save else "normal")
            uikit.button(rect, label, self.font.font, style)
        if confirming:
            tw = self.font.font.text_width(t.TITLE_ERASE)
            tx = ox + (c.CORE_W * S - tw) // 2
            px.rect(tx - 8, 212, tw + 16, 20, C["ui0"])   # 下地を敷く（図面の寸法の字と重ならないように）
            px.rectb(tx - 8, 212, tw + 16, 20, C["pink"])
            px.text(tx, 216, t.TITLE_ERASE, C["pink"], self.font.font)

    def _logo(self, x, y, col):
        for i, ch in enumerate(LOGO):
            for row, line in enumerate(_GLYPHS[ch]):
                for col_i, bit in enumerate(line):
                    if bit == "1":
                        px.rect(x + (i * 6 + col_i) * LOGO_PX, y + row * LOGO_PX, LOGO_PX - 1, LOGO_PX - 1, col)
