"""ムシュランの審査。Pyxel には依存しない。

専門のちがう審査員 5 人が、年に 1 回ずつ覆面で来店し、自分の見る観点で採点する。
毎年 11 月の「ととのいの日」に協議して、全国の順位（上位 11 施設が選出）、ハット 0〜3 個、部門賞を決める。

- 観点（各 0〜ASPECT_MAX）: 熱 / 冷 / 休 / 湯 / 食 / 物 / 接客 / 楽しさ / 場 は審査員の体験から、
  革新（キー character）は店の姿から
- 審査員の点 = 自分の重みで観点をまとめた 80 点満点 ＋ 個性（20 点）。そこから推すハットの数を出す
  店にない設備の観点（お風呂のない店の「湯」など）は採点しない（残りの観点で重みをつけ直す）。
  ただし自分の専門（いちばん重い観点）の設備がない店には、ハットを JUDGE_CAP 個までしか推さない
- 協議: 自分で体験しなかった観点は、体験した審査員の点を聞いてつける。
  5 人が推すハットの数の真ん中（3 人目）を、店のハットにする（過半数を納得させる）
"""

import const as c
from sim import facilities as fa

ASPECTS = ("heat", "cold", "rest", "bath", "food", "goods", "hosp", "fun", "place", "character")
VISIT_ASPECTS = ASPECTS[:-1]  # 審査員の体験から出す観点（個性は店の姿から）
AWARDS = ("bib", "stove", "cold", "towel", "bath", "food", "goods", "hosp", "fun", "rookie")  # 部門賞（text_ja.AWARDS）
ENDINGS = ("legend", "listed", "popular", "local", "struggle")  # text_ja.ENDINGS

# 審査員: 来店するときの客の姿（ctype・慣れ）、回る順路、観点の重み（合計 1）
JUDGES = (
    dict(key="hot", ctype="sauner", skill=2, route="sauna",
         weights=dict(heat=0.4, cold=0.2, rest=0.1, fun=0.15, hosp=0.05, place=0.1)),
    dict(key="totonoi", ctype="sauner", skill=1, route="sauna",
         weights=dict(rest=0.35, cold=0.2, heat=0.15, hosp=0.1, place=0.2)),
    dict(key="yu", ctype="bather", skill=1, route="bath",
         weights=dict(bath=0.5, cold=0.1, rest=0.1, hosp=0.1, place=0.2)),
    dict(key="meshi", ctype="family", skill=1, route="food",
         weights=dict(food=0.55, bath=0.1, rest=0.05, hosp=0.15, place=0.15)),
    dict(key="mono", ctype="family", skill=0, route="goods",
         weights=dict(goods=0.5, fun=0.15, food=0.05, hosp=0.15, place=0.15)),
)
JUDGE_KEYS = tuple(j["key"] for j in JUDGES)
JUDGE_POINTS = 80  # 審査員がつける点の満点（個性を足して 100）
JUDGE_CAP = 2      # 専門の設備がない店に推すハットの上限（3 個には幅の広さが要る）


def specialty(spec):
    return max(spec["weights"], key=spec["weights"].get)


def judge_spec(key):
    return next(j for j in JUDGES if j["key"] == key)


def _avg(values):
    return sum(values) / len(values) if values else 0.0


def _scale(value, low, full):
    return c.ASPECT_MAX * max(0.0, min(1.0, (value - low) / (full - low)))


