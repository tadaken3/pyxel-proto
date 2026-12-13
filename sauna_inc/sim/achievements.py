"""実績としばりプレイ: 何度遊んでも残る記録。Pyxel には依存しない。

kind: normal（ふつうの実績。毎月たしかめる）/ challenge（しばり。ムシュランの発表のときの店の姿でたしかめる）
"""

from sim import facilities as fa

WARM = fa.WARM_KINDS
CHEAP_PRICE = 1500


def _hats(g):
    return g.judgments[-1]["hats"] if g.judgments else 0


def _warm_rooms(g):
    return [r for r in g.rooms if r["kind"] in WARM]


def _all_tv(g):
    rooms = [r for r in g.rooms if r["kind"] in ("sauna", "loyly")]
    return bool(rooms) and all(g.style(r["id"]).get("sound") == "tv" for r in rooms)


RULES = (
    ("first_hat", "normal", lambda g: _hats(g) >= 1),
    ("two_hats", "normal", lambda g: _hats(g) >= 2),
    ("three_hats", "normal", lambda g: _hats(g) >= 3),
    ("selected", "normal", lambda g: any(r.get("selected") for r in g.judgments)),
    ("top100", "normal", lambda g: any(r.get("rank", 10 ** 9) <= 100 for r in g.judgments)),
    ("master", "normal", lambda g: g.star_master()),
    ("yumeguri", "normal", lambda g: sum(1 for k in set(g.kinds) if k in fa.BATH_KINDS) >= 3),
    ("incidents10", "normal", lambda g: len(g.incident_log) >= 10),
    ("gambler", "normal", lambda g: any(r.endswith("_lucky") for _, r in g.incident_log)),
    ("decorator", "normal", lambda g: len(g.decor) >= 6),
    ("quotes5", "normal", lambda g: len(g.quotes) >= 5),
    ("ending", "normal", lambda g: bool(g.ending)),
    ("tv_cm", "normal", lambda g: g.ever_tv_cm),
    ("tv_cm_year", "normal", lambda g: g.tv_cm_year),
    # --- しばり（発表のときにたしかめる）---
    ("no_water", "challenge", lambda g: _hats(g) >= 1 and not {"water", "single"} & set(g.kinds)),
    ("one_sauna", "challenge", lambda g: _hats(g) >= 2 and len(_warm_rooms(g)) == 1),
    ("tiny", "challenge", lambda g: _hats(g) >= 1 and len(g.rooms) <= 6),
    # 発表の前だけ下げてもだめ: その年度ずっと CHEAP_PRICE 円以下（年間レポートの max_price）
    ("cheap", "challenge", lambda g: _hats(g) >= 1 and 0 < g.judgments[-1]["report"]["max_price"] <= CHEAP_PRICE),
    ("shark_hat", "challenge", lambda g: _hats(g) >= 1 and g.shark > 0),
    ("tv_only", "challenge", lambda g: _hats(g) >= 1 and _all_tv(g)),
    ("no_loan", "challenge", lambda g: bool(g.ending) and not g.ever_loan),
)
KEYS = tuple(k for k, _, _ in RULES)
KIND = {k: kind for k, kind, _ in RULES}


def check(game, judged=False):
    """いま達成している実績のキーの集まり。judged: ムシュランの発表の直後（しばりもたしかめる）。"""
    done = set()
    for key, kind, rule in RULES:
        if kind == "challenge" and not judged:
            continue
        try:
            if rule(game):
                done.add(key)
        except (KeyError, IndexError, TypeError):
            continue
    return done
