"""タイトル画面: 雪の湖畔のサウナ小屋（コンセプトムービーの最初の絵）を、奥行きのある絵で描く。

ボタンの位置とタップは部品の座標（256×144）、絵は実際の画面の解像度で描く。
"""

import math

import pyxel as px

import const as c
import text_ja as t
from view import iso as isov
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
    def __init__(self, screen_w, font, has_save):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2
        self.font = font
        self.has_save = has_save
        self.confirm_until = 0  # 「はじめから」でセーブを消す確認の期限

    def _buttons(self):
        lic = {"licenses": (self.ox + c.CORE_W - 56, 2, 52, 14)}  # 右上の小さいボタン
        if self.has_save:
            return {"continue": (self.ox + 46, 118, 78, 20), "new": (self.ox + 132, 118, 78, 20), **lic}
        return {"new": (self.ox + 89, 118, 78, 20), **lic}

    def tap(self, tx, ty):
        """"continue" / "new" / "licenses" を返す。セーブがあるときの「はじめから」は 2 タップで確定。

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
        # 夜空と星
        for y in range(0, 190):
            k = min(3, y * 4 // 190)
            col = ("night0", "night1", "night2", "night3")[k]
            if k < 3 and (y * 4) % 190 > 170 and y % 2:
                col = ("night0", "night1", "night2", "night3")[k + 1]
            px.line(0, y, W - 1, y, C[col])
        for i in range(70):
            sx, sy = (i * 97) % W, (i * 53) % 150
            if (f // 20 + i) % 9:
                px.pset(sx, sy, C["text"] if i % 4 else C["win1"])
        px.circ(ox + 440, 40, 11, C["win0"])  # 月
        px.circ(ox + 445, 36, 9, C["night1"])
        # 遠くの山
        for x in range(W):
            h = 50 + 18 * math.sin(x / 61) + 7 * math.sin(x / 19 + 2)
            px.line(x, 196 - h, x, 196, C["bldg1"])
            if h > 62:
                px.line(x, 196 - h, x, 196 - h + (h - 62) // 2, C["haze0"])
        # 湖と月の映りこみ
        px.rect(0, 196, W, H - 196, C["night1"])
        for i in range(40):
            rx = (i * 61 + f // 5) % W
            ry = 200 + (i * 13) % 80
            px.line(rx, ry, rx + 6, ry, C["night2"])
        for k in range(8):
            wy = 200 + k * 9
            ww = 18 - k * 2 + (f // 8 + k) % 3
            px.line(ox + 440 - ww, wy, ox + 440 + ww, wy, C["win0"] if k % 2 == 0 else C["dusk"])
        # 雪の岸
        shore = [(0, 190), (ox + 300, 190), (ox + 330, 214), (0, 236)]
        px.tri(*shore[0], *shore[1], *shore[2], C["snow"])
        px.tri(*shore[0], *shore[2], *shore[3], C["snow"])
        px.rect(0, 236, ox + 120, H - 236, C["snow"])
        px.tri(ox + 120, 236, ox + 120, H, ox + 200, H, C["snow"])
        for i in range(30):
            px.pset((i * 37) % (ox + 280), 196 + (i * 11) % 40, C["tile1"])
        # 小屋（斜めの立体）
        iso = isov.Iso(W, ox=ox + 168, oy=158, tw=12, th=6)
        iso.box(0, 0, 7, 5, 0, 34, C["cedar2"], C["cedar1"], C["cedar0"], C["line"])
        for z in range(5, 34, 5):  # 板張り
            px.line(*iso.p(0, 5, z), *iso.p(7, 5, z), C["cedar0"])
            px.line(*iso.p(7, 0, z), *iso.p(7, 5, z), C["line"])
        iso.quad(iso.p(1.4, 5, 11), iso.p(3.6, 5, 11), iso.p(3.6, 5, 25), iso.p(1.4, 5, 25), C["win0"])  # 窓
        px.line(*iso.p(2.5, 5, 11), *iso.p(2.5, 5, 25), C["cedar0"])
        px.line(*iso.p(1.4, 5, 18), *iso.p(3.6, 5, 18), C["cedar0"])
        d0, d1 = iso.p(7, 1.5, 0), iso.p(7, 3.2, 26)  # 扉
        iso.quad(d0, iso.p(7, 3.2, 0), d1, iso.p(7, 1.5, 26), C["line"])
        # 雪の積もった屋根（切妻）
        r = [iso.p(-0.4, -0.4, 34), iso.p(7.4, -0.4, 34), iso.p(7.4, 5.4, 34), iso.p(-0.4, 5.4, 34)]
        ridge0, ridge1 = iso.p(-0.4, 2.5, 52), iso.p(7.4, 2.5, 52)
        iso.quad(r[3], r[2], ridge1, ridge0, C["snow"])
        px.tri(*r[2], *r[1], *ridge1, C["tile1"])
        px.line(*r[3], *r[2], C["tile0"])
        px.line(*ridge0, *ridge1, C["text"])
        cx0, cy0 = iso.p(5.2, 1.0, 46)  # 煙突と湯気
        px.rect(cx0 - 3, cy0 - 14, 7, 18, C["stone0"])
        px.rect(cx0 - 4, cy0 - 16, 9, 3, C["snow"])
        for k in range(10):
            sy = cy0 - 18 - ((f // 4 + k * 6) % 30)
            px.circ(cx0 + int(4 * math.sin(k + f / 20)), sy, 2 + k % 2, C["stone2"] if k % 3 else C["tile2"])
        # 桟橋と、ととのいイスの客
        iso.box(7.6, 2.0, 11.5, 3.4, 0, 2, C["deck2"], C["deck0"], C["deck1"])
        iso.box(9.4, 2.2, 10.9, 3.1, 2, 2, C["towel0"], C["metal2"], C["metal1"])
        isov.person(*iso.p(10.1, 2.6, 6), 5, "lie")
        # 木（雪をかぶった）
        for tx, ty, sc in ((ox + 40, 214, 1.3), (ox + 76, 222, 1.0), (ox + 300, 206, 1.1)):
            isov.tree(tx, ty, sc)
            px.tri(tx - 4, ty - 4 - 3 * int(7 * sc) - 6, tx + 4, ty - 4 - 3 * int(7 * sc) - 6,
                   tx, ty - 4 - 3 * int(7 * sc) - 14, C["snow"])

        # ロゴ
        logo_w = len(LOGO) * 6 * LOGO_PX - LOGO_PX
        lx = ox + (c.CORE_W * S - logo_w) // 2
        self._logo(lx + 3, 34, C["accent0"])
        self._logo(lx, 30, C["gold"])
        uikit.big_hat(lx - 42, 36, True)
        sub = t.TITLE_SUB
        tw = self.font.font.text_width(sub)
        px.text(ox + (c.CORE_W * S - tw) // 2, 76, sub, C["text"], self.font.font)

        confirming = px.frame_count < self.confirm_until
        for name, rect in self._buttons().items():
            armed = name == "new" and confirming
            if name == "licenses":
                uikit.button(rect, t.LICENSES_BUTTON, self.font.font, "normal")
                continue
            label = t.TITLE_CONTINUE if name == "continue" else (t.TITLE_NEW if self.has_save else t.TITLE_START)
            if armed:
                label = t.BTN_AGAIN
            style = "armed" if armed else ("primary" if name == "continue" or not self.has_save else "normal")
            uikit.button(rect, label, self.font.font, style)
        if confirming:
            tw = self.font.font.text_width(t.TITLE_ERASE)
            px.text(ox + (c.CORE_W * S - tw) // 2, 216, t.TITLE_ERASE, C["pink"], self.font.font)

    def _logo(self, x, y, col):
        for i, ch in enumerate(LOGO):
            for row, line in enumerate(_GLYPHS[ch]):
                for col_i, bit in enumerate(line):
                    if bit == "1":
                        px.rect(x + (i * 6 + col_i) * LOGO_PX, y + row * LOGO_PX, LOGO_PX, LOGO_PX, col)
