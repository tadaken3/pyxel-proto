"""毎月の支出と、銀行からの借入。"""

import const as c
from sim.facilities import FACILITIES


def _hours(game):
    return c.HOURS_PER_DAY[game.hours] * c.DAYS_PER_MONTH


def energy(game):
    """今月の電気・ガス・水道の使い方: (契約 kW, 使う kWh, ガス ㎥, 薪代)。営業時間が長いほど増える。"""
    hours = _hours(game)
    kw, kwh, m3, wood = c.BASE_KW, c.BASE_KW * hours, 0.0, 0
    for room in game.rooms:
        cells = room["w"] * room["d"]
        if FACILITIES[room["kind"]].get("zone") == "hall":  # 名物の大きな部屋: ほかの部屋と同じ奥行きで数える（家賃・保守と同じ）
            cells = room["w"] * c.ROOM_D
        group = FACILITIES[room["kind"]]["group"]
        if group == "warm":
            stove = room["stove"]
            heater = c.SAUNA_KW_PER_CELL * cells * (1.3 if stove == "stone" else 1.0)
            duty = max(0.3, min(1.0, 0.5 + 0.025 * (room["temp"] - 80)))  # 熱くするほど長く動く
            if stove in ("electric", "stone"):
                kw += heater
                kwh += heater * duty * hours
            elif stove in ("gas", "boiler"):  # 同じ熱をガスで出す（スチーム・塩のボイラーは低温なので、あまり動かない）
                m3 += heater * duty * hours / c.GAS["kwh_per_m3"]
            else:  # 薪
                wood += c.WOOD_FUEL_PER_CELL * cells
        elif room["kind"] == "pier":  # 湖の水: 冷やす電気はいらない（デッキの明かりだけ）
            kw += c.LIGHT_KW_PER_CELL * cells
        elif group == "water":
            chiller = c.CHILLER_KW_PER_CELL * cells * (1.6 if room["kind"] == "single" else 1.0)
            temp = game.water_temp_of(room["id"])
            duty = max(0.3, min(1.3, 0.5 + 0.06 * (20 - temp)))  # 冷たくするほど長く動く（1 けたは余分に電気を食う）
            kw += chiller
            kwh += chiller * duty * hours
        elif group == "bath":
            m3 += c.BATH_M3_PER_CELL * cells * (1 + 0.1 * (game.bath_temp - 38)) * hours
            kw += c.LIGHT_KW_PER_CELL * cells  # ポンプ・照明
            kwh += c.LIGHT_KW_PER_CELL * cells * hours
        else:
            kw += c.LIGHT_KW_PER_CELL * cells
            kwh += c.LIGHT_KW_PER_CELL * cells * hours
    return kw, kwh, m3, wood


def monthly_costs(game):
    """今月の支出の内訳（返済をのぞく）。"""
    kw, kwh, m3, wood = energy(game)
    electric = round(kw * c.ELECTRIC["base_per_kw"] + kwh * c.ELECTRIC["per_kwh"])
    gas = round((c.GAS["base"] if m3 else 0) + m3 * c.GAS["per_m3"]) + wood
    water = round(c.WATER_PER_GUEST * c.GROUP * game.month_served)
    # 設備の保守: グレードと広さに比例し、傷んでいるほど手間がかかる（建物を横切る更衣室も、ほかの部屋と同じ奥行きで数える）
    maintenance = round(sum((c.MAINTENANCE_PER_LEVEL * r["level"] + c.MAINTENANCE_PER_CELL * r["w"] * min(r["d"], c.ROOM_D))
                            * (1 + r["wear"] / 100) for r in game.rooms))
    if game.trait("clean") == "handy":  # 器用な清掃スタッフは、ちょっとした故障を自分で直す
        maintenance = round(maintenance * c.TRAIT["handy"])
    wages = c.ROLE_CREW * sum(monthly_wage(s["wage"], game.hours) for s in game.staff.values() if s)
    # 部屋の係（ステージの基本の時給）。更衣室は受付の係が見る
    attendants = c.ATTENDANTS_PER_ROOM * sum(r["kind"] != "locker" for r in game.rooms)
    wages += round(monthly_wage(game.stage["wage"], game.hours) * attendants)
    supplies = c.SUPPLIES_PER_GUEST * c.GROUP * game.month_served + round(c.MISC_RATE * sum(game.sales.values()))
    if "loyly" in game.kinds and game.staff["aufguss"]:
        supplies += c.LOYLY_COST[game.loyly]  # アロマ水・タオル
    supplies += c.SALT_COST * sum(r["kind"] == "salt" for r in game.rooms)  # 塩サウナの塩
    storage = game.goods_storage()  # グッズの保管代
    return {"wages": wages, "electric": electric, "gas": gas, "water": water,
            "rent": game.rent + storage, "repair": maintenance, "supplies": supplies}


