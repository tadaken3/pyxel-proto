"""店の評価カード: ムシュランの観点ごとの点と、いま点を下げているもの（減点のもと）。Pyxel には依存しない。

観点の点は、いちばん新しい発表の結果（発表の前は None）。
減点のもとは、直近の口コミの不満（何件中何件）と、いまの店の状態（汚れ・傷んだ部屋・マナー・料金）から出す。
上げ方の一言は text_ja.SCORE_HINTS / MINUS_HINTS。
"""

import const
from sim import facilities as fa
from sim import judging
from sim import review

DIRT_WARN, WEAR_WARN, MANNERS_WARN = 40, 50, 50


def aspects(game):
    """[(観点, 点 or None)]。いちばん新しい発表の点（観点が少なかったころの結果なら、ない観点は None）。"""
    last = game.judgments[-1]["scores"] if game.judgments else {}
    return [(key, last.get(key)) for key in judging.ASPECTS]


def minus(game, limit=5):
    """減点のもと: [(キー, 数の文字列, 重さ)]。重いものから limit 件。"""
    out = []
    keys = game.review_keys
    if keys:
        for key in review.NEGATIVE:
            n = keys.count(key)
            if n:
                out.append((key, f"{n}/{len(keys)}件", n / len(keys)))
    if game.dirt > DIRT_WARN:
        out.append(("dirt_now", f"{round(game.dirt)}%", game.dirt / 100))
    worn = [r for r in game.rooms if r["wear"] > WEAR_WARN]
    if worn:
        out.append(("worn", f"{len(worn)}部屋", 0.2 + 0.05 * len(worn)))
    if game.manners < MANNERS_WARN:
        out.append(("manners", f"{round(game.manners)}", (MANNERS_WARN - game.manners) / 100))
    out.sort(key=lambda item: -item[2])
    return out[:limit]


def star_target(game):
    """次にめざす★: (目標の★, そこで建てられるようになる施設 or None)。★5 なら None。

    まだ解放していない施設の★と、0.5 きざみの次の★のうち、近いほう。
    """
    rating = round(game.rating, 1)
    if rating >= 5.0:
        return None
    step = min(5.0, (int(rating * 2) + 1) / 2)
    pending = sorted((v, k) for k, v in game.unlock_rating.items() if v > rating and not game.is_unlocked(k))
    if pending and pending[0][0] <= step:
        return pending[0]
    return step, None


def fix_place(game, kind, key):
    """やることの行をタップしたときに開く場所: ("room", 部屋の id, カード) / ("build", 種類 or None)
    / ("tab", 経営メニューのタブ名) / ("score", キー) / ("goal",)。

    kind・key は todo() の行。口コミの不満は、直せるところ（部屋・スタッフ・設定・方針）へ。
    """
    def room_of(kinds, pick=max, by=lambda r: 0):
        rooms = [r for r in game.rooms if r["kind"] in kinds]
        return pick(rooms, key=by) if rooms else None

    if kind == "goal":
        return ("goal",)
    if kind == "want":
        return ("build", key)
    if kind == "crowded" or (kind == "minus" and key == "crowded"):
        jam = bottleneck(game)
        target = jam[0] if kind == "minus" and jam else key
        room = room_of((target,), by=lambda r: len(game.world.by_id[r["id"]].queue))
        return ("room", room["id"], ("expand_w", room["kind"])) if room else ("score", key)
    if kind == "minus":
        if key in ("dirty", "dirt_now"):
            return ("tab", "スタッフ")
        if key in ("water_warm", "water_too_cold"):  # 水風呂の温度: その部屋のカードへ（部屋ごとに決められる）
            room = room_of(("water",))
            card = "temp_down" if key == "water_warm" else "temp_up"
            return ("room", room["id"], (card, "water")) if room else ("tab", "料金・温度")
        if key == "pricey":
            return ("tab", "料金・温度")
        if key == "manners":
            return ("tab", "方針")
        if key in ("sauna_cool", "sauna_too_hot"):
            room = room_of(("sauna", "loyly", "tent", "theater"))
            card = "temp_up" if key == "sauna_cool" else "temp_down"
            return ("room", room["id"], (card, room["kind"])) if room else ("score", key)
        if key == "worn":
            room = room_of([r["kind"] for r in game.rooms], by=lambda r: r["wear"])
            return ("room", room["id"], ("repair", room["kind"]))
        if key in ("few_baths", "nothing_to_do"):
            return ("build", wants(game))
    return ("score", key)


def weakest(game):
    """いちばん低い観点（発表の前は None）。"""
    scored = [(v, k) for k, v in aspects(game) if v is not None]
    return min(scored)[1] if scored else None


def bottleneck(game):
    """いちばん待たせている部屋: (種類, 待っている人数)。だれも待っていなければ None。"""
    busy = [(len(f.queue), f.kind) for f in game.world.facilities if f.queue]
    if not busy:
        return None
    n, kind = max(busy)
    return (kind, n) if n >= 2 else None


def wants(game):
    """お客さんが欲しがっている施設の種類（口コミの不満から）。なければ None。"""
    keys = game.review_keys
    if keys.count("nothing_to_do") >= 3:
        for kind in ("restaurant", "lounge"):
            if kind not in game.kinds:
                return kind
    if keys.count("few_baths") >= 3:
        for kind in fa.BATH_KINDS:
            if kind not in game.kinds and game.buildable(kind):
                return kind
    return None


def todo(game):
    """今やるべきこと（多くて 3 つ）: [(種類, キー, 値)]。
    種類: "minus"（いちばん重い減点のもと）/ "aspect"（いちばん低い観点）/ "goal"（発表前は小目標）
         / "crowded"（いちばん待たせている部屋）/ "want"（欲しがっている施設）
    """
    from sim import goals
    out = []
    minus_items = minus(game, 1)
    if minus_items:
        out.append(("minus", minus_items[0][0], minus_items[0][1]))
    weak = weakest(game)
    if weak is not None:
        out.append(("aspect", weak, dict(aspects(game))[weak]))
    elif goals.current(game):
        out.append(("goal", goals.current(game)[0], None))
    jam = bottleneck(game)
    if jam:
        out.append(("crowded", jam[0], jam[1]))
    else:
        want = wants(game)
        if want:
            out.append(("want", want, None))
    return out[:3]


def numbers(game):
    """経営の数字: [(キー, 値)]。値は数（文字にするのは画面側）。先月の決算がなければ None。"""
    last = game.history[-1] if game.history else None
    recent = game.history[-3:]
    guests = last.get("guests", 0) if last else 0
    costs = last["costs"] if last else {}
    return [
        ("profit", last["profit"] if last else None),
        ("profit3", round(sum(m["profit"] for m in recent) / len(recent)) if recent else None),
        ("per_day", guests // 30 if last else None),
        ("per_guest", round(last["sales_total"] / guests) if last and guests else None),
        ("regulars", round(100 * game.regulars / const.REGULARS_MAX)),
        ("utilities", sum(costs.get(k, 0) for k in ("electric", "gas", "water")) if last else None),
    ]  # 手元の資金は上の帯、入浴料と目安は経営 → 設定、借入は銀行にあるので、ここには出さない
