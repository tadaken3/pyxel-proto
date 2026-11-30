"""区画・廊下・ボタンの位置。描画と当たり判定の両方がここを見る。"""

import const as c


class Layout:
    def __init__(self, screen_w):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2  # 基準 256 幅を中央に置くためのずれ

    def lot(self, index):
        """区画の位置。どの階でも同じ並びなので、階をまたいだ通し番号でもよい。"""
        index %= c.LOTS_PER_FLOOR
        col, row = index % c.LOT_COLS, index // c.LOT_COLS
        x = self.ox + c.LOT_X0 + col * (c.LOT_W + c.LOT_GAP)
        return x, c.LOT_Y[row], c.LOT_W, c.LOT_H

    def lot_at(self, px, py):
        """タップされた区画（階の中での番号 0〜7）。"""
        for i in range(c.LOTS_PER_FLOOR):
            x, y, w, h = self.lot(i)
            if x <= px < x + w and y <= py < y + h:
                return i
        return None

    # 操作バーのボタン: (x, y, w, h)
    @property
    def btn_manage(self):
        return self.ox + 2, c.BAR_Y, 30, c.BAR_H

    @property
    def btn_event(self):
        return self.ox + 34, c.BAR_Y, 44, c.BAR_H

    @property
    def btn_floor(self):
        return self.ox + 80, c.BAR_Y, 22, c.BAR_H

    @property
    def btn_speed(self):
        return self.ox + c.CORE_W - 42, c.BAR_Y, 40, c.BAR_H

    @property
    def msg_area(self):
        x = self.ox + 104
        return x, c.BAR_Y, self.btn_speed[0] - x - 2, c.BAR_H


def hit(rect, px, py):
    x, y, w, h = rect
    return x <= px < x + w and y <= py < y + h
