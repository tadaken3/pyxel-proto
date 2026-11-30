#!/usr/bin/env python3
"""店を自動で回し、季節ごとの数字を出す（バランス確認用）。

使い方: [STAGE=ステージ] python3 tools/balance.py [年数] [乱数の種] [遊び方]
遊び方:
  idle  何も操作しない（既定）
  play  お金が貯まるたびに、決まった順で雇う・増設する・建てる（サウナ中心の店）
  sento お風呂中心の店を同じように育てる
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sauna_inc"))

import const  # noqa: E402
from sim.game import Game  # noqa: E402
import text_ja  # noqa: E402

RESERVE = 15_000  # これだけは手元に残して買う

# (操作, 引数...) を上から順に、資金が足りたら実行する。部屋は種類で指す（同じ種類が複数あれば最初のもの）
#   build 種類 [幅 奥行き [階]] / wide 種類（横に広げる）/ deep 種類（奥へ広げる）/ up 種類（グレード）
#   hire 役職 / train 役職 / floor（2 階）/ demolish 種類
PLANS = {
    "idle": [],
    "play": [("wide", "rest"), ("hire", "clean"), ("deep", "rest"), ("build", "loyly"), ("hire", "aufguss"),
             ("wide", "water"), ("build", "restaurant"), ("hire", "cook"), ("wide", "sauna"), ("build", "lounge"),
             ("deep", "sauna"), ("build", "shop"), ("up", "reception"), ("wide", "loyly"), ("train", "aufguss"),
             ("train", "clean"), ("up", "sauna"), ("deep", "loyly"), ("up", "loyly"), ("train", "aufguss"),
             ("wide", "rest"), ("up", "rest"), ("deep", "water"), ("up", "water"),
             ("floor",), ("build", "rest", 5, 3, 1), ("build", "water", 4, 3, 1), ("build", "loyly", 6, 3, 1),
             ("train", "front"), ("train", "cook"), ("up", "reception"), ("wide", "lounge"), ("up", "loyly"),
             ("up", "sauna"), ("train", "clean"), ("train", "aufguss"), ("train", "front"), ("train", "clean")],
    "sento": [("wide", "rest"), ("hire", "clean"), ("build", "bath"), ("up", "reception"), ("build", "open_bath"),
              ("build", "restaurant"), ("hire", "cook"), ("build", "lounge"), ("wide", "bath"), ("deep", "bath"),
              ("train", "clean"), ("demolish", "sauna"), ("build", "soda"), ("wide", "open_bath"),
              ("wide", "restaurant"), ("up", "bath"), ("up", "open_bath"),
              ("floor",), ("build", "jet", 4, 3, 1), ("build", "rest", 5, 3, 1), ("build", "water", 4, 3, 1),
              ("build", "bath", 6, 4, 1), ("build", "lounge", 5, 4, 1), ("build", "restaurant", 5, 4, 1),
              ("train", "front"), ("train", "cook"), ("train", "clean"), ("up", "reception"), ("up", "soda"),
              ("build", "shop"), ("train", "clean"), ("train", "front")],
}


def first_room(game, kind):
    return next((r for r in game.rooms if r["kind"] == kind), None)


def cost_of(game, action):
    """必要な資金。もうできない操作なら None。"""
    kind = action[0]
    if kind == "build":
        w, d = (action[2], action[3]) if len(action) > 2 else (None, None)
        floor = action[4] if len(action) > 4 else 0
        if floor and not game.has_2f or game.find_space(action[1], floor, w, d) is None:
            return None
        return game.build_cost(action[1], w, d)
    if kind in ("wide", "deep", "up", "demolish"):
        room = first_room(game, action[1])
        if room is None:
            return None
        if kind == "demolish":
            return 0
        if kind == "up":
            return game.upgrade_cost(room["id"])
        return game.expand_cost(room["id"], "w" if kind == "wide" else "d")
    if kind == "train":
        return game.train_cost(action[1])
    if kind == "floor":
        return None if game.has_2f else const.SECOND_FLOOR_COST
    return 0


def do(game, action):
    kind = action[0]
    if kind == "build":
        w, d = (action[2], action[3]) if len(action) > 2 else (None, None)
        floor = action[4] if len(action) > 4 else 0
        spot = game.find_space(action[1], floor, w, d)
        return spot is not None and game.build(action[1], floor, spot[0], spot[1], w, d) is not None
    if kind in ("wide", "deep", "up", "demolish"):
        room_id = first_room(game, action[1])["id"]
        if kind == "up":
            return game.upgrade(room_id)
        if kind == "demolish":
            return game.demolish(room_id)
        return game.expand(room_id, "w" if kind == "wide" else "d")
    if kind == "train":
        ok = game.train(action[1])
        staff = game.staff[action[1]]
        while ok and staff["wage"] < staff["ask"]:  # 研修で上がった希望に給料を合わせる
            game.change_wage(action[1], 1)
        return ok
    return {"hire": lambda: game.hire(action[1]), "floor": game.buy_second_floor}[kind]()


years = int(sys.argv[1]) if len(sys.argv) > 1 else 2
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
plan = list(PLANS[sys.argv[3] if len(sys.argv) > 3 else "idle"])
game = Game(seed, os.environ.get("STAGE", "tokyo"))  # ステージは環境変数 STAGE（tokyo / city / mountain）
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
        if plan is not None and tick % 30 == 0 and "shop" in game.kinds:  # 売店があればグッズを切らさない
            for item in ("drink", "hat", "towel"):
                cost = game.order_cost(item)
                if game.stock[item] < 5 and cost is not None and game.funds >= cost + RESERVE:
                    game.order(item)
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
