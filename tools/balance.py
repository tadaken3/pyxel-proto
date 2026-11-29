#!/usr/bin/env python3
"""何も操作しないまま店を回し、季節ごとの数字を出す（バランス確認用）。

使い方: python3 tools/balance.py [年数] [乱数の種]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sauna_inc"))

import const  # noqa: E402
from sim.game import Game  # noqa: E402
import text_ja  # noqa: E402

years = int(sys.argv[1]) if len(sys.argv) > 1 else 2
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
game = Game(seed)
season_ticks = const.TICKS_PER_MONTH * const.MONTHS_PER_SEASON

print("年 季節      資金   売上  来店  ★評価 平均客数 ととのい率 あきらめ/人")
for _ in range(years * 4):
    label = f"{game.year} {text_ja.SEASONS[game.season]}"
    funds0, guests_sum = game.funds, 0
    game.stats = dict.fromkeys(game.stats, 0)
    for _ in range(season_ticks):
        game.step()
        guests_sum += game.guests
    s = game.stats
    served = max(1, s["served"])
    print(f"{label:>4} {game.funds:>10,} {game.funds - funds0:>6,} {s['arrived']:>5} "
          f"{game.rating:>6.2f} {guests_sum / season_ticks:>8.1f} "
          f"{s['totonou'] / served:>9.0%} {s['skips'] / served:>10.2f}")
