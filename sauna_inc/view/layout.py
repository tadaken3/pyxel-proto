"""区画・廊下・ボタンの位置。描画と当たり判定の両方がここを見る。"""

import const


class Layout:
    def __init__(self, screen_w):
        self.w = screen_w
        self.ox = (screen_w - const.CORE_W) // 2  # 基準 256 幅を中央に置くためのずれ

    def lot(self, index):
        col, row = index % const.LOT_COLS, index // const.LOT_COLS
        x = self.ox + const.LOT_X0 + col * (const.LOT_W + const.LOT_GAP)
        return x, const.LOT_Y[row], const.LOT_W, const.LOT_H

    def lot_at(self, px, py):
        for i in range(const.LOT_COLS * const.LOT_ROWS):
            x, y, w, h = self.lot(i)
            if x <= px < x + w and y <= py < y + h:
                return i
        return None

    # 操作バーのボタン: (x, y, w, h)
    @property
    def btn_manage(self):
        return self.ox + 2, const.BAR_Y, 34, const.BAR_H

    @property
    def btn_event(self):
        return self.ox + 38, const.BAR_Y, 48, const.BAR_H

    @property
    def btn_speed(self):
        return self.ox + const.CORE_W - 42, const.BAR_Y, 40, const.BAR_H

    @property
    def msg_area(self):
        x = self.ox + 88
        return x, const.BAR_Y, self.btn_speed[0] - x - 2, const.BAR_H


def hit(rect, px, py):
    x, y, w, h = rect
    return x <= px < x + w and y <= py < y + h