def visit(customer, game):
    """審査員 1 人の体験の点（熱・冷・休・湯・食・物・場、各 0〜ASPECT_MAX）。

    体験しなかった観点は 0 で、"seen" に体験した観点の一覧を入れる。
    """
    log = customer.sets_log
    out = dict.fromkeys(VISIT_ASPECTS, 0.0)
    seen = ["place", "hosp"]
    if any(s[0] > 0 for s in log) or getattr(customer, "fun", 0):  # 楽しさは、サウナ室か休憩処にいた審査員が見る
        seen.append("fun")
    if log:  # サウナ → 水風呂 → 外気浴のセット
        for i, key in enumerate(("cold", "rest"), 1):
            out[key] = _scale(_avg([s[i] for s in log]), *c.ASPECT_RANGE[key])
        seen += ["cold", "rest"]
        warm = [s[0] for s in log if s[0] > 0]  # サウナ室に入ったセットだけ（お風呂だけの湯めぐりは熱に数えない）
        if warm:
            out["heat"] = _scale(_avg(warm), *c.ASPECT_RANGE["heat"])
            seen.append("heat")
    if customer.bath_log:  # お風呂: 種類の多さと、湯の質（湯温の合い方）
        variety = min(1.0, len(customer.bathed) / c.BATH_VARIETY_FULL)
        quality = _scale(_avg(customer.bath_log), *c.ASPECT_RANGE["bath"]) / c.ASPECT_MAX
        out["bath"] = c.ASPECT_MAX * (0.5 * variety + 0.5 * quality)
        seen.append("bath")
    if customer.meal_quality:  # 料理: 調理スタッフの腕と、店の質
        out["food"] = _scale(customer.meal_quality, *c.ASPECT_RANGE["food"])
        seen.append("food")
    if customer.shopped is not None:  # グッズ: 品ぞろえと、自分の店のグッズ
        out["goods"] = game.goods_score(customer.shopped)
        seen.append("goods")
    clean = max(0.0, 1 - game.dirt / 100)
    calm = max(0.0, 1 - customer.unhappy / c.UNHAPPY_LIMIT)
    out["place"] = min(c.ASPECT_MAX, c.ASPECT_MAX * (c.PLACE_DIRT * clean + c.PLACE_UNHAPPY * calm
                                                     + c.PLACE_MANNERS * game.manners / 100)
                       + game.item_points("place"))
    if game.rules["sign"]:  # 貼り紙は雰囲気をこわす（マナーが足りている店は、はがしたほうがいい）
        out["place"] = max(0.0, out["place"] - c.SIGN_PLACE)
    hired = [s for s in game.staff.values() if s]
    morale = _avg([s["morale"] for s in hired]) / 100
    smile = c.TRAIT["smile"] if game.trait("front") == "smile" else 0.0  # 笑顔の受付は、腕より感じがいい
    staff = 0.6 * min(1.0, (game.skill("front") + smile) / 3) + 0.4 * morale
    calm_wait = max(0.0, 1 - customer.wait_ticks / c.HOSP_WAIT)
    out["hosp"] = min(c.ASPECT_MAX, c.ASPECT_MAX * (c.HOSP_STAFF * staff + c.HOSP_CALM * calm_wait)
                      + game.item_points("hosp"))  # 小物（ドライヤーなど）
    out["fun"] = min(c.ASPECT_MAX, c.ASPECT_MAX * min(1.0, getattr(customer, "fun", 0.0)) + game.item_points("fun"))
    out["judge"] = customer.inspector
    out["seen"] = seen
    return out


def _seen(v):
    """その審査員が体験した観点（seen がない古い記録は、点のついた観点）。"""
    return set(v.get("seen") or (k for k in VISIT_ASPECTS if v.get(k)))


def character(game):
    """革新（0〜ASPECT_MAX。キーは character）: 看板になる設備と、攻めた設定。発表のときの店の姿で決める。

    アウフグースの盛り上がりは「楽しさ」で見る。
    """
    kinds = set(game.kinds)
    points = 0
    if "loyly" in kinds:
        points += 5
    if "tent" in kinds:  # アウトドアサウナ
        points += 3
    if kinds & set(fa.MILD_KINDS):  # スチーム・塩サウナ
        points += c.MILD_CHARACTER
    if "single" in kinds:  # シングル水風呂
        points += 2
    if any(fa.landmark(k) for k in kinds):  # 名物設備
        points += c.LANDMARK_CHARACTER
    points += game.style_character() + game.look_character()  # サウナ室のこだわり（ケロ材・暗め・白樺の香りなど）
    if any(f.outdoor and f.kind == "rest" for f in game.world.facilities):  # 森の外気浴
        points += 2
    warm = [r for r in game.rooms if r["temp"] is not None]
    points += 2 if any(r["temp"] >= 96 for r in warm) else 0
    points += max((c.STOVE[r["stove"]]["character"] for r in warm), default=0)  # 薪・大型ストーン
    kinds_needed, bonus = c.GOODS_CHARACTER  # 自分の店のグッズ
    points += bonus if game.goods_kinds() >= kinds_needed else 0
    points += 2 if min((game.water_temp_of(r["id"]) for r in game.rooms if r["kind"] == "water"), default=game.water_temp) <= 14 else 0
    points += min(5, max(0, len(kinds) - 4))  # 受付を含めた種類が 5 つ以上で 1 点ずつ
    return min(c.ASPECT_MAX, points)


def national_rank(total):
    """合計点からの全国順位（1〜NATION_FACILITIES）。合計が同じなら同じ順位。"""
    span = 100 - c.NATION_RANK_LOW
    share = max(0.0, min(1.0, (100 - total) / span))
    return max(1, min(c.NATION_FACILITIES, round(c.NATION_FACILITIES ** share)))


def hats(total):
    return sum(total >= s for s in c.HAT_SCORES)


# 観点 → それを採点するのに要る施設（店にひとつもなければ、その観点は採点しない）
NEEDS = {"heat": fa.WARM_KINDS, "cold": fa.WATER_KINDS, "rest": ("rest", "indoor_rest"),
         "bath": fa.BATH_KINDS, "food": ("restaurant",), "goods": ("shop",)}


def offered(kinds):
    """その店で採点できる観点（接客・楽しさ・場はいつでも）。"""
    kinds = set(kinds)
    return {k for k, need in NEEDS.items() if kinds & set(need)} | {"hosp", "fun", "place"}


