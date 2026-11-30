"""ムシュランの審査。Pyxel には依存しない。

覆面調査員（ガチ勢のサウナー）が年に数回来店し、その体験から 熱 / 冷 / 休 / 場 を採点する。
冬の終わりの発表で、調査員の点の平均に「個性」を足して、ハット 0〜3 個と部門賞を決める。
"""

import const as c

ASPECTS = ("heat", "cold", "rest", "place", "character")  # 熱 / 冷 / 休 / 場 / 個性
AWARDS = ("bib", "stove", "cold", "towel", "rookie")       # 部門賞（text_ja.AWARDS）
ENDINGS = ("legend", "listed", "local", "struggle")       # text_ja.ENDINGS


def _avg(values):
    return sum(values) / len(values) if values else 0.0


def visit(customer, dirt, manners=100.0):
    """調査員 1 回ぶんの点（熱・冷・休・場、各 0〜ASPECT_MAX）。場は清潔さ・待たされなさ・客のマナー。"""
    log, top = customer.sets_log, c.ASPECT_MAX
    def part(i, key):
        if not log:  # 1 セットも回れなかった
            return 0.0
        low, full = c.ASPECT_RANGE[key]
        return top * max(0.0, min(1.0, (_avg([s[i] for s in log]) - low) / (full - low)))
    clean = max(0.0, 1 - dirt / 100)
    calm = max(0.0, 1 - customer.unhappy / c.UNHAPPY_LIMIT)
    place = top * (c.PLACE_DIRT * clean + c.PLACE_UNHAPPY * calm + c.PLACE_MANNERS * manners / 100)
    return {"heat": part(0, "heat"), "cold": part(1, "cold"), "rest": part(2, "rest"), "place": place}


def character(game):
    """個性（0〜ASPECT_MAX）: 看板になる設備と、攻めた設定。発表のときの店の姿で決める。"""
    kinds = set(game.kinds)
    points = 0
    if "loyly" in kinds:
        points += 5
        aufguss = game.staff["aufguss"]
        points += 4 if aufguss and aufguss["level"] >= 3 else 0
    warm = [r for r in game.rooms if r["temp"] is not None]
    points += 2 if any(r["temp"] >= 96 for r in warm) else 0
    points += max((c.STOVE[r["stove"]]["character"] for r in warm), default=0)  # 薪・大型ストーン
    kinds_needed, bonus = c.GOODS_CHARACTER  # 自分の店のグッズ
    points += bonus if game.goods_kinds() >= kinds_needed else 0
    points += 2 if game.water_temp <= 14 else 0
    points += min(5, max(0, len(kinds) - 4))  # 受付を含めた種類が 5 つ以上で 1 点ずつ
    return min(c.ASPECT_MAX, points)


def hats(total):
    return sum(total >= s for s in c.HAT_SCORES)


def judge(game, visits):
    """発表の結果: {"year", "scores", "total", "hats", "awards", "visits"}。"""
    scores = {k: _avg([v[k] for v in visits]) for k in ASPECTS[:4]}
    scores["character"] = character(game)
    scores = {k: round(v) for k, v in scores.items()}
    total = sum(scores.values())
    awards = []
    if game.price <= c.BIB_PRICE and total >= c.BIB_TOTAL:
        awards.append("bib")
    if scores["heat"] >= c.AWARD_ASPECT:
        awards.append("stove")
    if scores["cold"] >= c.AWARD_ASPECT:
        awards.append("cold")
    if scores["place"] >= c.AWARD_ASPECT:
        awards.append("towel")
    if game.year - 1 <= c.ROOKIE_YEARS and total >= c.ROOKIE_TOTAL:  # 発表は年が明けた直後に出る
        awards.append("rookie")
    return {"year": game.year - 1, "scores": scores, "total": total, "hats": hats(total),
            "awards": awards, "visits": len(visits)}


def fame(result):
    """受賞による、翌年の来店の倍率。"""
    return 1 + c.FAME_PER_HAT * result["hats"] + c.FAME_PER_AWARD * len(result["awards"])


def ending(results, funds):
    """5 年の結果からエンディングを決める（text_ja.ENDINGS のキー）。"""
    best = max((r["hats"] for r in results), default=0)
    if best >= 3:
        return "legend"
    if best >= 1:
        return "listed"
    return "local" if funds >= 0 else "struggle"
