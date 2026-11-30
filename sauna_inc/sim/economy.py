"""毎月の支出と、銀行からの借入。"""

import const as c
from sim.facilities import FACILITIES


def _linear(spec, temp, colder_is_costly=False):
    base, per_degree, origin = spec
    degrees = origin - temp if colder_is_costly else temp - origin
    return base + per_degree * max(0, degrees)


def monthly_costs(game):
    """今月の支出の内訳（返済をのぞく）。"""
    utility = maintenance = 0
    for kind, level in zip(game.lots, game.levels):
        if kind is None:
            continue
        group = FACILITIES[kind]["group"]
        if group == "warm":
            utility += _linear(c.UTILITY_WARM, game.sauna_temp)
        elif group == "water":
            utility += _linear(c.UTILITY_WATER, game.water_temp, colder_is_costly=True)
        elif group == "bath":
            utility += _linear(c.UTILITY_BATH, game.bath_temp)
        else:
            utility += c.UTILITY_OTHER
        maintenance += c.MAINTENANCE_PER_LEVEL * level
    if "loyly" in game.lots and game.staff["aufguss"]:
        utility += c.LOYLY_COST[game.loyly]
    wages = sum(s["wage"] for s in game.staff.values() if s)
    return {"wages": wages, "utility": utility, "rent": game.rent + maintenance}


def loan_limit(game):
    recent = [m["sales_total"] for m in game.history[-3:]]
    average = sum(recent) / len(recent) if recent else 0
    limit = average * c.LOAN_SALES_MONTHS * game.rating / 3
    limit = round(limit / c.LOAN_UNIT) * c.LOAN_UNIT
    return max(c.LOAN_LIMIT[0], min(c.LOAN_LIMIT[1], limit))


def loan_payment(loan):
    """(元金の返済, 利息)。"""
    if loan <= 0:
        return 0, 0
    rate, minimum = c.LOAN_REPAY
    return min(loan, max(minimum, round(loan * rate))), round(loan * c.LOAN_INTEREST)
