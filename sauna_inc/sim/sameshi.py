"""サ飯: 通常メニューとは別の、この店だけの名物。調理スタッフが育つと開発でき、売れるほど段階が上がる。

1 品 = {"main", "taste", "extra", "name", "sold", "month", "last", "orders", "seen"}。
  sold: これまでに売れた数（人）。month / last: 今月・先月に売れた数。
  seen / orders: 客層ごとの、すすめた数と頼まれた数（頼まれやすさ = 好みを探る手がかり）。
"""

import const as c

TYPES = tuple(c.SAMESHI_LIKES)


def new(main, taste, extra="none", name=""):
    return {"main": main, "taste": taste, "extra": extra, "name": name, "sold": 0, "month": 0, "last": 0,
            "orders": dict.fromkeys(TYPES, 0), "seen": dict.fromkeys(TYPES, 0)}


def fit(dish, ctype):
    """その客層との相性（0〜1）。主役と味の好みの平均に、ひと工夫を足す。"""
    likes = c.SAMESHI_LIKES[ctype]
    extra = c.SAMESHI_EXTRA_LIKES[dish["extra"]].get(ctype, 0.0)
    return min(1.0, (likes[dish["main"]] + likes[dish["taste"]]) / 2 + extra)


def stage(dish):
    """売れた数で決まる段階（0 新作 / 1 名物 / 2 看板 / 3 伝説）。"""
    return sum(dish["sold"] >= n for n in c.SAMESHI["stages"]) - 1


def to_next(dish):
    """次の段階まで、あと何人ぶんか。伝説なら None。"""
    s = stage(dish)
    steps = c.SAMESHI["stages"]
    return steps[s + 1] - dish["sold"] if s + 1 < len(steps) else None


def best(dishes, ctype):
    """その客層にいちばん合う品（なければ None）。"""
    return max(dishes, key=lambda d: fit(d, ctype)) if dishes else None


def valid(dish):
    """セーブから読んだ 1 品の形を確かめる。"""
    try:
        return (dish["main"] in c.SAMESHI_MAINS and dish["taste"] in c.SAMESHI_TASTES
                and dish["extra"] in c.SAMESHI_EXTRAS and type(dish["name"]) is str
                and len(dish["name"]) <= c.SAMESHI_NAME_MAX
                and all(type(dish[k]) is int and dish[k] >= 0 for k in ("sold", "month", "last"))
                and all(set(dish[k]) == set(TYPES) and all(type(n) is int and n >= 0 for n in dish[k].values())
                        for k in ("orders", "seen"))
                and set(dish) == set(new("curry", "spicy")))
    except (KeyError, TypeError, AttributeError):
        return False


def order_rate(dish, ctype):
    """その客層が、すすめられて頼んだ割合（0〜1）。まだ数が少なければ None。"""
    seen = dish["seen"][ctype]
    return dish["orders"][ctype] / seen if seen >= c.SAMESHI["seen_min"] else None
