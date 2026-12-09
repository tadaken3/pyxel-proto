"""HUD・操作バーのボタンの位置（部品の座標）。描画と当たり判定の両方がここを見る。"""

import const as c


class Layout:
    def __init__(self, screen_w):
        self.w = screen_w
        self.ox = (screen_w - c.CORE_W) // 2  # 基準 256 幅を中央に置くためのずれ

    # 操作バーのボタン: (x, y, w, h)
    @property
    def btn_manage(self):
        return self.ox + 2, c.BAR_Y, 28, c.BAR_H

    @property
    def btn_build(self):
        return self.ox + 32, c.BAR_Y, 32, c.BAR_H

    @property
    def btn_event(self):
        return self.ox + 66, c.BAR_Y, 28, c.BAR_H

    @property
    def btn_floor(self):
        return self.ox + 96, c.BAR_Y, 22, c.BAR_H

    @property
    def btn_speed(self):
        return self.ox + c.CORE_W - 42, c.BAR_Y, 40, c.BAR_H

    @property
    def msg_area(self):
        x = self.ox + 120
        return x, c.BAR_Y, self.btn_speed[0] - x - 2, c.BAR_H


def hit(rect, px, py):
    x, y, w, h = rect
    return x <= px < x + w and y <= py < y + h
