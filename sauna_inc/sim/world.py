"""部屋（施設）の位置・定員・行列と、客が歩く経路。Pyxel には依存しない。

部屋は床のマス目の上の長方形（x, y, 幅 w, 奥行き d マス）。上の部屋は廊下に面した下の辺に、
下の部屋は上の辺に出入口がある。客は廊下を歩き、出入口から出入りする。
更衣室だけは奥から手前まで建物を横切り（side は "full"）、廊下がそのまま中を通る。
"""

import const as c
from sim import facilities as fa


def room_side(room):
    if room["d"] == c.GRID_H:
        return fa.room_side_of(room["kind"]) or "full"
    return "up" if room["y"] < c.ZONES["down"][0] else "down"


class Facility:
    """1 つの部屋。room は game.rooms の 1 件（dict）。"""

    def __init__(self, room, outdoor_stage=False, item_bonus=None):
        self.outdoor_stage = outdoor_stage  # 屋外が自然の庭のステージ（山あい）
        self.rooftop = False  # ビルの屋上にある（World が決める）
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
        self.displaced = []  # せまくして席がなくなった客（Game._rooms_changed が引き取る）
        self.bounds = (0, None)  # 行列が並べる廊下の範囲（左, 右。右が None なら階段まで）。World が決める
        self.update(room)

    def update(self, room):
        """大きさやグレードが変わったら、席を作り直す。ストーブと温度はいつでも写す。"""
        self.stove, self.temp, self.wear = room["stove"], room["temp"], room["wear"]
        if room["kind"] != self.kind:  # 改修で種類が変わった（ドライサウナ → ロウリュサウナ）。席はそのまま
            self.kind = room["kind"]
            self.group = fa.FACILITIES[self.kind]["group"]
        geometry = (room["x"], room["y"], room["w"], room["d"], room["level"])
        if geometry == self.geometry:
            return
        self.geometry = geometry
        self.x, self.y, self.w, self.d, self.level = geometry
        self.side = room_side(room)
        # open: 屋外（浴場の手前の列）にある。outdoor: そのうえ自然の庭（山あいの 1 階）で、森と川の上乗せがつく
        self.open = self.side == "down" and fa.zone(self.kind) != "front"
        self.outdoor = self.outdoor_stage and self.floor == 0 and self.open
        self.spots, self.heights = fa.layout(self.kind, self.level, self.x, self.y, self.w, self.d, self.side)
        self.occupants += [None] * (len(self.spots) - len(self.occupants))
        # せまくして席がへった: なくなった席の客は立ってもらう（Game が次へ進ませる）。席の数と名簿をそろえる
        self.displaced = [cu for cu in self.occupants[len(self.spots):] if cu is not None]
        del self.occupants[len(self.spots):]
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
        if self.side == "hall":  # 名物の大きな部屋: 左の壁（廊下の突き当たり）が入口
            return self.x * c.CELL - c.SPRITE - 1
        return round((self.x + self.w / 2) * c.CELL - c.SPRITE / 2)

    @property
    def inside_door(self):
        """出入口を入ってすぐの位置。"""
        x0, y0, x1, y1 = self.rect
        if self.side == "full":  # 更衣室: 通路のまん中
            return self.door_x, c.CORRIDOR_Y + (c.CORRIDOR_H - c.SPRITE) // 2
        if self.side == "hall":  # 入ってすぐの、廊下のつづき
            return x0 + 4, c.CORRIDOR_Y + (c.CORRIDOR_H - c.SPRITE) // 2
        return self.door_x, (y1 - c.SPRITE - 2 if self.side == "up" else y0 + 2)

    def wait_point(self, position, lane_y, right_x, leaving=False):
        """行列の position 番目が廊下で立つ位置。右へ並び、廊下の右はし（right_x）に着いたら左へ折り返す。

        ロビーの部屋の行列はロビーの中、浴場の部屋の行列は浴場の中に並ぶ（更衣室をまたがない）。
        更衣室は、来た客がロビー側（左）、帰る客（leaving）が浴場側（右）に並ぶ。
        """
        step = c.SPRITE + 1
        left, right = self.bounds[0], right_x if self.bounds[1] is None else self.bounds[1]
        if self.side == "full":
            x0, _, x1, _ = self.rect
            if leaving:
                return min(right_x, x1 + 2 + position * step), lane_y
            return max(0, x0 - c.SPRITE - 2 - position * step), lane_y
        start = max(left, min(right, self.door_x))
        room = max(0, (right - start) // step + 1)  # 右に並べる人数
        if position < room:
            return start + position * step, lane_y
        return max(left, start - (position - room + 1) * step), lane_y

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
        bonus += c.ROOFTOP_QUALITY.get(self.kind, 0.0) if self.rooftop else 0.0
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


def walk_cells(from_fac, to_fac, stairs_x):
    """部屋の出入口から次の部屋の出入口まで、廊下を歩く距離（マス）。階がちがえば右端の階段を回る。"""
    if from_fac.floor == to_fac.floor:
        px = abs(from_fac.door_x - to_fac.door_x)
    else:
        px = abs(from_fac.door_x - stairs_x) + abs(to_fac.door_x - stairs_x) + c.FLOW_STAIRS * c.CELL
    return px / c.CELL


def flow(from_fac, to_fac, stairs_x):
    """動線の良さ（FLOW_MIN〜1.0）。前の部屋から近ければ 1.0。遠いほど、汗が冷えて・体が温まり直して、次の部屋の質が下がる。"""
    if from_fac is None or to_fac is None:
        return 1.0
    over = (walk_cells(from_fac, to_fac, stairs_x) - c.FLOW_FREE) / (c.FLOW_FAR - c.FLOW_FREE)
    return 1.0 - (1.0 - c.FLOW_MIN) * min(1.0, max(0.0, over))


# 動線の相手: その種類の部屋を置くとき、どの種類からの（までの）距離を見るか。前から順に、ある中でいちばん近い部屋
FLOW_PARTNERS = {"water": (("warm",),), "rest": (("water",), ("warm",)), "warm": (("water",),)}


class _Door:
    """まだ建っていない部屋の出入口（動線の目安用）。"""

    def __init__(self, floor, x, w):
        self.floor, self.door_x = floor, round((x + w / 2) * c.CELL - c.SPRITE / 2)


class World:
    def __init__(self, rooms, outdoor=False, rooftop=False, river=None):
        self.outdoor = outdoor
        self.rooftop = rooftop  # ビルの中の店: 屋外は屋上（2 階）だけ
        self.river = river      # 川の (左, 右) の列。庭の水風呂は、この上にあるときだけ川の水風呂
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
        for fac in self.by_id.values():  # 屋外かどうかは、ステージの形で決まる
            if self.rooftop:
                fac.open = fac.floor > 0 and fa.zone(fac.kind) != "front"
                fac.rooftop = fac.open
            fac.outdoor = self.outdoor and fac.floor == 0 and fac.open
            if fac.outdoor and fac.kind == "water" and self.river is not None:
                fac.outdoor = self.river[0] <= fac.x and fac.x + fac.w <= self.river[1]
        gate = next((f for f in self.by_id.values() if f.side == "full"), None)  # 更衣室（名物の部屋は "hall"）
        for fac in self.by_id.values():  # 行列が更衣室をまたがないように、並べる範囲を決める
            if gate is None or fac.floor > 0 or fac is gate:
                fac.bounds = (0, None)
            elif fac.x < gate.x:
                fac.bounds = (0, gate.x * c.CELL - c.SPRITE - 1)
            else:
                fac.bounds = ((gate.x + gate.w) * c.CELL + 1, None)
        return removed

    def flow_preview(self, kind, floor, x, w, stairs_x, ignore=None):
        """そこに置いたときの動線の目安: (相手の施設, 歩くマス, 動線の良さ)。動線に関係ない種類・相手がまだない店は None。

        水風呂はサウナから、外気浴は水風呂から（なければサウナから）、サウナは水風呂まで。お風呂は動線に関係ない。ignore は動かしている部屋の id。
        """
        door = _Door(floor, x, w)
        for groups in FLOW_PARTNERS.get(fa.FACILITIES.get(kind, {}).get("group"), ()):
            found = [f for f in self.by_id.values() if f.group in groups and f.id != ignore]
            if found:
                fac = min(found, key=lambda f: walk_cells(f, door, stairs_x))
                return fac, walk_cells(fac, door, stairs_x), flow(fac, door, stairs_x)
        return None

    def inner_kinds(self):
        """更衣室の先（2 階）にもある、ロビーの種類（食堂・休憩所）。湯着のまま寄れる。"""
        return {f.kind for f in self.by_id.values() if f.floor > 0 and fa.zone(f.kind) == "front"}

    def kinds(self):
        return {f.kind for f in self.by_id.values()}

    def pick(self, kinds, score=None, where=None, picky=0.0):
        """kinds のどれかの施設を 1 つ選ぶ。空きがあれば良いもの（score。なければ質）、なければ行列の短いもの。
        where があれば、それに合う施設だけから選ぶ。
        picky があれば、いちばん合う施設の picky 倍に届かない施設は選ばない（空いていても入らず、合うほうに並ぶ）。"""
        found = [f for f in self.by_id.values() if f.kind in kinds and not f.broken and (where is None or where(f))]
        if not found:
            return None
        if score and picky and len(found) > 1:
            floor = picky * max(score(f) for f in found)
            found = [f for f in found if score(f) >= floor]
        free = [f for f in found if f.free_spot() is not None and not f.queue]
        if free:
            return max(free, key=lambda f: (score(f) if score else f.quality, -f.used / f.capacity))
        return min(found, key=lambda f: len(f.queue) / f.capacity)
