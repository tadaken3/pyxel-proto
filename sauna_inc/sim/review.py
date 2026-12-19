"""口コミの一言をえらぶ。客の体験でいちばん効いた要素を 1 つ返す（text_ja.COMMENTS のキー）。"""

import const as c

POSITIVE = ("totonou", "loyly", "water_cold", "sauna_hot", "baths", "sameshi", "meal", "lounge", "goods")
NEGATIVE = ("crowded", "pricey", "dirty", "sauna_cool", "sauna_too_hot",
            "water_warm", "water_too_cold", "far", "few_baths", "nothing_to_do")


def comment(customer, stars, game, fair_price):
    cu = customer
    good, bad = set(cu.liked), set()
    if cu.satisfaction >= 100:
        good.add("totonou")
    if len(cu.bathed) >= 3:
        good.add("baths")
    if cu.wait_ticks > c.PATIENCE_TICKS // 2 or cu.gave_up:
        bad.add("crowded")
    if game.price > fair_price * 1.1:
        bad.add("pricey")
    if game.dirt > 50:
        bad.add("dirty")
    if cu.used_warm and cu.warm_temp is not None:  # スチーム・塩（温度が決まっている）は、温度の不満にしない
        diff = cu.warm_temp - c.PREF_SAUNA[cu.skill]
        if diff <= -5:
            bad.add("sauna_cool")
        elif diff >= 5:
            bad.add("sauna_too_hot")
    if cu.used_water and getattr(cu, "water_temp", game.water_temp) is not None:  # 入った水風呂の温度で見る（シングルは温度の不満にしない）
        diff = getattr(cu, "water_temp", game.water_temp) - c.PREF_WATER[cu.skill]
        if diff >= 3:
            bad.add("water_warm")
        elif diff <= -3 and cu.skill < c.COLD_OK_SKILL:
            bad.add("water_too_cold")
    if cu.far:  # サウナ → 水風呂 → 外気浴 が離れている
        bad.add("far")
    kinds = game.world.kinds()
    if cu.ctype == "bather" and len(cu.bathed) <= 1:
        bad.add("few_baths")
    if cu.ctype == "family" and not {"restaurant", "lounge"} & kinds:
        bad.add("nothing_to_do")

    first_bad = next((k for k in NEGATIVE if k in bad), None)
    first_good = next((k for k in POSITIVE if k in good), None)
    if stars >= 4:
        return first_good or "good"
    if stars <= 2:
        return first_bad or "so_so"
    return first_bad or first_good or "so_so"