def judge_points(spec, scores, offer=None):
    """審査員が自分の重みでつける点（0〜JUDGE_POINTS）。offer が来たら、その観点だけで重みをつけ直す。"""
    weights = {k: w for k, w in spec["weights"].items() if offer is None or k in offer}
    total = sum(weights.values()) or 1.0
    return JUDGE_POINTS * sum(w * scores.get(k, 0) for k, w in weights.items()) / total / c.ASPECT_MAX


def _comment(spec, scores, offer):
    """講評の一言: 重く見る観点（店にあるもの）のうち、いちばん良いもの（ほめる）か、いちばん悪いもの（注文）。"""
    keys = sorted((k for k in spec["weights"] if k in offer), key=lambda k: -spec["weights"][k])[:3] or ["place"]
    best = max(keys, key=lambda k: scores.get(k, 0))
    worst = min(keys, key=lambda k: scores.get(k, 0))
    if specialty(spec) not in offer:
        return "none", specialty(spec)
    if scores.get(worst, 0) < c.COMMENT_LOW:
        return "low", worst
    return ("high", best) if scores.get(best, 0) >= c.COMMENT_HIGH else ("mid", best)


def judge(game, visits):
    """発表の結果: {"year", "scores", "total", "rank", "selected", "hats", "awards", "visits", "panel"}。

    year は何回目の発表か。rank は全国順位、selected は上位 SELECT_COUNT に入ったか。

    panel は審査員ごとの {"judge", "points", "hats", "comment"}（来なかった審査員は 0 点）。
    """
    char = character(game)
    offer = offered(game.kinds)
    by_judge = {v.get("judge"): v for v in visits}
    # 観点の点: その観点を体験した審査員の平均（だれも体験しなければ 0）
    scores = {}
    for key in VISIT_ASPECTS:
        values = [v[key] for v in by_judge.values() if key in _seen(v)]
        scores[key] = round(_avg(values))
    if "goods" in offer and visits:
        # 「物」は、調査員が来た日ではなく、発表までの 1 年の品ぞろえで決める（だれも売店に寄れなかった年も 0 点にしない）
        scores["goods"] = game.goods_score()
    panel = []
    for spec in JUDGES:
        seen = by_judge.get(spec["key"])
        own = _seen(seen) if seen else set()  # 体験しなかった観点は、体験した審査員の点を聞く
        mine = {k: (seen[k] if k in own and k != "goods" else scores[k]) for k in VISIT_ASPECTS}
        points = judge_points(spec, mine, offer) if seen else 0.0
        recommend = hats(points + char)
        if specialty(spec) not in offer:
            recommend = min(recommend, JUDGE_CAP)
        panel.append({"judge": spec["key"], "points": round(points), "hats": recommend,
                      "comment": list(_comment(spec, mine, offer)) if seen else ["absent", ""]})
    scores["character"] = char
    total = round(_avg([p["points"] for p in panel]) + char)
    recommended = sorted(p["hats"] for p in panel)
    hat_count = recommended[len(recommended) // 2]  # 協議: 真ん中の審査員の推す数
    awards = []
    fair = game.fair_price("sauner")
    if game.price <= fair * c.BIB_RATIO and total >= c.BIB_TOTAL:
        awards.append("bib")
    for key, award in (("heat", "stove"), ("cold", "cold"), ("place", "towel"), ("bath", "bath"),
                       ("food", "food"), ("goods", "goods"), ("hosp", "hosp"), ("fun", "fun")):
        if scores[key] >= c.AWARD_ASPECT:
            awards.append(award)
    number = len(game.judgments) + 1
    if number <= c.ROOKIE_YEARS and total >= c.ROOKIE_TOTAL:
        awards.append("rookie")
    rank = national_rank(total) if visits else c.NATION_FACILITIES
    return {"year": number, "scores": scores, "total": total, "rank": rank,
            "selected": rank <= c.SELECT_COUNT, "hats": hat_count,
            "awards": awards, "visits": len(visits), "panel": panel}


def fame(result):
    """受賞による、翌年の来店の倍率。"""
    selected = c.FAME_SELECTED if result.get("selected") else 0.0  # 11 施設に選ばれた（古い結果にはない）
    return 1 + c.FAME_PER_HAT * result["hats"] + c.FAME_PER_AWARD * len(result["awards"]) + selected


def ending(results, funds):
    """5 回の結果からエンディングを決める（text_ja.ENDINGS のキー）。

    legend: 選出されてハット 3 個、listed: 選出された。
    popular: 賞はなくても、5 年でたくさんの客が来た（ENDING_POPULAR_GUESTS 人。赤字でなければ）。
    それ以外は資金で local / struggle。
    """
    chosen = [r for r in results if r.get("selected")]
    if any(r["hats"] >= 3 for r in chosen):
        return "legend"
    if chosen:
        return "listed"
    guests = sum((r.get("report") or {}).get("guests", 0) for r in results)
    if funds >= 0 and guests >= c.ENDING_POPULAR_GUESTS:
        return "popular"
    return "local" if funds >= 0 else "struggle"
