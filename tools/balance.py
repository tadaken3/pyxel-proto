#!/usr/bin/env python3
"""店を自動で回し、季節ごとの数字を出す（バランス確認用）。

使い方: [STAGE=ステージ] python3 tools/balance.py [年数] [乱数の種] [遊び方]
遊び方:
  idle  何も操作しない（既定）
  play  お金が貯まるたびに、決まった順で雇う・増設する・建てる（サウナ中心の店）
  sento お風呂中心の店を同じように育てる
  pro   新しい手を全部使う上手な遊び方（ガチ勢向け・黙浴・薪ストーブ・部屋ごとの温度・冷たい水風呂・グッズ）
  mix   お風呂とサウナを両方そろえる上手な遊び方（地方都市向け）
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sauna_inc"))

import const  # noqa: E402
from sim.game import Game  # noqa: E402
from sim import facilities as fa  # noqa: E402
import text_ja  # noqa: E402

RESERVE = 4_000_000  # これだけは手元に残して買う

# (操作, 引数...) を上から順に、資金が足りたら実行する。部屋は種類で指す（同じ種類が複数あれば最初のもの）
#   build 種類 [幅 奥行き [階]] / wide 種類（横に広げる）/ deep 種類（奥へ広げる）/ up 種類（グレード）
#   hire 役職 / train 役職 / floor（2 階）/ demolish 種類
#   policy 番号（客層の方針）/ hours 番号（営業時間）/ rule 名前 オンか（マナーのルール）
#   stove 種類 ストーブ / temp 種類 温度（その部屋の温度）/ water 温度（水風呂）/ order グッズ
#   sameshi 主役 味（サ飯を開発）
#   loyly 番号（ロウリュの間隔。const.LOYLY_MINUTES の何番目か）
#   need 種類（その種類がまだなければ建てる。地方都市ははじめから内湯がある）
PLANS = {
    # お風呂とサウナを両方そろえる上手な遊び方（家族連れと風呂好きの多い地方都市向け）
    "mix": [("rule", "sign", True), ("water", 14), ("wide", "rest"), ("hire", "clean"), ("need", "bath"),
            ("temp", "sauna", 86), ("build", "restaurant"), ("hire", "cook"), ("build", "loyly"),
            ("hire", "aufguss"), ("temp", "loyly", 98), ("build", "open_bath"), ("build", "lounge"),
            ("deep", "rest"), ("wide", "water"), ("stove", "loyly", "wood"), ("build", "shop"), ("order", "towel"),
            ("order", "hat"), ("hire", "front"), ("build", "tent"), ("up", "reception"), ("train", "aufguss"), ("loyly", 3),
            ("deep", "loyly"), ("up", "loyly"),
            ("up", "rest"), ("up", "water"), ("water", 13), ("train", "clean"), ("wide", "loyly"),
            ("up", "loyly"), ("up", "bath"), ("up", "open_bath"), ("train", "cook"), ("up", "reception"),
            ("floor",), ("build", "soda", 4, 3, 1), ("build", "rest", 5, 3, 1), ("build", "loyly", 5, 3, 1),
            ("temp", "loyly", 98), ("train", "front"), ("train", "aufguss"), ("train", "clean")],
    "pro": [("rule", "sign", True), ("water", 14), ("wide", "rest"), ("hire", "clean"), ("temp", "sauna", 86),
            ("build", "loyly"), ("hire", "aufguss"), ("temp", "loyly", 98), ("deep", "rest"), ("wide", "water"),
            ("stove", "loyly", "wood"), ("build", "shop"), ("order", "hat"), ("order", "towel"),
            ("rule", "silent", True), ("policy", 2), ("hire", "front"), ("build", "tent"), ("train", "aufguss"),
            ("loyly", 3),
            ("deep", "loyly"), ("up", "loyly"),
            ("up", "rest"), ("up", "water"), ("water", 13), ("train", "clean"), ("wide", "loyly"), ("up", "loyly"),
            ("build", "lounge"), ("train", "aufguss"), ("up", "sauna"), ("up", "reception"), ("deep", "water"),
            ("floor",), ("build", "rest", 5, 3, 1), ("build", "water", 4, 3, 1), ("build", "loyly", 5, 3, 1),
            ("temp", "loyly", 98), ("train", "front"), ("up", "reception"), ("wide", "lounge"), ("up", "rest"),
            ("up", "water"), ("train", "clean"), ("train", "aufguss")],
    "idle": [],
    "play": [("wide", "rest"), ("hire", "clean"), ("deep", "rest"), ("build", "loyly"), ("hire", "aufguss"),
             ("build", "restaurant"), ("hire", "cook"), ("wide", "water"), ("build", "lounge"), ("wide", "sauna"),
             ("deep", "sauna"), ("build", "shop"), ("up", "reception"), ("wide", "loyly"), ("train", "aufguss"),
             ("train", "clean"), ("up", "sauna"), ("deep", "loyly"), ("up", "loyly"), ("train", "aufguss"),
             ("wide", "rest"), ("up", "rest"), ("deep", "water"), ("up", "water"),
             ("floor",), ("build", "rest", 5, 3, 1), ("build", "water", 4, 3, 1), ("build", "loyly", 6, 3, 1),
             ("train", "front"), ("train", "cook"), ("up", "reception"), ("wide", "lounge"), ("up", "loyly"),
             ("up", "sauna"), ("train", "clean"), ("train", "aufguss"), ("train", "front"), ("train", "clean")],
    "sento": [("wide", "rest"), ("hire", "clean"), ("need", "bath"), ("up", "reception"), ("build", "open_bath"),
              ("build", "restaurant"), ("hire", "cook"), ("build", "lounge"), ("wide", "bath"), ("deep", "bath"),
              ("train", "clean"), ("demolish", "sauna"), ("build", "soda"), ("wide", "open_bath"),
              ("wide", "restaurant"), ("up", "bath"), ("up", "open_bath"),
              ("floor",), ("build", "jet", 4, 3, 1), ("build", "rest", 5, 3, 1), ("build", "water", 4, 3, 1),
              ("build", "bath", 6, 4, 1), ("build", "lounge", 5, 4, 1), ("build", "restaurant", 5, 4, 1),
              ("train", "front"), ("train", "cook"), ("train", "clean"), ("up", "reception"), ("up", "soda"),
              ("build", "shop"), ("train", "clean"), ("train", "front")],
}


def first_room(game, kind):
    """その種類の部屋のうち、いちばん新しいもの（2 階に建てた 2 つ目を温度の設定で指せるように）。"""
    return next((r for r in reversed(game.rooms) if r["kind"] == kind), None)


def _size(action):
    """計画の (幅, 奥行き) を、奥行きの決まった部屋の (幅, None) に置きかえる（広さはだいたい同じ）。"""
    if len(action) <= 2:
        return None, None
    w, d = action[2], action[3]
    min_w = fa.size_limits(action[1])[0][0]
    return max(min_w, round(w * d / const.ROOM_D)), None


def _can_grow(room):
    return room["kind"] not in ("reception", "locker") and room["w"] < fa.size_limits(room["kind"])[1][0]


def _wider_spot(game, room):
    """その部屋を 1 列広げて置ける空き (x, side)。なければ None。"""
    return game.find_space(room["kind"], room["floor"], room["w"] + 1, room["d"])


def cost_of(game, action):
    """必要な資金。もうできない操作なら None。"""
    kind = action[0]
    if kind == "build":
        w, d = _size(action)
        floor = action[4] if len(action) > 4 else 0
        if floor and not game.has_2f:
            return None
        if not game.buildable(action[1]):  # このステージでは建てられない（都心のテントサウナなど）: 飛ばす
            return None
        if game.find_space(action[1], floor, w, d) is None:  # 空きがなければ、まず増築（できなければあきらめる）
            return None if floor or game.extend_cost() is None else game.extend_cost()
        return game.build_cost(action[1], w, d)
    if kind in ("wide", "deep", "up", "demolish"):
        room = first_room(game, action[1])
        if room is None:
            return None
        if kind == "demolish":
            return 0
        if kind == "up":
            return game.upgrade_cost(room["id"])
        cost = game.expand_cost(room["id"], "w")  # 奥へ広げる（deep）も、いまは横に広げる
        if cost is None and _can_grow(room):  # となりがふさがっている: 空いている所へ動かしてから広げる
            if _wider_spot(game, room) is None:
                return None if room["floor"] else game.extend_cost()  # 空きがなければ、まず増築
            return game.move_cost(room["id"]) + const.MOVE_COST_MIN
        return cost
    if kind == "need":
        if action[1] in game.kinds:
            return None
        if game.find_space(action[1]) is None:
            return game.extend_cost()
        return game.build_cost(action[1])
    if kind == "style":  # こだわり: (style, 部屋の種類, 選び方, 選ぶもの)
        room = first_room(game, action[1])
        if room is None or game.style(room["id"]).get(action[2]) == action[3] or not game.style_allowed(action[2], action[3]):
            return None
        return game.style_cost(room["id"], action[2], action[3])
    if kind == "theme":
        return game.theme_cost(action[1])
    if kind == "facade":
        return game.facade_cost(action[1])
    if kind == "item":
        return game.item_cost(action[1])
    if kind == "decor":
        spot = next(((x, sd) for sd in ("up", "down") for x in range(game.width) if game.can_decorate(0, x, sd)), None)
        return None if spot is None else const.DECOR[action[1]]["cost"]
    if kind == "hire" and (game.staff[action[1]] or not game.candidates[action[1]]):
        return None  # 応募者がいなければ飛ばす（いつまでも待たない）
    if kind == "train":
        return game.train_cost(action[1])
    if kind == "floor":
        return None if game.has_2f else const.SECOND_FLOOR_COST
    if kind == "stove":
        room = first_room(game, action[1])
        if room is None or room["stove"] == action[2]:
            return None
        return game.stove_cost(room["id"], action[2])
    if kind == "temp":
        return None if first_room(game, action[1]) is None else 0
    if kind == "order":  # もう置いてある・棚がいっぱい: とばす
        full = sum(game.shelf.values()) >= game.shelf_slots() > 0
        return None if game.shelf[action[1]] or full else 0
    if kind == "sameshi":  # サ飯を開発: (sameshi, 主役, 味)。調理のレベルが足りるまで待つ
        if game.sameshi or "restaurant" not in game.kinds:
            return None
        return game.sameshi_cost()
    return 0


def do(game, action):
    if action[0] == "need":
        action = ("build", action[1])
    kind = action[0]
    if kind == "build":
        w, d = _size(action)
        floor = action[4] if len(action) > 4 else 0
        spot = game.find_space(action[1], floor, w, d)
        if spot is None:  # 増築して、次の機会に建てる
            game.extend()
            return False
        return spot is not None and game.build(action[1], floor, spot[0], spot[1], w, d) is not None
    if kind in ("wide", "deep", "up", "demolish"):
        room_id = first_room(game, action[1])["id"]
        if kind == "up":
            return game.upgrade(room_id)
        if kind == "demolish":
            return game.demolish(room_id)
        if game.expand_cost(room_id, "w") is None:  # となりがふさがっている: 空きへ動かしてから広げる
            spot = _wider_spot(game, game.room(room_id))
            if spot is None:
                game.extend()
                return False
            if not game.move_room(room_id, spot[0], spot[1]):
                return False
        return game.expand(room_id, "w")
    if kind == "loyly":
        game.loyly = action[1]
        return True
    if kind == "style":
        return game.set_style(first_room(game, action[1])["id"], action[2], action[3])
    if kind == "theme":
        return game.set_theme(action[1])
    if kind == "facade":
        return game.set_facade(action[1])
    if kind == "item":
        return game.buy_item(action[1])
    if kind == "decor":  # 右はしの空いた列から置く（建てる場所をなるべくふさがない）
        spot = next(((x, sd) for sd in ("up", "down") for x in reversed(range(game.width)) if game.can_decorate(0, x, sd)), None)
        return spot is not None and game.add_decor(action[1], 0, spot[0], spot[1])
    if kind == "policy":
        game.policy = action[1]
        return True
    if kind == "hours":
        game.hours = action[1]
        return True
    if kind == "rule":
        game.rules[action[1]] = action[2]
        return True
    if kind == "stove":
        return game.set_stove(first_room(game, action[1])["id"], action[2])
    if kind == "temp":
        room = first_room(game, action[1])
        while room["temp"] != action[2] and game.change_room_temp(room["id"], 1 if action[2] > room["temp"] else -1):
            pass
        return True
    if kind == "water":
        while game.water_temp != action[1]:
            game.change("water_temp", 1 if action[1] > game.water_temp else -1)
        return True
    if kind == "order":  # 棚に置く（在庫を持っていたころは、仕入れ）
        return game.set_shelf(action[1], True)
    if kind == "sameshi":
        return game.develop_sameshi(0, action[1], action[2])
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
if ("hire", "clean") in plan:  # 序盤の小さな目標（小物・こだわり・飾り）: 清掃をやとったら、安いものを 1 つずつ
    _i = plan.index(("hire", "clean")) + 1
    plan[_i:_i] = [("item", "mat"), ("style", "sauna", "aroma", "birch"), ("decor", "plant")]
game = Game(seed, os.environ.get("STAGE", "tokyo"))  # ステージは環境変数 STAGE（tokyo / city / mountain）
# 環境変数 LOOKS（styles,look,moves をカンマで）: こだわりを選ぶ操作を、計画の 8 手目のあとに足す（効き目を測る）
_STAGE_LOOK = {"tokyo": ("industrial", "glass"), "city": ("retro", "sento"), "mountain": ("cabin", "lattice")}
EXTRA = {
    "styles": [("style", "sauna", "wood", "hinoki"), ("style", "water", "depth", "deep"),
               ("style", "rest", "chair", "infinity"), ("style", "loyly", "aroma", "birch"),
               ("style", "loyly", "light", "dim"), ("style", "water", "source", "well"),
               ("style", "water", "flow", "kakenagashi"), ("style", "rest", "view", "garden"),
               ("style", "loyly", "wood", "kelo")],
    "look": [("theme", _STAGE_LOOK[game.location][0]), ("facade", _STAGE_LOOK[game.location][1]),
             ("decor", "lantern"), ("decor", "jar"), ("decor", "plant"), ("decor", "bench")],
    "moves": [("style", "loyly", "ladle", "heavy"), ("style", "loyly", "move", "fan")],
}
if os.environ.get("SAMESHI") and ("hire", "cook") in plan:  # 環境変数 SAMESHI（主役,味）: 調理を育ててサ飯を開発する
    _i = plan.index(("hire", "cook")) + 1
    plan[_i:_i] = [("train", "cook"), ("sameshi", *os.environ["SAMESHI"].split(","))]
for _name in filter(None, os.environ.get("LOOKS", "").split(",")):
    plan[8:8] = EXTRA[_name]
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
        if tick % 300 == 0 and plan is not None and len(sys.argv) > 3 and sys.argv[3] != "idle":
            for room in list(game.rooms):  # 傷みが 40% を超えた部屋は直す
                cost = game.repair_cost(room["id"])
                if room["wear"] > 40 and cost is not None and game.funds >= cost + RESERVE:
                    game.repair(room["id"])
        if plan is not None and tick % 30 == 0 and "shop" in game.kinds:  # 売店があれば、棚に入るだけ置く
            for item in ("drink", "hat", "towel", "tshirt"):
                if not game.shelf[item]:
                    game.set_shelf(item, True)
        if plan and tick % 30 == 0 and plan[0][0] in ("build", "need") and not game.is_unlocked(plan[0][1]):
            plan.append(plan.pop(0))  # 評判でまだ解放していない: あとまわし
        elif plan and tick % 30 == 0 and plan[0][0] == "order" and not game.shelf_slots():
            plan.append(plan.pop(0))  # 売店がまだない: あとまわし
        elif plan and tick % 30 == 0:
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
for d in game.sameshi:
    print("サ飯:", d["main"], d["taste"], d["extra"], "売れた数", d["sold"], "先月", d["last"], "客層ごと", d["orders"])
if game.ending:
    print("エンディング:", game.ending)
