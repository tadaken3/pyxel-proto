"""部屋（施設）の位置・定員・行列と、客が歩く経路。Pyxel には依存しない。

部屋は床のマス目の上の長方形（x, y, 幅 w, 奥行き d マス）。上の部屋は廊下に面した下の辺に、
下の部屋は上の辺に出入口がある。客は廊下を歩き、出入口から出入りする。
"""

import const as c
from sim import facilities as fa


def room_side(room):
    return "up" if room["y"] < c.ZONES["down"][0] else "down"


class Facility:
    """1 つの部屋。room は game.rooms の 1 件（dict）。"""

    def __init__(self, room, outdoor_stage=False, item_bonus=None):
        self.outdoor_stage = outdoor_stage  # 1 階の手前が屋外のステージ（山あい）
        self.item_bonus = item_bonus if item_bonus is not None else {}  # 小物による質の上乗せ（種類 → 値。World と共有）
        self.id = room["id"]
        self.kind = room["kind"]
        self.group = fa.FACILITIES[self.kind]["group"]
        self.floor = room["floor"]
        self.occupants = []
        self.queue = []  # 廊下で空きを待っている客（先着順）
        self.broken = 0  # 故障して使えない残りのティック数
        self.uses = 0    # 今月使われた回数（傷みの計算用）
        self.geometry = None
        self.update(room)

    def update(self, room):
        """大きさやグレードが変わったら、席を作り直す。ストーブと温度はいつでも写す。"""
        self.stove, self.temp, self.wear = room["stove"], room["temp"], room["wear"]
        geometry = (room["x"], room["y"], room["w"], room["d"], room["level"])
        if geometry == self.geometry:
            return
        self.geometry = geometry
        self.x, self.y, self.w, self.d, self.level = geometry
        self.side = room_side(room)
        self.outdoor = self.outdoor_stage and self.floor == 0 and self.side == "down"
        self.spots, self.heights = fa.layout(self.kind, self.level, self.x, self.y, self.w, self.d, self.side)
        self.occupants += [None] * (len(self.spots) - len(self.occupants))
        for i, cu in enumerate(self.occupants):  # 広げて席の位置が変わったら座り直す
            if cu is not None and cu.state == "use":
                cu.x, cu.y = map(float, self.spots[i])

    # --- 位置（平面図の px）-------------------------------------------
    @property
    def rect(self):
        return self.x * c.CELL, self.y * c.CELL, (self.x + self.w) * c.CELL, (self.y + self.d) * c.CELL

    @property
    def door_x(self):
        """出入口の前に立つときの x（客の絵の左上）。"""
        return round((self.x + self.w / 2) * c.CELL - c.SPRITE / 2)

    @property
    def inside_door(self):
        """出入口を入ってすぐの位置。"""
        x0, y0, x1, y1 = self.rect
        return self.door_x, (y1 - c.SPRITE - 2 if self.side == "up" else y0 + 2)

    def wait_point(self, position, lane_y, right_x):
        """行列の position 番目が廊下で立つ位置。右へ並び、廊下の右はし（right_x）に着いたら左へ折り返す。"""
        step = c.SPRITE + 1
        room = max(0, (right_x - self.door_x) // step + 1)  # 右に並べる人数
        if position < room:
            return self.door_x + position * step, lane_y
        return max(0, self.door_x - (position - room + 1) * step), lane_y

    # --- 数字 ---------------------------------------------------------
    @property
    def capacity(self):
        return len(self.spots)

    @property
    def used(self):
        return sum(o is not None for o in self.occupants)

    @property
    def quality(self):
        """グレードで上がり、傷みで下がる。屋外の外気浴は上がる。"""
        bonus = c.OUTDOOR_QUALITY.get(self.kind, 0.0) if self.outdoor else 0.0
        bonus += self.item_bonus.get(self.kind, 0.0)
        return fa.quality(self.kind, self.level) + bonus - c.WEAR_QUALITY * self.wear

    @property
    def use_ticks(self):
        return fa.use_ticks(self.kind, self.level)

    def free_spot(self):
        for i, o in enumerate(self.occupants):
            if o is None:
                return i
        return None


def path(from_fac, lane_y, to_fac, dest, floor, to_floor, stairs_x):
    """いまの場所から目的地までの経由点。廊下では lane_y の高さを歩く。

    階がちがうときは廊下の右端の階段を通る。("floor", 階) は「ここで階を移る」の印。
    """
    pts = []
    if from_fac is not None:
        pts += [from_fac.inside_door, (from_fac.door_x, lane_y)]
    if floor != to_floor:
        pts += [(stairs_x, lane_y), ("floor", to_floor)]
    if to_fac is not None:
        pts += [(to_fac.door_x, lane_y), to_fac.inside_door]
    pts.append(dest)
    return pts


class World:
    def __init__(self, rooms, outdoor=False):
        self.outdoor = outdoor
        self.item_bonus = {}  # 小物による質の上乗せ（game が書きかえる。施設と共有）
        self.by_id = {}
        self.sync(rooms)

    @property
    def facilities(self):
        return list(self.by_id.values())

    def sync(self, rooms):
        """部屋の一覧に合わせて施設を作り直す。なくなった施設を返す。"""
        alive = {r["id"] for r in rooms}
        removed = [self.by_id.pop(i) for i in list(self.by_id) if i not in alive]
        for room in rooms:
            fac = self.by_id.get(room["id"])
            if fac is None:
                self.by_id[room["id"]] = Facility(room, self.outdoor, self.item_bonus)
            else:
                fac.update(room)
        return removed

    def kinds(self):
        return {f.kind for f in self.by_id.values()}

    def pick(self, kinds, score=None):
        """kinds のどれかの施設を 1 つ選ぶ。空きがあれば良いもの（score。なければ質）、なければ行列の短いもの。"""
        found = [f for f in self.by_id.values() if f.kind in kinds and not f.broken]
        if not found:
            return None
        free = [f for f in found if f.free_spot() is not None and not f.queue]
        if free:
            return max(free, key=lambda f: (score(f) if score else f.quality, -f.used / f.capacity))
        return min(found, key=lambda f: len(f.queue) / f.capacity)
