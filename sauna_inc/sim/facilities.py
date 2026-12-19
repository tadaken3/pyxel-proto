"""施設の一覧: 大きさ・建設費・定員の決まり方・所要時間・質。Pyxel には依存しない。

部屋は床のマス目に好きな大きさで置く（幅 w × 奥行き d マス）。定員は広さで決まる。
グレード（Lv1〜3）は質を上げる（受付だけはグレードで窓口が増える）。
"""

import const as c

MAX_LEVEL = 3
QUALITY_PER_LEVEL = 0.05

# size: (最小の幅, 最小の奥行き), (最大の幅, 最大の奥行き), (建てるときの幅, 奥行き)
# cost: 建てるときの大きさでの建設費。広さに比例する（cell_cost は広げるときの 1 マスあたり）
# per_cell: 1 マスあたりの定員（サウナと受付は別の決まり方）
# group: 客の行き先としての分類。ticks: 1 回の利用にかかるティック数
# zone: 置ける場所。front（ロビー: 更衣室より入口の側）/ gate（更衣室: 建物を横切り、ロビーと浴場を分ける）/
#       bath（浴場の奥の列: 屋内）/ open（浴場の手前の列: 屋外）。upstairs: ロビーのものだが 2 階にも置ける
FACILITIES = {
    "reception": dict(group="reception", zone="front", size=((4, 2), (4, 2), (4, 2)), cost=0, up_cost=3_750_000,
                      ticks=(20, 16, 12)),
    # 更衣室: 受付のあとに着替え、帰る前にまた着替える。せまいと入口が混む。
    # 奥から手前まで建物を横切る（通り抜ける）。定員は、通路をのぞいた上下の 3 行ずつで数える
    "locker": dict(group="locker", zone="gate", size=((2, 2), (6, 4), (3, 2)), cost=3_000_000, up_cost=2_000_000,
                   ticks=12, per_cell=0.75),
    "sauna": dict(group="warm", size=((3, 1), (8, 4), (4, 2)), cost=12_500_000, up_cost=6_250_000, ticks=150,
                  quality=0.85),
    "loyly": dict(group="warm", size=((3, 1), (8, 4), (4, 2)), cost=22_500_000, up_cost=8_750_000, ticks=150,
                  quality=1.0),
    # テントサウナ: 安くて小さい。屋外（山あいの 1 階の手前）にだけ建てられ、ストーブは薪だけ
    "tent": dict(group="warm", size=((3, 2), (5, 3), (3, 2)), cost=2_000_000, up_cost=1_000_000, ticks=150,
                 quality=0.95, zone="open", outdoor_only=True),
    # スチームサウナ・塩サウナ: 低温多湿でビギナー向け。温度は決まっていて（fixed_temp）、ストーブはない（蒸気のボイラー）。
    # match: 慣れ（ビギナー / ふつう / ガチ勢）ごとの合い方。ガチ勢には物足りない
    "steam": dict(group="warm", size=((3, 1), (8, 4), (4, 2)), cost=10_000_000, up_cost=5_000_000, ticks=150,
                  quality=0.9, fixed_temp=55, match=(1.0, 0.85, 0.45)),
    "salt": dict(group="warm", size=((3, 1), (6, 4), (4, 2)), cost=14_000_000, up_cost=6_000_000, ticks=150,
                 quality=0.95, fixed_temp=50, match=(1.0, 0.9, 0.5)),
    "water": dict(group="water", size=((2, 2), (6, 4), (3, 2)), cost=10_000_000, up_cost=5_000_000, ticks=40,
                  per_cell=0.5),
    # 洗い場（カラン）: 更衣室のあとに体を洗う。洗ったお客さんは店をあまり汚さない
    "wash": dict(group="wash", size=((2, 2), (6, 4), (3, 2)), cost=4_000_000, up_cost=2_500_000, ticks=20,
                 per_cell=1.0),
    # シングル水風呂: 9℃ でいつも冷たい（全体の水風呂の温度とは別）。ガチ勢が遠くから来て、ビギナーは避ける
    "single": dict(group="water", size=((2, 2), (4, 3), (2, 2)), cost=14_000_000, up_cost=6_000_000, ticks=30,
                   per_cell=0.5, quality=1.05),
    "rest": dict(group="rest", zone="open", size=((2, 2), (8, 5), (3, 2)), cost=7_500_000, up_cost=5_000_000,
                 ticks=90, quality=0.8, per_cell=0.5),
    # 内気浴: 屋内でやすむ。外気浴より少し質が低いが、屋内の列に置ける
    "indoor_rest": dict(group="rest", size=((2, 2), (8, 5), (3, 2)), cost=7_500_000, up_cost=5_000_000, ticks=90,
                        quality=0.72, per_cell=0.5),
    "bath": dict(group="bath", size=((3, 2), (8, 5), (4, 3)), cost=13_750_000, up_cost=6_250_000, ticks=120,
                 per_cell=0.42),
    "open_bath": dict(group="bath", zone="open", size=((3, 2), (8, 5), (4, 3)), cost=20_000_000, up_cost=7_500_000, ticks=130,
                      per_cell=0.3),
    "soda": dict(group="bath", size=((3, 2), (6, 4), (4, 3)), cost=16_250_000, up_cost=7_000_000, ticks=180,
                 per_cell=0.3),
    "jet": dict(group="bath", size=((3, 2), (6, 4), (4, 3)), cost=15_000_000, up_cost=7_000_000, ticks=90,
                per_cell=0.3),
    "lounge": dict(group="lounge", zone="front", upstairs=True, size=((3, 2), (8, 5), (4, 3)), cost=17_500_000, up_cost=6_250_000, ticks=150,
                   per_cell=0.34),
    "restaurant": dict(group="restaurant", zone="front", upstairs=True, size=((3, 2), (8, 5), (4, 3)),
                       cost=12_500_000, up_cost=6_250_000, ticks=150, price=1_200, per_cell=0.34),
    "shop": dict(group="shop", zone="front", size=((2, 2), (6, 4), (3, 2)), cost=6_000_000, up_cost=5_000_000, ticks=40,
                 price=1_500, per_cell=0.34),
}
def _fix_depth():
    """奥行きを c.ROOM_D に決める。建てるときの幅は前の広さに近くし、1 マスあたりの建設費は変えない。"""
    for spec in FACILITIES.values():
        (min_w, _), (max_w, _), (dw, dd) = spec["size"]
        w = dw if spec["group"] == "reception" else max(min_w, round(dw * dd / c.ROOM_D))
        spec["cost"] = round(spec["cost"] * w * c.ROOM_D / (dw * dd), -4)
        d = c.GRID_H if spec.get("zone") == "gate" else c.ROOM_D  # 更衣室は建物を横切る
        spec["size"] = ((min_w, d), (max_w, d), (w, d))