VARIABLE_COSTS = ("water", "supplies")  # 客が来るほど増える費用（月の途中では、ここまでのぶんしかない）
OPENING_SALES_RATE = 0.8  # 開業した月の売上の見こみを、来店の強さから出すときの控えめの割合


def month_forecast(game):
    """月末の着地の見こみ: {"sales": 月末までに入る売上, "bill": 月末に払う額, "after": 払ったあとの資金}。

    「いまのペースが続いたら」の数字。月の初めは先月の実績を、月が進むほど今月のペースを重く見る。
    """
    done = game.tick / c.TICKS_PER_MONTH
    last = game.history[-1] if game.history else None
    weight = min(1.0, done * 2)  # 月の初めは先月（開業した月は来店の強さ）から、半ばからは今月のペースだけで見る

    def full_month(now, before):
        pace = now / done if done > 0 else now
        return before * (1 - weight) + pace * weight

    if last:
        before_sales = last["sales_total"]
    else:  # 開業した月: 来店の強さと入浴料から、入浴料だけを控えめに見る
        before_sales = OPENING_SALES_RATE * game.arrival_rate() * c.TICKS_PER_MONTH * game.price * c.GROUP
    sales_now = sum(game.sales.values())
    sales_full = full_month(sales_now, before_sales)
    bill = game.month_bill()
    for key in VARIABLE_COSTS:
        before = last["costs"].get(key, 0) if last else bill[key] / max(done, 0.05)
        bill[key] = max(bill[key], full_month(bill[key], before))
    sales_rest = max(0, round(sales_full - sales_now))
    total = round(sum(bill.values()))
    return {"sales": sales_rest, "bill": total, "after": game.funds + sales_rest - total}


def monthly_wage(hourly, hours):
    """1 つの役職の月の人件費 = 時給 × 店を開けている時間 × 30 日（深夜 22〜5 時は 25% 増し）。

    どの役職も、店が開いている間は交代で 1 人が入っている（12 時間営業なら 1 日 12 時間ぶん）。
    """
    day, night = c.HOURS_PER_DAY[hours], c.NIGHT_HOURS[hours]
    return round(hourly * c.DAYS_PER_MONTH * (day - night + night * (1 + c.NIGHT_PREMIUM)))


def loan_limit(game):
    recent = [m["sales_total"] for m in game.history[-3:]]
    average = sum(recent) / len(recent) if recent else 0
    limit = average * c.LOAN_SALES_MONTHS * game.rating / 3
    limit = round(limit / c.LOAN_UNIT) * c.LOAN_UNIT
    return max(c.LOAN_LIMIT[0], min(c.LOAN_LIMIT[1], limit))


def shark_payment(debt):
    """まちかど金融の (元金の返済, 利息)。"""
    if debt <= 0:
        return 0, 0
    s = c.SHARK
    return min(debt, max(s["unit"] // 2, round(debt * s["repay"]))), round(debt * s["interest"])


def loan_payment(loan):
    """(元金の返済, 利息)。"""
    if loan <= 0:
        return 0, 0
    rate, minimum = c.LOAN_REPAY
    return min(loan, max(minimum, round(loan * rate))), round(loan * c.LOAN_INTEREST)
