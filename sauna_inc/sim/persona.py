"""お客さん 1 人の人物像と、いま思っていること（客のカードに出す）。

人物像は見た目の種（look）から決まるので、同じ人はいつ見ても同じ。セーブには入れない。
思っていることは、いまの状態から決める。返すのは text_ja.THOUGHTS のキー。
"""

import const as c
from sim import review
from sim.customer import LEAVE, USE, WAIT, _water_pref

JOBS = {"sauner": 6, "bather": 6, "family": 4, "worker": 6}  # 客層ごとの職業の数（名前は text_ja.PERSONA_JOBS）
CHILD_JOBS = 3
AGES = {"sauner": (22, 58), "bather": (35, 78), "family": (28, 45), "worker": (23, 55)}
CHILD_AGES = (5, 12)
VISITS = 4       # 通い方の数（text_ja.PERSONA_VISITS）
THOUGHTS = ("no_entry", "wait", "wait_long", "warm_good", "water_good", "rest", "rest_totonou",
            "bath_good", "bath_hot", "bath_cool", "lounge_use", "eating", "eating_sameshi", "shopping",
            "changing", "washing", "arrive", "grumpy", "totonotta", "next")


def is_child(cu):
    """家族連れの半分は子ども（絵の背の低さと同じ決め方）。"""
    return cu.ctype == "family" and (cu.look >> 12) % 2 == 0


def job(cu):
    """職業の番号（text_ja.PERSONA_CHILD / PERSONA_JOBS[客層] の何番めか）。"""
    return (cu.look >> 4) % (CHILD_JOBS if is_child(cu) else JOBS[cu.ctype])


def age(cu):
    lo, hi = CHILD_AGES if is_child(cu) else AGES[cu.ctype]
    return lo + (cu.look >> 7) % (hi - lo + 1)


def visits(cu):
    """通い方の番号（慣れた人ほど、よく来る）。"""
    return min(VISITS - 1, cu.skill + (cu.look >> 2) % 2)


def likes(cu):
    """好みの温度。サウナーは (サウナ, 水風呂)、ほかの人は (お湯,)。"""
    if cu.ctype == "sauner":
        return c.PREF_SAUNA[cu.skill], c.PREF_WATER[cu.skill]
    return (c.PREF_BATH[cu.skill],)


def _using(cu, game):
    """部屋を使っている最中に思うこと。"""
    fac = cu.facility
    if fac.group == "warm":
        diff = fac.temp - c.PREF_SAUNA[cu.skill]
        return "sauna_cool" if diff <= -5 else "sauna_too_hot" if diff >= 5 else "warm_good"
    if fac.group == "water":
        temp, pref, _ = _water_pref(game, fac, cu.skill)
        return "water_warm" if temp - pref >= 3 else "water_too_cold" if temp - pref <= -3 else "water_good"
    if fac.group == "rest":
        return "rest_totonou" if cu.ctype == "sauner" and cu.q_warm * (cu.q_water or c.SKIP_QUALITY) >= 0.6 else "rest"
    if fac.group == "bath":
        diff = game.bath_temp - c.PREF_BATH[cu.skill]
        return "bath_hot" if diff >= 2 else "bath_cool" if diff <= -2 else "bath_good"
    if fac.group == "reception":
        return "pricey" if game.price > game.fair_price(cu.ctype) * 1.1 else "arrive"
    if fac.group == "restaurant":
        return "eating_sameshi" if game.sameshi_draw(cu.ctype) > 1.0 else "eating"
    return {"lounge": "lounge_use", "shop": "shopping", "locker": "changing", "wash": "washing"}.get(fac.group, "next")


def thought(cu, game):
    """いま思っていること（text_ja.THOUGHTS のキー）。"""
    if cu.state == LEAVE or cu.step >= len(cu.steps):  # 帰り道: このあと書く口コミと同じこと
        if not cu.paid:
            return "no_entry"
        fair = game.fair_price(cu.ctype)
        return review.comment(cu, cu.stars(game.price, fair), game, fair)
    if cu.state == WAIT:
        return "wait_long" if cu.wait_ticks > c.PATIENCE_TICKS // 2 else "wait"
    if cu.state == USE and cu.facility is not None and not cu.path:
        return _using(cu, game)
    if cu.unhappy >= c.UNHAPPY_LIMIT * 0.5:
        return "crowded" if cu.wait_ticks > c.PATIENCE_TICKS // 2 or cu.gave_up else "grumpy"
    if cu.ctype == "sauner" and cu.satisfaction >= c.TOTONOU_AT:
        return "totonotta"
    return "next"