_fix_depth()
BUILDABLE = [k for k in FACILITIES if k not in ("reception", "locker")]  # 建設メニューに出す順（受付と更衣室は 1 つずつ）
REST_KINDS = tuple(k for k, f in FACILITIES.items() if f["group"] == "rest")
BATH_KINDS = tuple(k for k, f in FACILITIES.items() if f["group"] == "bath")
WARM_KINDS = ("loyly", "tent", "sauna", "salt", "steam")  # 質の高い順
MILD_KINDS = tuple(k for k, f in FACILITIES.items() if "fixed_temp" in f)  # 低温のサウナ（スチーム・塩）
CONVERT = {"sauna": "loyly"}  # 改修: ドライサウナ → ロウリュサウナ（広さ・グレード・こだわりはそのまま）
SEAT_STEP = 8      # サウナのベンチで 1 人が座る幅（平面図の px）
STOVE_W = 12       # サウナのストーブが取る幅


def size_limits(kind):
    return FACILITIES[kind]["size"]


def default_size(kind):
    return FACILITIES[kind]["size"][2]


def area_ratio(kind, w, d):
    """建てるときの大きさに対する広さの割合（費用・光熱費の倍率）。"""
    dw, dd = default_size(kind)
    return (w * d) / (dw * dd)


def build_cost(kind, w, d):
    cost = FACILITIES[kind]["cost"] * area_ratio(kind, w, d)
    return int(round(cost / 10_000) * 10_000)


def expand_cost(kind, w, d, nw, nd):
    """広げる費用 = 広げた後の建設費 − 今の建設費（最低 ¥1,000）。"""
    return max(250_000, build_cost(kind, nw, nd) - build_cost(kind, w, d))


def upgrade_cost(kind, level):
    """いまのグレードから 1 つ上げる費用。上限なら None。"""
    return None if level >= MAX_LEVEL else FACILITIES[kind]["up_cost"] * level


def zone(kind):
    return FACILITIES[kind].get("zone", "bath")


def upstairs(kind):
    return FACILITIES[kind].get("upstairs", False)


def fixed_temp(kind):
    """温度が決まっているサウナ（スチーム・塩）の温度。変えられるサウナ室や、ほかの部屋は None。"""
    return FACILITIES[kind].get("fixed_temp")


