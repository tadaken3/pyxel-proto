"""お客さん 1 人の人物像と、いま思っていること（客のカードに出す）。

人物像は見た目の種（look）から決まるので、同じ人はいつ見ても同じ。セーブには入れない。
思っていることは、いまの状態から決める。返すのは text_ja.THOUGHTS のキー。
"""

import const as c
from sim import facilities as fa
from sim import review
from sim.customer import LEAVE, USE, WAIT, _water_pref

# 職業ごとの年の範囲（ならびは text_ja.PERSONA_JOBS / PERSONA_CHILD と同じ。「ご隠居・35さい」にならないように）
JOB_AGES = {
    "sauner": ((23, 58), (23, 50), (21, 45), (18, 24), (22, 60), (23, 50), (20, 35), (35, 65)),
    "bather": ((65, 85), (40, 78), (40, 75), (40, 72), (30, 68), (25, 60), (60, 88), (30, 65)),
    "family": ((28, 45), (28, 45), (25, 45), (28, 48), (28, 45)),
    "worker": ((23, 55), (20, 60), (20, 55), (22, 58), (28, 55), (30, 60), (23, 50), (25, 50)),
}
CHILD_AGES = ((7, 12), (4, 6), (7, 12))
VISITS = 4       # 通い方の数（text_ja.PERSONA_VISITS）
THOUGHTS = ("no_entry", "wait", "wait_long", "warm_good", "water_good", "rest", "rest_totonou",
            "bath_good", "bath_hot", "bath_cool", "lounge_use", "eating", "eating_sameshi", "shopping",
            "changing", "washing", "arrive", "grumpy", "totonotta", "next")
# 小ネタ: ふつうの一言を、ときどき（3 回に 1 回）こちらに差しかえる。数は text_ja.THOUGHTS の「キー_番号」と合わせる。
# 温度や混雑への文句（店を直すヒント）は差しかえない
JOKES = {"warm_good": 6, "water_good": 4, "rest": 4, "rest_totonou": 4, "bath_good": 4, "lounge_use": 3,
         "eating": 4, "shopping": 3, "changing": 3, "washing": 2, "arrive": 4, "wait": 3, "next": 4, "totonotta": 2}
# 子どもの一言も場面ごと（kid_キー_番号）。ここにない場面では、子どもはふつうの一言のまま
KID_JOKES = {"warm_good": 2, "water_good": 2, "rest": 2, "bath_good": 3, "lounge_use": 2, "eating": 3,
             "shopping": 2, "changing": 1, "washing": 2, "arrive": 2, "wait": 2, "next": 2}
JOKE_EVERY = 3


def _joke(cu, key):
    """小ネタに差しかえるか。同じ人の同じ場面では変わらない（毎フレームちらつかない）。"""
    h = cu.look * 31 + cu.step * 17
    table, prefix = (KID_JOKES, "kid_") if is_child(cu) else (JOKES, "")
    if h % JOKE_EVERY or key not in table:
        return key
    return f"{prefix}{key}_{h // JOKE_EVERY % table[key]}"


def is_child(cu):
    """家族連れの半分は子ども（絵の背の低さと同じ決め方）。"""
    return cu.ctype == "family" and (cu.look >> 12) % 2 == 0


def _job_ages(cu):
    return CHILD_AGES if is_child(cu) else JOB_AGES[cu.ctype]


def job(cu):
    """職業の番号（text_ja.PERSONA_CHILD / PERSONA_JOBS[客層] の何番めか）。"""
    return (cu.look >> 4) % len(_job_ages(cu))


def age(cu):
    """年は、その職業の範囲の中で決める。"""
    lo, hi = _job_ages(cu)[job(cu)]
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
    if fac.group == "warm" and fa.fixed_temp(fac.kind) is not None:
        return "warm_good"  # スチーム・塩: 温度は決まっている
    if fac.group == "warm":
        diff = fac.temp - c.PREF_SAUNA[cu.skill]
        return "sauna_cool" if diff <= -5 else "sauna_too_hot" if diff >= 5 else "warm_good"
    if fac.group == "water":
        temp, pref, _ = _water_pref(game, fac, cu.skill)
        return "water_warm" if temp - pref >= 3 else "water_too_cold" if temp - pref <= -3 and cu.skill < c.COLD_OK_SKILL else "water_good"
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
        return "wait_long" if cu.wait_ticks > c.PATIENCE_TICKS // 2 else _joke(cu, "wait")
    if cu.state == USE and cu.facility is not None and not cu.path:
        return _joke(cu, _using(cu, game))
    if cu.unhappy >= c.UNHAPPY_LIMIT * 0.5:
        return "crowded" if cu.wait_ticks > c.PATIENCE_TICKS // 2 or cu.gave_up else "grumpy"
    if cu.ctype == "sauner" and cu.satisfaction >= c.TOTONOU_AT:
        return _joke(cu, "totonotta")
    return _joke(cu, "next")
