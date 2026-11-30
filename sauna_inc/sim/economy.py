"""毎月の支出と、銀行からの借入。"""

import const as c
from sim.facilities import FACILITIES, area_ratio


def _linear(spec, temp, colder_is_costly=False):
    base, per_degree, origin = spec
    degrees = origin - temp if colder_is_costly else temp - origin
    return base + per_degree * max(0, degrees)


def monthly_costs(game):
    """今月の支出の内訳（返済をのぞく）。"""
    utility = maintenance = 0
    for room in game.rooms:  # 広い部屋ほど光熱費がかかる（建てるときの大きさが基準）
        kind, size = room["kind"], area_ratio(room["kind"], room["w"], room["d"])
        group = FACILITIES[kind]["group"]
        if group == "warm":  # 部屋ごとの温度とストーブで変わる。薪は燃料代がかかる
            stove = c.STOVE[room["stove"]]
            utility += _linear(c.UTILITY_WARM, room["temp"]) * size * stove["utility"] + stove["fuel"]
        elif group == "water":
            utility += _linear(c.UTILITY_WATER, game.water_temp, colder_is_costly=True) * size
        elif group == "bath":
            utility += _linear(c.UTILITY_BATH, game.bath_temp) * size
        else:
            utility += c.UTILITY_OTHER * size
        maintenance += c.MAINTENANCE_PER_LEVEL * room["level"]
    utility = round(utility)
    if "loyly" in game.kinds and game.staff["aufguss"]:
        utility += c.LOYLY_COST[game.loyly]
    wages = round(sum(s["wage"] for s in game.staff.values() if s) * c.HOURS_WAGE[game.hours])  # 深夜の割増
    storage = c.STORAGE_PER_ITEM * sum(game.stock.values())  # グッズの保管代
    return {"wages": wages, "utility": utility, "rent": game.rent + maintenance + storage}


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