def start_stove(kind):
    """建てたときのストーブ。テントは薪だけ、スチーム・塩はボイラーだけ（どちらも入れかえられない）。"""
    return "wood" if kind == "tent" else "boiler" if fixed_temp(kind) is not None else "electric"


def convert_cost(kind, w, d, level):
    """改修の費用: 改修後との建設費・グレード代の差に、工事の手間（c.CONVERT_RATE）をかける。できなければ None。"""
    to = CONVERT.get(kind)
    if to is None:
        return None
    diff = build_cost(to, w, d) - build_cost(kind, w, d)
    diff += sum((FACILITIES[to]["up_cost"] - FACILITIES[kind]["up_cost"]) * lv for lv in range(1, level))
    return int(round(max(0, diff) * c.CONVERT_RATE / 10_000) * 10_000)


def outdoor_only(kind):
    return FACILITIES[kind].get("outdoor_only", False)


def quality(kind, level):
    return FACILITIES[kind].get("quality", 1.0) + QUALITY_PER_LEVEL * (level - 1)


def use_ticks(kind, level):
    ticks = FACILITIES[kind]["ticks"]
    return ticks[level - 1] if isinstance(ticks, tuple) else ticks


# --- 席の位置 --------------------------------------------------------------
def _grid(x0, y0, w, h, n):
    """幅 w × 高さ h の範囲に n 個の席を、なるべく均等な格子に並べる（客の絵の左上）。"""
    if n <= 0:
        return []
    cols = max(1, min(n, round((n * w / max(h, 1)) ** 0.5)))
    rows = (n + cols - 1) // cols
    sx, sy = w / cols, h / rows
    spots = []
    for i in range(n):
        r, k = divmod(i, cols)
        spots.append((round(x0 + sx * (k + 0.5) - c.SPRITE / 2), round(y0 + sy * (r + 0.5) - c.SPRITE / 2)))
    return spots


def layout(kind, level, x, y, w, d, side):
    """部屋の席の位置（客の絵の左上、平面図の座標）と、それぞれの高さ（サウナのひな壇）。

    x, y, w, d はマス。side は "up"（出入口が下）/ "down"（出入口が上）/ "full"（更衣室: まん中が通路）。
    """
    X0, Y0, W, D = x * c.CELL, y * c.CELL, w * c.CELL, d * c.CELL
    fac = FACILITIES[kind]
    if fac["group"] == "warm":  # 段ごとにベンチ。出入口から遠い段ほど高い
        if "fixed_temp" in fac:  # スチーム・塩サウナ: ひな壇にしない。奥と左右の壁ぞいに、コの字のベンチ（1 段）
            back = 0 if side == "up" else d - 1  # 出入口からいちばん遠い行
            feet = [Y0 + r * c.CELL + 7 - c.SPRITE + 1 for r in range(d)]
            spots = [(X0 + 2 + i * SEAT_STEP, feet[back]) for i in range(max(1, (W - 4) // SEAT_STEP))]
            for r in range(d):
                if r != back:
                    spots += [(X0 + 2, feet[r]), (X0 + W - 2 - c.SPRITE, feet[r])]
            return spots, [5] * len(spots)
        per_row = max(1, (W - STOVE_W - 2) // SEAT_STEP)
        spots, heights = [], []
        for r in range(d):
            far = d - 1 - r if side == "up" else r  # 出入口からの遠さ
            feet_y = Y0 + r * c.CELL + 7
            for i in range(per_row):
                spots.append((X0 + 2 + i * SEAT_STEP, feet_y - c.SPRITE + 1))
                heights.append(5 + 5 * far)
        return spots, heights
    if kind == "reception":  # 窓口の数はグレードで決まる
        n = level
        spots = [(X0 + 10 + i * 10, Y0 + (2 if side == "down" else D - 12)) for i in range(n)]
        return spots, [0] * n
    margin = 4
    if side == "full":  # 更衣室: 通路の上と下に分けて立つ
        n = max(2, round(w * 2 * c.ROOM_D * fac["per_cell"]))
        part = c.ROOM_D * c.CELL - 2 * margin
        spots = _grid(X0 + margin, Y0 + margin, W - 2 * margin, part, (n + 1) // 2)
        spots += _grid(X0 + margin, Y0 + D - margin - part, W - 2 * margin, part, n // 2)
        return spots, [0] * n
    n = max(1, round(w * d * fac["per_cell"]))
    spots = _grid(X0 + margin, Y0 + margin, W - 2 * margin, D - 2 * margin, n)
    return spots, [0] * n


def capacity(kind, level, w, d):
    return len(layout(kind, level, 0, 0, w, d, "full" if zone(kind) == "gate" else "up")[0])
