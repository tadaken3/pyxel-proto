"""施設の位置・定員・行列と、客が歩く経路。Pyxel には依存しない。"""

import const as c
from sim import facilities as fa


def floor_of(index):
    return index // c.LOTS_PER_FLOOR


def lot_origin(index):
    """区画の左上（どの階でも同じ並び）。"""
    index %= c.LOTS_PER_FLOOR
    col, row = index % c.LOT_COLS, index // c.LOT_COLS
    return c.LOT_X0 + col * (c.LOT_W + c.LOT_GAP), c.LOT_Y[row]


def door_x(index):
    return lot_origin(index)[0] + (c.LOT_W - c.SPRITE) // 2


def inside_door(index):
    """出入口を入ってすぐの位置。"""
    x, y = lot_origin(index)
    top_row = index % c.LOTS_PER_FLOOR < c.LOT_COLS
    return door_x(index), (y + c.LOT_H - c.SPRITE - 2 if top_row else y + 2)


def path(from_lot, lane_y, to_lot, dest, floor, to_floor):
    """いまの場所から目的地までの経由点。廊下では lane_y の高さを歩く。

    階がちがうときは廊下の右端の階段を通る。("floor", 階) は「ここで階を移る」の印。
    """
    pts = []
    if from_lot is not None:
        pts += [inside_door(from_lot), (door_x(from_lot), lane_y)]
    if floor != to_floor:
        pts += [(c.STAIRS_X, lane_y), ("floor", to_floor)]
    if to_lot is not None:
        pts += [(door_x(to_lot), lane_y), inside_door(to_lot)]
    pts.append(dest)
    return pts


class Facility:
    def __init__(self, kind, lot, level):
        self.kind = kind
        self.group = fa.FACILITIES[kind]["group"]
        self.lot = lot
        self.floor = floor_of(lot)
        self.occupants = []
        self.queue = []  # 廊下で空きを待っている客（先着順）
        self.set_level(level)

    def set_level(self, level):
        self.level = level
        ox, oy = lot_origin(self.lot)
        self.spots = [(ox + dx, oy + dy) for dx, dy in fa.spots(self.kind, level)]
        self.occupants += [None] * (len(self.spots) - len(self.occupants))
        for i, cu in enumerate(self.occupants):  # 増設で席の位置が変わったら座り直す
            if cu is not None and cu.state == "use":
                cu.x, cu.y = map(float, self.spots[i])

    @property
    def capacity(self):
        return len(self.spots)

    @property
    def used(self):
        return sum(o is not None for o in self.occupants)

    @property
    def quality(self):
        return fa.quality(self.kind, self.level)

    @property
    def use_ticks(self):
        return fa.use_ticks(self.kind, self.level)

    def free_spot(self):
        for i, o in enumerate(self.occupants):
            if o is None:
                return i
        return None

    def wait_point(self, position, lane_y):
        """行列の position 番目が廊下で立つ位置。"""
        return door_x(self.lot) + position * (c.SPRITE + 1), lane_y


class World:
    def __init__(self, lots, levels):
        self.by_lot = {}
        self.sync(lots, levels)

    @property
    def facilities(self):
        return list(self.by_lot.values())

    def sync(self, lots, levels):
        """区画の内容に合わせて施設を作り直す。なくなった施設を返す。"""
        removed = []
        for i, kind in enumerate(lots):
            fac = self.by_lot.get(i)
            if fac is not None and fac.kind != kind:
                removed.append(self.by_lot.pop(i))
                fac = None
            if kind and fac is None:
                self.by_lot[i] = Facility(kind, i, levels[i])
            elif kind and fac.level != levels[i]:
                fac.set_level(levels[i])
        return removed

    def kinds(self):
        return {f.kind for f in self.by_lot.values()}

    def pick(self, kinds):
        """kinds のどれかの施設を 1 つ選ぶ。空きがあれば質の高いもの、なければ行列の短いもの。"""
        found = [f for f in self.by_lot.values() if f.kind in kinds]
        if not found:
            return None
        free = [f for f in found if f.free_spot() is not None and not f.queue]
        if free:
            return max(free, key=lambda f: (f.quality, -f.used / f.capacity))
        return min(found, key=lambda f: len(f.queue) / f.capacity)
