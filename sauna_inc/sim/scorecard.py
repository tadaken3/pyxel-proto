"""店の評価カード: ムシュランの観点ごとの点と、いま点を下げているもの（減点のもと）。Pyxel には依存しない。

観点の点は、いちばん新しい発表の結果（発表の前は None）。
減点のもとは、直近の口コミの不満（何件中何件）と、いまの店の状態（汚れ・傷んだ部屋・マナー・料金）から出す。
上げ方の一言は text_ja.SCORE_HINTS / MINUS_HINTS。
"""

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


def weakest(game):
    """いちばん低い観点（発表の前は None）。"""
    scored = [(v, k) for k, v in aspects(game) if v is not None]
    return min(scored)[1] if scored else None
