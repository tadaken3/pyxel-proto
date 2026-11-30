"""小目標。上から順に 1 つずつ出す。チュートリアルを兼ねる。"""

import const as c


def _built(game):
    return sum(k is not None for k in game.lots)


# (キー, 達成の条件, ごほうび)。文言は text_ja.GOALS
GOALS = (
    ("chairs", lambda g: any(k == "rest" and lv >= 2 for k, lv in zip(g.lots, g.levels)), 5_000),
    ("cleaner", lambda g: g.staff["clean"] is not None, 5_000),
    ("rating35", lambda g: g.rating >= 3.5, 10_000),
    ("build5", lambda g: _built(g) >= 5, 10_000),
    ("rank50", lambda g: g.rank <= 50, 20_000),
    ("build7", lambda g: _built(g) >= 7, 20_000),
    ("rating40", lambda g: g.rating >= 4.0, 30_000),
    ("rank20", lambda g: g.rank <= 20, 30_000),
    ("floor2", lambda g: g.has_2f, 30_000),
    ("rank10", lambda g: g.rank <= 10, 50_000),
    ("hat1", lambda g: g.best_hats >= 1, 50_000),
    ("rank1", lambda g: g.rank <= 1, 0),
)


def current(game):
    return GOALS[game.goal] if game.goal < len(GOALS) else None
