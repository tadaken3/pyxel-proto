"""思い出: これまでに開いたお店の記録。セーブは 1 つだが、お店の名前・姿・どこまでいったかは残す。Pyxel には依存しない。

お店ごと（game.store_id）に 1 件。月が替わるたび・閉店したとき・「はじめから」で上書きされたときに書き直す。
姿は部屋の並び（rooms）で残し、見るときに描き直す（画像はとっておかない）。
"""

MAX_ENTRIES = 30
ROOM_KEYS = ("id", "kind", "floor", "x", "y", "w", "d", "level", "stove", "temp", "wear")


def entry(game, closed=False):
    """いまのお店の記録。closed: 閉店した（破産・はじめから）。"""
    from view.iso import store_name  # 名前の組み立ては画面側（text_ja）にある
    from sim import titles
    judged = [r for r in game.judgments if "rank" in r]
    return {
        "id": game.store_id,
        "name": store_name(game),
        "stage": game.location,
        "brand": dict(game.brand),
        "shop_name": game.shop_name,
        "year": game.year,
        "season": game.season,
        "funds": int(game.funds),
        "pop_rank": game.rank,                                          # 人気ランキング（いま）
        "best_rank": min((r["rank"] for r in judged), default=None),    # ムシュランの全国順位の最高
        "hats": max((r["hats"] for r in game.judgments), default=0),
        "selected": any(r.get("selected") for r in judged),
        "awards": sum(len(r["awards"]) for r in game.judgments),
        "ending": game.ending,
        "closed": bool(closed or game.bankrupt),
        "bankrupt": bool(game.bankrupt),
        "rooms": [{k: r[k] for k in ROOM_KEYS} for r in game.rooms],
        "lot_width": game.lot_width,
        "has_2f": game.has_2f,
        "zones": 1,  # ロビー → 更衣室 → 浴場 の間取り（この印がない記録は、姿を描かない）
        "title": titles.title(game),
        "look": {"theme": game.theme, "facade": game.facade, "decor": [dict(d) for d in game.decor]},
    }


def merge(archive, item):
    """記録の一覧に、1 件を足すか書き直す（新しいものが先頭）。多すぎたら古いものから消す。"""
    rest = [e for e in archive if isinstance(e, dict) and e.get("id") != item["id"]]
    return [item] + rest[:MAX_ENTRIES - 1]


def close(archive, store_id):
    """そのお店を閉店にする（「はじめから」で上書きしたとき）。"""
    for e in archive:
        if isinstance(e, dict) and e.get("id") == store_id:
            e["closed"] = True
    return archive


def rebuild(item):
    """記録から、絵を描くためのお店（Game）を作り直す。壊れていたら None。"""
    from sim.game import Game
    from sim import location as loc
    try:
        if item["stage"] not in loc.STAGES:
            return None
        game = Game(0, item["stage"])
        if "zones" not in item:  # 前の間取りの記録は、いまの建物には置けない
            return None
        game.rooms = [dict(r) for r in item["rooms"]]
        game.next_id = max((r["id"] for r in game.rooms), default=0) + 1
        game.lot_width = int(item["lot_width"])
        game.has_2f = bool(item["has_2f"])
        game.brand.update({k: int(v) for k, v in item["brand"].items() if k in game.brand})
        game.shop_name = str(item.get("shop_name", ""))
        import const
        look = item.get("look") or {}
        game.theme = look.get("theme", "standard") if look.get("theme") in const.THEMES else "standard"
        game.facade = look.get("facade", "standard") if look.get("facade") in const.FACADES else "standard"
        game.decor = [dict(d) for d in look.get("decor", []) if isinstance(d, dict)]
        if not game._valid_decor():
            game.decor = []
        if not game._valid_rooms():
            return None
        game._reset_runtime()
        return game
    except (KeyError, TypeError, ValueError):
        return None
