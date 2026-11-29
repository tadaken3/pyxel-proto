#!/usr/bin/env python3
"""何も操作しないまま店を回し、季節ごとの数字を出す（バランス確認用）。

使い方: python3 tools/balance.py [年数] [乱数の種] [構成]
構成: hut（開業時のまま・既定） / sauna（サウナ専門） / sento（銭湯） / super（スーパー銭湯）
      hut 以外は、建設費ぶんの資金を足して最初から建ててある状態で回す。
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
PLANS = {
    "hut": [],
    "sauna": [(1, "loyly"), (5, "lounge")],
    "sento": [(0, None), (0, "bath"), (1, "open_bath")],
    "super": [(0, None), (0, "bath"), (1, "open_bath"), (5, "soda"), (6, "restaurant"), (7, "lounge")],
}
for lot, kind in PLANS[sys.argv[3] if len(sys.argv) > 3 else "hut"]:
    if kind is None:
        game.demolish(lot)
    else:
        game.funds += game.build_cost(kind)
        assert game.build(lot, kind)
print("業態:", text_ja.BUSINESS[game.business])
season_ticks = const.TICKS_PER_MONTH * const.MONTHS_PER_SEASON

print("年 季節      資金   売上  来店(サウナー/風呂好き/家族/仕事帰り)  ★評価 平均客数 あきらめ/人")
for _ in range(years * 4):
    label = f"{game.year} {text_ja.SEASONS[game.season]}"
    funds0, guests_sum = game.funds, 0
    game.stats = dict.fromkeys(game.stats, 0)
    for _ in range(season_ticks):
        game.step()
        guests_sum += game.guests
    s = game.stats
    served = max(1, s["served"])
    mix = "/".join(f"{s[t]:>2}" for t in ("sauner", "bather", "family", "worker"))
    print(f"{label:>4} {game.funds:>10,} {game.funds - funds0:>6,} {s['arrived']:>5} ({mix})"
          f"{game.rating:>12.2f} {guests_sum / season_ticks:>8.1f} {s['skips'] / served:>10.2f}")
