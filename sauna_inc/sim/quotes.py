"""口コミの名言・迷言: たまに、ふつうの口コミとは別に変な一言が残る。Pyxel には依存しない。

needs: その種類の部屋があるときだけ出る。tone: good（★4 以上の客）/ bad（★2 以下の客）。
"""

CHANCE = 0.04   # 口コミ 1 件ごとに、迷言になる確率
KEEP = 12       # 残す数（新しいものから）

QUOTES = (
    ("wallet", (), "good"), ("three_hours", (), "good"), ("past_life", ("water", "single"), "good"),
    ("live_here", (), "good"), ("day_off", (), "good"), ("kinder", (), "good"),
    ("fan_life", ("loyly",), "good"), ("chair", ("rest",), "good"), ("work_for_meal", ("restaurant",), "good"),
    ("no_towel", (), "good"), ("satori", ("single",), "good"), ("bath_loop", ("bath", "open_bath"), "good"),
    ("hat", ("shop",), "good"), ("tent_smoke", ("tent",), "good"),
    ("queue_totonou", (), "bad"), ("queue_hot", (), "bad"), ("shoebox", (), "bad"),
    ("floor", (), "bad"), ("wallet_cold", (), "bad"), ("stare", (), "bad"),
)
KEYS = tuple(k for k, _, _ in QUOTES)


def pick(game, stars, rng):
    """その客の口コミが迷言になるなら、そのキー。ならなければ None。"""
    tone = "good" if stars >= 4 else ("bad" if stars <= 2 else None)
    if tone is None or rng.random() >= CHANCE:
        return None
    kinds = set(game.kinds)
    recent = {q[0] for q in game.quotes[-6:]}
    pool = [k for k, needs, tn in QUOTES if tn == tone and (not needs or kinds & set(needs)) and k not in recent]
    return rng.choice(pool) if pool else None
