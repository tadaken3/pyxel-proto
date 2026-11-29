"""施設の位置・定員・行列と、客が歩く経路。Pyxel には依存しない。"""

import const as c


def lot_origin(index):
    col, row = index % c.LOT_COLS, index // c.LOT_COLS
    return c.LOT_X0 + col * (c.LOT_W + c.LOT_GAP), c.LOT_Y[row]


def door_x(index):
    return lot_origin(index)[0] + (c.LOT_W - c.SPRITE) // 2


def inside_door(index):
    """出入口を入ってすぐの位置。"""
    x, y = lot_origin(index)
    top_row = index < c.LOT_COLS
    return door_x(index), (y + c.LOT_H - c.SPRITE - 2 if top_row else y + 2)


def path(from_lot, lane_y, to_lot, dest):
    """いまの場所から目的地までの経由点。廊下では lane_y の高さを歩く。"""
    pts = []
    if from_lot is not None:
        pts += [inside_door(from_lot), (door_x(from_lot), lane_y)]
    if to_lot is not None:
        pts += [(door_x(to_lot), lane_y), inside_door(to_lot)]
    pts.append(dest)
    return pts


class Facility:
    def __init__(self, kind, lot):
        self.kind = kind
        self.lot = lot
        ox, oy = lot_origin(lot)
        self.spots = [(ox + dx, oy + dy) for dx, dy in c.SPOTS[kind]]
        self.occupants = [None] * len(self.spots)
        self.queue = []  # 廊下で空きを待っている客（先着順）

    @property
    def capacity(self):
        return len(self.spots)

    @property
    def used(self):
        return sum(o is not None for o in self.occupants)

    def free_spot(self):
        for i, o in enumerate(self.occupants):
            if o is None:
                return i
        return None

    def wait_point(self, position, lane_y):
        """行列の position 番目が廊下で立つ位置。"""
        return door_x(self.lot) + position * (c.SPRITE + 1), lane_y


class World:
    def __init__(self, lots):
        self.facilities = [Facility(kind, i) for i, kind in enumerate(lots) if kind]

    def pick(self, kind):
        """その種類の施設のうち、いちばん空いているもの。なければ None。"""
        found = [f for f in self.facilities if f.kind == kind]
        if not found:
            return None
        return min(found, key=lambda f: (f.used + len(f.queue)) / f.capacity)
