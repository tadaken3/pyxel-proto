"""小目標。上から順に 1 つずつ出す。チュートリアルを兼ねる。"""

import const as c


def _built(game):
    return len(game.rooms)


# (キー, 達成の条件, ごほうび)。文言は text_ja.GOALS
GOALS = (
    ("chairs", lambda g: any(f.group == "rest" and f.capacity >= 5 for f in g.world.facilities), 1_250_000),
    ("cleaner", lambda g: g.staff["clean"] is not None, 1_250_000),
    # 安くできることを順に教える（建てる資金がたまるまでの間にやること）
    ("item", lambda g: len(g.items) >= 1, 300_000),
    ("style", lambda g: any(g.styles.values()), 500_000),
    ("decor", lambda g: len(g.decor) >= 1, 300_000),
    ("rating35", lambda g: g.rating >= 3.5, 2_500_000),
    ("build5", lambda g: _built(g) >= 5, 2_500_000),
    ("rank50", lambda g: g.rank <= 50, 5_000_000),
    ("build7", lambda g: _built(g) >= 7, 5_000_000),
    ("rating40", lambda g: g.rating >= 4.0, 7_500_000),
    ("rank20", lambda g: g.rank <= 20, 7_500_000),
    ("floor2", lambda g: g.has_2f, 7_500_000),
    ("rank10", lambda g: g.rank <= 10, 12_500_000),
    ("hat1", lambda g: g.best_hats >= 1, 12_500_000),
    ("rank1", lambda g: g.rank <= 1, 0),
)


SET = 2       # 目標の並びの版（セーブに書く。1: 「小物・こだわり・飾り」を足す前）
ADDED_AT = 2  # 版 2 で、この位置に 3 つ足した
ADDED = 3


def migrate(index, saved_set):
    """古い並びで保存した「何番目か」を、いまの並びに直す（足した目標は、済んだものとして飛ばす）。"""
    return index + ADDED if saved_set != SET and index >= ADDED_AT else index


def current(game):
    return GOALS[game.goal] if game.goal < len(GOALS) else None
