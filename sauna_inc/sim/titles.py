"""店の称号: 遊び方で決まる二つ名。シェアの画像・思い出・店の評価に出す。Pyxel には依存しない。

上から順に見て、最初に当てはまったものが称号になる（めずらしいものほど上）。
"""

import const as c
from sim import facilities as fa


def _picked(game):
    return {(p, o) for r in game.rooms if game.style_parts(r["id"]) for p, o in game.style(r["id"]).items()}


def _baths(game):
    return sum(1 for k in set(game.kinds) if k in fa.BATH_KINDS)


def _last(game, aspect):
    return game.judgments[-1]["scores"].get(aspect, 0) if game.judgments else 0


RULES = (
    ("legend", lambda g: any(r.get("selected") for r in g.judgments)),                       # 今行くべき 11 施設
    ("survivor", lambda g: g.shark > 0 and g.year >= 2),                                    # 高利の借金を抱えて 2 年目
    ("heat_hall", lambda g: g.star_master()),                                               # 名物熱波師
    ("cold_demon", lambda g: "single" in g.kinds or {("depth", "deep"), ("source", "well")} <= _picked(g)),
    ("silent", lambda g: g.rules["silent"] and ("sound", "silent") in _picked(g) and g.manners >= 70),
    ("lone_cabin", lambda g: len(g.rooms) <= 6 and any(r["stove"] == "wood" for r in g.rooms)),
    ("yumeguri", lambda g: _baths(g) >= 3),
    ("family", lambda g: _baths(g) >= 1 and "restaurant" in g.kinds and "lounge" in g.kinds),
    ("gourmet", lambda g: "restaurant" in g.kinds and _last(g, "food") >= 16),
    ("merch", lambda g: "shop" in g.kinds and _last(g, "goods") >= 16),
    ("stylish", lambda g: g.theme != "standard" and g.theme_matches() and len(g.decor) >= 3),
    ("craftsman", lambda g: sum(1 for p, o in _picked(g) if o != next(iter(c.STYLES[p]))) >= 5),
    ("queue", lambda g: g.rating >= 4.0 and g.buzz >= 2.0),
    ("tv_room", lambda g: ("sound", "tv") in _picked(g)),
    ("regulars", lambda g: g.regulars >= 1.2),
)
DEFAULT = "newcomer"
KEYS = tuple(k for k, _ in RULES) + (DEFAULT,)


def title(game):
    """いまの店の称号のキー。"""
    for key, rule in RULES:
        try:
            if rule(game):
                return key
        except (KeyError, IndexError, TypeError):
            continue
    return DEFAULT
