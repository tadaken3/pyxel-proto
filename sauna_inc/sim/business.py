"""建てたものの構成から決まること: 業態、客層ごとの来店の強さ、納得する料金。"""

import const as c
from sim.facilities import BATH_KINDS, WARM_KINDS

TYPES = ("sauner", "bather", "family", "worker")  # サウナー / 風呂好き / ファミリー / 仕事帰り

# 施設が「この料金なら納得」をどれだけ押し上げるか（TYPES の順）
_VALUE = {
    "sauna": (300, 75, 45, 150), "loyly": (525, 45, 30, 120), "tent": (450, 60, 60, 60),
    "steam": (120, 150, 150, 90), "salt": (105, 180, 165, 75),
    "water": (150, 75, 15, 45), "single": (240, 30, 0, 30), "wash": (45, 60, 45, 45), "rest": (150, 90, 45, 30),
    "indoor_rest": (130, 80, 40, 30),
    "bath": (30, 225, 180, 225), "open_bath": (60, 330, 180, 150),
    "soda": (45, 270, 150, 150), "jet": (15, 180, 240, 120),
    "grand_bath": (60, 400, 300, 250), "theater": (700, 60, 40, 150),  # 名物設備
    "pier": (300, 60, 30, 30),
    "lounge": (75, 120, 225, 30), "restaurant": (60, 90, 180, 30), "shop": (30, 45, 75, 15),
}
_VALUE_PER_LEVEL = 0.15  # 増設 1 段ごとに、その施設の押し上げが増える割合


def business(lots, has_2f=True):
    """業態の名前（text_ja.BUSINESS のキー）。"""
    kinds = [k for k in lots if k]
    saunas = sum(k in WARM_KINDS for k in kinds)
    baths = sum(k in BATH_KINDS for k in kinds)
    bath_kinds = len({k for k in kinds if k in BATH_KINDS})
    if has_2f and bath_kinds >= 3 and "restaurant" in kinds and "lounge" in kinds:
        return "super"
    if saunas >= 2 and baths == 0:
        return "sauna_spec"
    if baths > saunas:
        return "sento"
    if baths >= 1:
        return "onyoku"
    return "hut"


def fair_price(lots, levels, ctype):
    """その客層が納得する入浴料。同じ種類の 2 つ目は半分だけ数える。"""
    i = TYPES.index(ctype)
    total, seen = c.BASE_FAIR_PRICE, set()
    for kind, level in zip(lots, levels):
        if kind in _VALUE:
            value = _VALUE[kind][i] * (1 + _VALUE_PER_LEVEL * (level - 1))
            total += value * (0.5 if kind in seen else 1)
            seen.add(kind)
    return total


def demand(lots, levels, price, has_2f=True):
    """客層ごとの来店の強さ。開業時のサウナーが 1.0。"""
    kinds = set(k for k in lots if k)
    bath_kinds = len(kinds & set(BATH_KINDS))
    has_warm = bool(kinds & set(WARM_KINDS))
    kind = business(lots, has_2f)
    d = dict.fromkeys(TYPES, 0.0)
    if has_warm:
        d["sauner"] = 1.0 + 0.3 * ("loyly" in kinds) + 0.2 * ("theater" in kinds)
    if bath_kinds:
        d["bather"] = 0.5 + 0.35 * bath_kinds
        d["family"] = 0.2 + 0.25 * ("restaurant" in kinds) + 0.2 * ("lounge" in kinds) + 0.15 * ("jet" in kinds)
    if has_warm or bath_kinds:
        d["worker"] = 0.25 + 0.15 * bool(bath_kinds)
    for ctype, bonus in c.BUSINESS_BONUS.get(kind, {}).items():
        d[ctype] *= bonus
    for ctype in TYPES:  # 料金が見合わない客層は来なくなる
        ratio = fair_price(lots, levels, ctype) / price
        d[ctype] *= min(c.PRICE_FACTOR_MAX, ratio ** c.PRICE_ELASTICITY)
    return d
