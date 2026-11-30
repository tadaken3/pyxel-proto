#!/usr/bin/env python3
"""店を自動で回し、季節ごとの数字を出す（バランス確認用）。

使い方: python3 tools/balance.py [年数] [乱数の種] [遊び方]
遊び方:
  idle  何も操作しない（既定）
  play  お金が貯まるたびに、決まった順で雇う・増設する・建てる（サウナ中心の店）
  sento お風呂中心の店を同じように育てる
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sauna_inc"))

import const  # noqa: E402
from sim.game import Game  # noqa: E402
import text_ja  # noqa: E402

RESERVE = 15_000  # これだけは手元に残して買う

# (種類, 引数...) を上から順に、資金が足りたら実行する
PLANS = {
    "idle": [],
    "play": [("up", 3), ("hire", "clean"), ("up", 4), ("build", 1, "loyly"), ("hire", "aufguss"),
             ("up", 2), ("build", 5, "restaurant"), ("hire", "cook"), ("up", 3), ("build", 6, "lounge"),
             ("up", 0), ("build", 7, "shop"), ("up", 1), ("up", 4), ("train", "aufguss"), ("train", "clean"),
             ("up", 2), ("up", 0), ("up", 1), ("train", "aufguss"), ("up", 5), ("up", 6),
             ("floor",), ("build", 11, "rest"), ("build", 10, "water"), ("build", 8, "loyly"), ("up", 11),
             ("build", 9, "sauna"), ("up", 10), ("up", 8), ("up", 11), ("train", "front"), ("train", "cook"),
             ("build", 12, "lounge"), ("build", 13, "restaurant"), ("up", 9), ("up", 8), ("up", 10),
             ("train", "clean"), ("train", "aufguss"), ("train", "front"), ("train", "clean")],
    "sento": [("up", 3), ("hire", "clean"), ("build", 1, "bath"), ("up", 4), ("build", 5, "open_bath"),
              ("build", 6, "restaurant"), ("hire", "cook"), ("up", 4), ("build", 7, "lounge"),
              ("up", 1), ("up", 5), ("train", "clean"), ("demolish", 0), ("build", 0, "soda"),
              ("up", 0), ("up", 6), ("up", 7), ("up", 1), ("up", 5),
              ("floor",), ("build", 8, "jet"), ("build", 11, "rest"), ("build", 10, "water"), ("up", 8),
              ("build", 9, "bath"), ("build", 12, "lounge"), ("build", 13, "restaurant"), ("up", 11),
              ("train", "front"), ("train", "cook"), ("train", "clean"), ("up", 9), ("up", 10), ("up", 12),
              ("build", 14, "shop"), ("train", "clean"), ("train", "front")],
}


def cost_of(game, action):
    kind = action[0]
    if kind == "up":
        return game.upgrade_cost(action[1])
    if kind == "build":
        return game.build_cost(action[2])
    if kind == "train":
        return game.train_cost(action[1])
    if kind == "floor":
        return const.SECOND_FLOOR_COST
    return 0


def do(game, action):
    kind = action[0]
    def train():
        ok = game.train(action[1])
        staff = game.staff[action[1]]
        while ok and staff["wage"] < staff["ask"]:  # 研修で上がった希望に給料を合わせる
            game.change_wage(action[1], 1)
        return ok

    return {"up": lambda: game.upgrade(action[1]), "hire": lambda: game.hire(action[1]),
            "train": train, "floor": game.buy_second_floor, "demolish": lambda: game.demolish(action[1]),
            "build": lambda: game.build(action[1], action[2])}[kind]()


years = int(sys.argv[1]) if len(sys.argv) > 1 else 2
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
plan = list(PLANS[sys.argv[3] if len(sys.argv) > 3 else "idle"])
game = Game(seed)
if len(sys.argv) > 4:  # 温度を「ガチ勢向け」に寄せる
    game.sauna_temp, game.water_temp = 96, 13
season_ticks = const.TICKS_PER_MONTH * const.MONTHS_PER_SEASON

print("年 季節      資金  利益/季  来店(サウナー/風呂好き/家族/仕事帰り)  ★評価 順位 平均客数 あきらめ/人  この季節にしたこと")
for _ in range(years * 4):
    label = f"{game.year} {text_ja.SEASONS[game.season]}"
    funds0, guests_sum, done = game.funds, 0, []
    game.stats = dict.fromkeys(game.stats, 0)
    spent = 0
    if plan or len(sys.argv) > 3 and sys.argv[3] != "idle":
        # 入浴料は、いちばん多い客層が納得する額の少し下に合わせる
        demand = game.demand()
        main = max(demand, key=demand.get)
        target = round(game.fair_price(main) * 0.95 / 100) * 100
        while game.price != target and const.PRICE_RANGE[0] < target < const.PRICE_RANGE[1]:
            game.change("price", 1 if target > game.price else -1)
    for tick in range(season_ticks):
        game.step()
        guests_sum += game.guests
        if plan and tick % 30 == 0:
            cost = cost_of(game, plan[0])
            if cost is None:
                plan.pop(0)
            elif game.funds >= cost + (RESERVE if cost else 0) and do(game, plan[0]):
                spent += cost
                done.append(" ".join(map(str, plan.pop(0))))
    s = game.stats
    served = max(1, s["served"])
    mix = "/".join(f"{s[t]:>2}" for t in ("sauner", "bather", "family", "worker"))
    print(f"{label:>4} {game.funds:>10,} {game.funds - funds0 + spent:>8,} {s['arrived']:>5} ({mix})"
          f"{game.rating:>12.2f} {game.rank:>4} {guests_sum / season_ticks:>8.1f} {s['skips'] / served:>10.2f}  {', '.join(done)}")
print("業態:", text_ja.BUSINESS[game.business], "/ 残りの予定:", len(plan), "/ 借入:", game.loan,
      "/ 入浴料:", game.price, "/ 多い不満:", game.top_complaint())
for r in game.judgments:
    s = r["scores"]
    print(f"ムシュラン {r['year']}年目: 熱{s['heat']} 冷{s['cold']} 休{s['rest']} 場{s['place']} 個性{s['character']}"
          f" = {r['total']}点 ハット{r['hats']} 部門賞{r['awards']} 調査{r['visits']}回")
if game.ending:
    print("エンディング:", game.ending)
