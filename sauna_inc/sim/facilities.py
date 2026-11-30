"""施設の一覧: 建設費・定員・所要時間・質。Pyxel には依存しない。

spots は「区画の左上からのずれ」の一覧をレベルごとに持つ。数がそのレベルの定員になる。
"""

MAX_LEVEL = 3


def _grid(xs, ys):
    return [(x, y) for y in ys for x in xs]


# 湯船の中の位置（中央から順に埋まる）
_POOL = [(24, 15), (9, 9), (39, 10), (9, 21), (39, 22), (24, 8), (24, 23), (10, 15), (38, 16)]
_BENCH = [_grid((5, 19, 33), (3, 15)), _grid((5, 19, 33), (3, 15, 27)), _grid((3, 13, 23, 33), (3, 15, 27))]
_SEATS = [(5, 7), (23, 7), (5, 23), (23, 23), (41, 7), (41, 23), (14, 15), (32, 15)]
_SOFA = [(6, 26), (19, 26), (32, 26), (45, 26), (6, 15), (19, 15), (32, 15), (45, 15)]


def _pool(*caps):
    return [_POOL[:n] for n in caps]


# group: 客の行き先としての分類。ticks: 1 回の利用にかかるティック数
FACILITIES = {
    "reception": dict(group="reception", cost=0, up_cost=15_000,
                      spots=[[(25, 12)], [(25, 12), (37, 14)], [(25, 12), (37, 14), (13, 16)]],
                      ticks=(20, 16, 12)),
    "sauna": dict(group="warm", cost=50_000, up_cost=25_000, spots=_BENCH, ticks=150, quality=0.85),
    "loyly": dict(group="warm", cost=90_000, up_cost=35_000, spots=_BENCH, ticks=150, quality=1.0),
    "water": dict(group="water", cost=40_000, up_cost=20_000, spots=_pool(3, 5, 7), ticks=40),
    "rest": dict(group="rest", cost=30_000, up_cost=20_000, ticks=90, quality=0.8,
                 spots=[_grid((9, 25, 41), ys) for ys in ((4,), (4, 17), (4, 17, 29))]),
    "bath": dict(group="bath", cost=55_000, up_cost=25_000, spots=_pool(5, 7, 9), ticks=120),
    "open_bath": dict(group="bath", cost=80_000, up_cost=30_000, spots=_pool(3, 5, 7), ticks=130),
    "soda": dict(group="bath", cost=65_000, up_cost=28_000, spots=_pool(3, 5, 7), ticks=180),
    "jet": dict(group="bath", cost=60_000, up_cost=28_000, spots=_pool(3, 5, 7), ticks=90),
    "lounge": dict(group="lounge", cost=70_000, up_cost=25_000,
                   spots=[_SOFA[:4], _SOFA[:6], _SOFA[:8]], ticks=150),
    "restaurant": dict(group="restaurant", cost=50_000, up_cost=25_000,
                       spots=[_SEATS[:4], _SEATS[:6], _SEATS[:8]], ticks=150, price=900),
    "shop": dict(group="shop", cost=60_000, up_cost=20_000,
                 spots=[[(10, 24), (26, 24)], [(10, 24), (26, 24), (42, 24)],
                        [(10, 24), (26, 24), (42, 24), (18, 13)]], ticks=40, price=1_500),
}
BUILDABLE = [k for k in FACILITIES if k != "reception"]  # 建設メニューに出す順
BATH_KINDS = tuple(k for k, f in FACILITIES.items() if f["group"] == "bath")
WARM_KINDS = ("loyly", "sauna")  # 質の高い順
QUALITY_PER_LEVEL = 0.05


def spots(kind, level):
    return FACILITIES[kind]["spots"][level - 1]


def use_ticks(kind, level):
    ticks = FACILITIES[kind]["ticks"]
    return ticks[level - 1] if isinstance(ticks, tuple) else ticks


def quality(kind, level):
    return FACILITIES[kind].get("quality", 1.0) + QUALITY_PER_LEVEL * (level - 1)


def upgrade_cost(kind, level):
    """いまのレベルから 1 つ上げる費用。上限なら None。"""
    return None if level >= MAX_LEVEL else FACILITIES[kind]["up_cost"] * level
