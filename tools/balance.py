#!/usr/bin/env python3
"""店を自動で回し、季節ごとの数字を出す（バランス確認用）。

使い方: [STAGE=ステージ] python3 tools/balance.py [年数] [乱数の種] [遊び方]
        python3 tools/balance.py matrix [年数] [種の数] [残す.json]   ステージ × 遊び方 × 種 をまとめて回して表にする
        python3 tools/balance.py compare 前.json 後.json               2 つの結果を並べて、点と利益の差を見る
        python3 tools/balance.py guests 結果.json [前.json]            最後の年の客層（種類・サウナ歴・新規とリピーター）を並べる
環境変数: LANDMARK（0 で名物設備を買わない）、GOODS（same / high / low / manual）、ADS（1 / always / 0）、SIGN（1 / 0。マナー掲示）、LAYOUT（near。動線を直す）で、毎月のくせを変えられる（habits を見る）
遊び方:
  idle  何も操作しない（既定）
  play  お金が貯まるたびに、決まった順で雇う・増設する・建てる（サウナ中心の店）
  sento お風呂中心の店を同じように育てる
  pro   新しい手を全部使う上手な遊び方（ガチ勢向け・黙浴・薪ストーブ・部屋ごとの温度・冷たい水風呂・グッズ）
  mix   お風呂とサウナを両方そろえる上手な遊び方（地方都市向け）
  cold  pro の水風呂を 1 けた（8℃）にする / single  pro の水風呂は 16℃ のまま、シングル水風呂を足す
  steam play にスチームサウナと塩サウナを足す（熱い店に、ビギナーの入れる部屋を作る）
  mild  play のサウナを 84℃、水風呂を 18℃ にする（ビギナー向け）/ begin  80℃・19℃ でロウリュなし（もっとビギナー向け）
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
#   hours 番号（営業時間）/ rule 名前 オンか（マナーのルール）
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
            ("rule", "silent", True), ("hire", "front"), ("build", "tent"), ("train", "aufguss"),
            ("loyly", 3),
            ("deep", "loyly"), ("up", "loyly"),
            ("up", "rest"), ("up", "water"), ("water", 11), ("train", "clean"), ("wide", "loyly"), ("up", "loyly"),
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
    found = next((r for r in reversed(game.rooms) if r["kind"] == kind), None)
    if found is None and kind == "rest":  # 都心は開業時が内気浴（外気浴は屋上）
        found = next((r for r in reversed(game.rooms) if r["kind"] == "indoor_rest"), None)
    return found


def fit_stage(game, plan):
    """計画をステージの形に合わせる。ビルの中の店（都心）: 1 階の外気浴は内気浴に、2 階と決めた屋内の部屋は 1 階に。"""
    if not game.stage.get("rooftop"):
        return plan
    out = []
    for step in plan:
        if step[0] in ("build", "need") and fa.zone(step[1]) not in ("front", "gate"):
            floor = step[4] if len(step) > 4 else 0
            if fa.zone(step[1]) == "open" and floor == 0 and step[1] == "rest":
                step = (step[0], "indoor_rest") + tuple(step[2:4])
            elif fa.zone(step[1]) != "open" and floor > 0:
                step = tuple(step[:4])
        out.append(step)
        if step == ("floor",) and not any(s[:2] == ("build", "rest") and len(s) > 4 for s in plan):
            out.append(("build", "rest", 4, 3, 1))  # 屋上を買ったら、外気浴を置く
    return out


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


def _place(game, action):
    """建てる場所 (階, (x, y))。階を決めていない予定は、1 階がいっぱいなら 2 階も探す。なければ None。"""
    w, d = _size(action)
    floors = (action[4],) if len(action) > 4 else ((0, 1) if game.has_2f else (0,))
    for floor in floors:
        spot = game.find_space(action[1], floor, w, d)
        if spot is not None:
            return floor, spot
    return None


def _wait_for_2f(game, plan):
    """1 階にもう置けず、増築もできない。2 階を買う予定がこの先にあるなら、そのあとに回す。"""
    step = plan[0]
    if step[0] not in ("build", "need") or len(step) > 4 or game.has_2f or ("floor",) not in plan:
        return False
    if step[0] == "need" and step[1] in game.kinds:
        return False
    if not game.buildable(step[1]) or _place(game, ("build",) + tuple(step[1:])) is not None or game.extend_cost() is not None:
        return False
    step = plan.pop(0)
    plan.insert(plan.index(("floor",)) + 1, step)
    return True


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
        if _place(game, action) is None:  # 空きがなければ、まず増築（できなければあきらめる）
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
        if _place(game, ("build", action[1])) is None:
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
    if kind == "order":
        return game.order_cost(action[1])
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
        place = _place(game, action)
        if place is None:  # 増築して、次の機会に建てる
            game.extend()
            return False
        floor, spot = place
        return game.build(action[1], floor, spot[0], spot[1], w, d) is not None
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
    if kind == "order":
        return game.order(action[1])
    if kind == "sameshi":
        return game.develop_sameshi(0, action[1], action[2])
    if kind == "train":
        ok = game.train(action[1])
        staff = game.staff[action[1]]
        while ok and staff["wage"] < staff["ask"]:  # 研修で上がった希望に給料を合わせる
            game.change_wage(action[1], 1)
        return ok
    return {"hire": lambda: game.hire(action[1]), "floor": game.buy_second_floor}[kind]()


STAGES = ("tokyo", "city", "mountain")
STYLES = ("play", "sento", "pro", "mix", "cold", "single", "mild", "begin", "steam", "bsteam")


def _swap(plan, old, new):
    return [new if step == old else step for step in plan]


# 客層の変わり方を見るためのシナリオ（上の遊び方の、水風呂とサウナの温度だけを変えたもの）
PLANS["cold"] = _swap(_swap(PLANS["pro"], ("water", 14), ("water", 11)), ("water", 11), ("water", 8))  # ガチ勢向け: 水風呂を 1 けたに
PLANS["cold"][1] = ("water", 11)  # はじめは 11℃、育ってから 8℃
PLANS["single"] = _swap(_swap(PLANS["pro"], ("water", 14), ("water", 16)), ("water", 11), ("build", "single"))  # 水風呂は 16℃ のまま、シングルを足す
PLANS["begin"] = [("temp", "sauna", 80), ("water", 19)] + [x for x in PLANS["play"] if "loyly" not in x and "aufguss" not in x]  # もっとビギナー向け: ロウリュなし
PLANS["mild"] = [("temp", "sauna", 84), ("water", 18)] + PLANS["play"]  # ビギナー向け: ぬるめのサウナと水風呂
# play にスチームと塩サウナを足す（ビギナーの受け皿）。1 階は売店までで埋まるので、2 階を作ってから置く
_i = PLANS["play"].index(("build", "loyly", 6, 3, 1)) + 1
PLANS["steam"] = PLANS["play"][:_i] + [("build", "steam", 4, 3, 1), ("build", "salt", 4, 3, 1)] + PLANS["play"][_i:]
# ロウリュのないビギナー向けの店に、スチームと塩サウナを足す（熱くないサウナだけで、どこまで行けるか）
_i = PLANS["begin"].index(("deep", "rest")) + 1
PLANS["bsteam"] = PLANS["begin"][:_i] + [("build", "steam")] + PLANS["begin"][_i:] + [("build", "salt", 4, 3, 1)]
_STAGE_LOOK = {"tokyo": ("industrial", "glass"), "city": ("retro", "sento"), "mountain": ("cabin", "lattice")}


def habits(style, env):
    """自動の遊び方のくせ（毎月くり返すこと）。環境変数で変えて、効き目を測れる。

    GOODS: グッズの仕入れ。same / high / low は毎月の発注（需要どおり・1.2 倍・8 割）、manual は切れたらふつうの量を仕入れる。
           なにも書かなければ same（idle はなにもしない）
    ADS:   宣伝。1 なら、お金にゆとりがあって店が混んでいない月に、いちばん効く宣伝を 1 つ出す。
           always なら混んでいても出す。0 なら出さない。なにも書かなければ 1
    TVCM:  1 なら、1 億円の余裕ができるたびにテレビ CM を流す（お金の使い道としての効き目を測る）
    LAYOUT: near なら、毎月、水風呂と外気浴を、動かせる場所のうちサウナ（水風呂）にいちばん近いところへ動かす（動線を考える人）
    """
    if style == "idle":
        return {"goods": None, "ads": "0", "tv": False, "layout": None}
    return {"goods": env.get("GOODS", "same"), "ads": env.get("ADS", "1"), "tv": env.get("TVCM") == "1",
            "layout": env.get("LAYOUT")}


def tidy_layout(game):
    """動線を直す: 水風呂をサウナ・お風呂の近くへ、外気浴を水風呂の近くへ動かす（同じ階の中で。1 回に 1 部屋）。

    いまの距離が const.FLOW_FREE マスを超えていて、2 マス以上近づける場所があるときだけ動かす。動かしたら True。
    """
    group = lambda r: fa.FACILITIES[r["kind"]]["group"]  # noqa: E731
    door = lambda r, x=None: (r["x"] if x is None else x) + r["w"] / 2  # noqa: E731
    for mine, wanted in (("water", ("warm",)), ("rest", ("water",))):
        for room in [r for r in game.rooms if group(r) == mine]:
            anchors = [door(r) for r in game.rooms if r["floor"] == room["floor"] and group(r) in wanted]
            if not anchors and any(group(r) in wanted for r in game.rooms):
                anchors = [game.width - 0.5]  # 相手は別の階: 階段（右はし）のそばへ
            if not anchors:
                continue
            far = lambda x=None: min(abs(door(room, x) - a) for a in anchors)  # noqa: E731
            spots = [(far(x), x, sd) for sd in ("up", "down") for x in range(game.width)
                     if game.can_move(room["id"], x, sd)]
            cost = game.move_cost(room["id"])
            if not spots or cost is None or far() <= const.FLOW_FREE or game.funds < cost + RESERVE:
                continue
            best = min(spots)
            if best[0] + 2 <= far() and game.move_room(room["id"], best[1], best[2]):
                return True
    return False


def keep_goods(game, mode):
    """売店があれば、グッズを切らさないようにする。"""
    if mode is None or "shop" not in game.kinds:
        return
    for item in ("sticker", "hat", "towel", "tshirt"):
        if mode == "manual":
            cost = game.order_cost(item)
            if game.stock[item] < 5 and cost is not None and game.funds >= cost + RESERVE:
                game.order(item)
        elif game.goods_auto[item] != mode and game.funds >= RESERVE:
            game.set_goods_auto(item, mode)


def run_best_ad(game):
    """お金にゆとりがあれば、いちばん効く宣伝を 1 つ出す（値段のわりに来店がふえるもの）。出した宣伝の名前を返す。"""
    best = None
    for key in ("flyer", "magazine", "sns"):
        if key in game.ads or game.funds < RESERVE + 4 * game.ad_cost(key):
            continue
        effect = game.ad_effect(key)
        if effect >= 3 and (best is None or effect / game.ad_cost(key) > best[0]):
            best = (effect / game.ad_cost(key), key)
    if best and game.run_ad(best[1]):
        return best[1]
    return None


def buy_landmark(game):
    """名物設備（7-187）: ★4.0 で解放されたら、増築を最後まで済ませて、お金が貯まりしだい建てる。したこと (名前, 費用) か None。

    環境変数 LANDMARK=0 で買わない（名物設備の効き目を、前とあとで比べるとき）。
    """
    kind = next((k for k in fa.FACILITIES if fa.landmark(k) == game.location), None)
    if kind is None or kind in game.kinds or not game.buildable(kind):
        return None
    cost = game.extend_cost()
    if fa.zone(kind) == "hall" and cost is not None:  # 右どなりに建て増すには、増築を最後まで
        return ("extend", cost) if game.funds >= cost + RESERVE and game.extend() else None
    cost = fa.build_cost(kind, *fa.default_size(kind))
    if game.funds < cost + RESERVE:
        return None
    spot = (game.width, "hall") if fa.zone(kind) == "hall" else game.find_space(kind)
    if spot and game.build(kind, 0, *spot):
        return f"build {kind}", cost
    return None


def simulate(years, seed, style="idle", stage="tokyo", tuned=False, env=None, out=print):
    """店を years 年ぶん自動で回す。季節ごとの数字を out で出し、まとめを辞書で返す。"""
    env = os.environ if env is None else env
    plan = list(PLANS[style])
    gave_up = []
    guest_years = []  # 年ごとの客層の数字 {キー: [組の数, ★の合計, また来たいと思った組の数]}
    if ("hire", "clean") in plan:  # 序盤の小さな目標（小物・こだわり・飾り）: 清掃をやとったら、安いものを 1 つずつ
        _i = plan.index(("hire", "clean")) + 1
        plan[_i:_i] = [("item", "mat"), ("style", "sauna", "aroma", "birch"), ("decor", "plant")]
    if env.get("SIGN") in ("0", "1"):  # 環境変数 SIGN: マナー掲示を、どの遊び方でも 貼らない（0）/ はじめから貼る（1）
        plan = [step for step in plan if step != ("rule", "sign", True)]
        if env["SIGN"] == "1" and style != "idle":
            plan.insert(0, ("rule", "sign", True))
    game = Game(seed, stage)
    plan = fit_stage(game, plan)
    # 環境変数 LOOKS（styles,look,moves をカンマで）: こだわりを選ぶ操作を、計画の 8 手目のあとに足す（効き目を測る）
    extra = {
        "styles": [("style", "sauna", "wood", "hinoki"), ("style", "water", "depth", "deep"),
                   ("style", "rest", "chair", "infinity"), ("style", "loyly", "aroma", "birch"),
                   ("style", "loyly", "light", "dim"), ("style", "water", "source", "well"),
                   ("style", "water", "flow", "kakenagashi"), ("style", "rest", "view", "garden"),
                   ("style", "loyly", "wood", "kelo")],
        "look": [("theme", _STAGE_LOOK[game.location][0]), ("facade", _STAGE_LOOK[game.location][1]),
                 ("decor", "lantern"), ("decor", "jar"), ("decor", "plant"), ("decor", "bench")],
        "moves": [("style", "loyly", "ladle", "heavy"), ("style", "loyly", "move", "fan")],
    }
    if env.get("SAMESHI") and ("hire", "cook") in plan:  # 環境変数 SAMESHI（主役,味）: 調理を育ててサ飯を開発する
        _i = plan.index(("hire", "cook")) + 1
        plan[_i:_i] = [("train", "cook"), ("sameshi", *env["SAMESHI"].split(","))]
    for _name in filter(None, env.get("LOOKS", "").split(",")):
        plan[8:8] = extra[_name]
    if tuned:  # 温度を「ガチ勢向け」に寄せる
        game.sauna_temp, game.water_temp = 96, 13
    habit = habits(style, env)
    season_ticks = const.TICKS_PER_MONTH * const.MONTHS_PER_SEASON
    # 月ごとに足していく数（まとめ用）
    total = dict(profit=0, shop=0, goods_cost=0, ads_cost=0, missed=0, guests=0, repeat=0, months=0)
    month = game.month

    out("年 季節      資金  利益/季  来店(サウナー/風呂好き/家族/仕事帰り)  ★評価 順位 平均客数 あきらめ/人  この季節にしたこと")
    for _ in range(years * 4):
        label = f"{game.year} {text_ja.SEASONS[game.season]}"
        funds0, guests_sum, done = game.funds, 0, []
        game.stats = dict.fromkeys(game.stats, 0)
        spent = 0
        if style != "idle":
            # 入浴料は、いちばん多い客層が納得する額の少し下に合わせる
            demand = game.demand()
            main = max(demand, key=demand.get)
            target = round(game.fair_price(main) * 0.95 / 100) * 100
            while game.price != target and const.PRICE_RANGE[0] < target < const.PRICE_RANGE[1]:
                game.change("price", 1 if target > game.price else -1)
        for tick in range(season_ticks):
            game.step()
            guests_sum += game.guests
            if game.month != month:  # 月が変わった: 先月の数を足し、毎月のくせを行う
                month, last = game.month, game.history[-1]
                total["profit"] += last["profit"]
                total["shop"] += last["sales"].get("shop", 0)
                total["goods_cost"] += last["costs"].get("goods", 0)
                total["ads_cost"] += last["costs"].get("ads", 0)
                total["missed"] += game.goods_missed_last
                total["guests"] += last["guests"]
                total["repeat"] += game.guest_stats_last["repeat"][0] * const.GROUP
                year = total["months"] // 12
                while len(guest_years) <= year:
                    guest_years.append(Game._new_guest_stats())
                for key, entry in game.guest_stats_last.items():  # 客層の数字を、年ごとに足していく
                    for i, n in enumerate(entry):
                        guest_years[year][key][i] += n
                total["months"] += 1
                if habit["layout"] == "near" and tidy_layout(game):
                    done.append("move")
                if style != "idle" and env.get("LANDMARK") != "0":
                    got = buy_landmark(game)
                    if got:
                        spent += got[1]
                        done.append(got[0])
                if habit["tv"] and "tv_cm" not in game.ads and game.funds >= game.ad_cost("tv_cm") + 10 * RESERVE:
                    if game.run_ad("tv_cm"):
                        done.append("ad tv_cm")
                if habit["ads"] == "always" or (habit["ads"] == "1" and not game.is_crowded()):
                    ad = run_best_ad(game)
                    if ad:
                        done.append(f"ad {ad}")
            if tick % 300 == 0 and style != "idle":
                for room in list(game.rooms):  # 傷みが 40% を超えた部屋は直す
                    cost = game.repair_cost(room["id"])
                    if room["wear"] > 40 and cost is not None and game.funds >= cost + RESERVE:
                        game.repair(room["id"])
            if tick % 30 == 0:
                keep_goods(game, habit["goods"])
            if plan and tick % 30 == 0 and plan[0][0] in ("build", "need") and not game.is_unlocked(plan[0][1]):
                plan.append(plan.pop(0))  # 評判でまだ解放していない: あとまわし
            elif plan and tick % 30 == 0 and plan[0][0] == "order" and (habit["goods"] != "manual" or "shop" not in game.kinds):
                if "shop" in game.kinds:
                    plan.pop(0)  # 毎月の発注にまかせる
                else:
                    plan.append(plan.pop(0))  # 売店がまだない: あとまわし
            elif plan and tick % 30 == 0 and _wait_for_2f(game, plan):
                pass
            elif plan and tick % 30 == 0:
                cost = cost_of(game, plan[0])
                if cost is None:
                    step = plan.pop(0)
                    if step[0] == "build" and game.buildable(step[1]) and (len(step) < 5 or game.has_2f):
                        gave_up.append(" ".join(map(str, step)))  # 置き場所がなくてあきらめた
                elif game.funds >= cost + (RESERVE if cost else 0) and do(game, plan[0]):
                    spent += cost
                    done.append(" ".join(map(str, plan.pop(0))))
        s = game.stats
        served = max(1, s["served"])
        mix = "/".join(f"{s[t]:>2}" for t in ("sauner", "bather", "family", "worker"))
        out(f"{label:>4} {game.funds:>10,} {game.funds - funds0 + spent:>8,} {s['arrived']:>5} ({mix})"
            f"{game.rating:>12.2f} {game.rank:>4} {guests_sum / season_ticks:>8.1f} {s['skips'] / served:>10.2f}  {', '.join(done)}")
    if gave_up:
        out("場所がなくて建てられなかった:", ", ".join(gave_up))
    out("業態:", text_ja.BUSINESS[game.business], "/ 残りの予定:", len(plan), "/ 借入:", game.loan,
        "/ 入浴料:", game.price, "/ 多い不満:", game.top_complaint())
    for r in game.judgments:
        s = r["scores"]
        out(f"ムシュラン {r['year']}年目: 熱{s['heat']} 冷{s['cold']} 休{s['rest']} 湯{s.get('bath', 0)} 食{s.get('food', 0)} 物{s.get('goods', 0)}"
            f" 接{s.get('hosp', 0)} 楽{s.get('fun', 0)} 場{s['place']} 個性{s['character']}"
            f" = {r['total']}点 ハット{r['hats']} 部門賞{r['awards']} 調査{r['visits']}回")
    for i, stats in enumerate(guest_years):
        out(f"客層 {i + 1}年目: {guest_line(stats)}")
    for d in game.sameshi:
        out("サ飯:", d["main"], d["taste"], d["extra"], "売れた数", d["sold"], "先月", d["last"], "客層ごと", d["orders"])
    repeat = total["repeat"] / total["guests"] if total["guests"] else 0.0
    out(f"グッズ: 売上 {total['shop']:,} / 仕入れ {total['goods_cost']:,} / 売り逃し {total['missed']:,}人 / 残った在庫 {sum(game.stock.values()):,}個")
    out(f"宣伝費: {total['ads_cost']:,} / リピーター: {repeat:.0%} / 客層のかたむき: {game.guest_lean():+.2f} / 利益の合計: {total['profit']:,}")
    if game.ending:
        out("エンディング:", game.ending)
    last = game.judgments[-1] if game.judgments else None
    return dict(stage=stage, style=style, seed=seed, total=last["total"] if last else 0, hats=last["hats"] if last else 0,
                first=game.judgments[0]["total"] if game.judgments else 0, ending=game.ending or "-", funds=game.funds,
                profit=total["profit"], shop=total["shop"], goods_cost=total["goods_cost"], missed=total["missed"],
                ads_cost=total["ads_cost"], repeat=round(repeat, 3), lean=round(game.guest_lean(), 2),
                water=game.water_temp, cold=last["scores"]["cold"] if last else 0,
                goods_pts=[r["scores"].get("goods", 0) for r in game.judgments],
                guests_total=sum(r["report"]["guests"] for r in game.judgments),
                guests=guest_years[-1] if guest_years else Game._new_guest_stats())


_TYPE_MARK = {"sauner": "サ", "bather": "湯", "family": "家", "worker": "仕"}
_SKILL_MARK = ("ビ", "ふ", "ガ")


def _share(stats, keys):
    """[(割合, ★の平均)]。keys の中での割合。"""
    total = sum(stats[k][0] for k in keys) or 1
    return [(stats[k][0] / total, stats[k][1] / stats[k][0] if stats[k][0] else 0.0) for k in keys]


def guest_line(stats):
    """客層の 1 行: 客の種類・サウナ歴（割合と★）・新規とリピーター（割合と、また来たいと思った割合）。"""
    types = " ".join(f"{_TYPE_MARK.get(k, k)}{p:.0%}(★{s:.1f})" for k, (p, s) in zip(const.CUSTOMER, _share(stats, list(const.CUSTOMER))))
    keys = [f"skill{i}" for i in range(len(_SKILL_MARK))]
    skills = " ".join(f"{m}{p:.0%}(★{s:.1f})" for m, (p, s) in zip(_SKILL_MARK, _share(stats, keys)))
    visits = " ".join(f"{name}{p:.0%}(また来たい{stats[k][2] / stats[k][0] if stats[k][0] else 0:.0%})"
                      for name, k, (p, _) in zip(("新規", "リピ"), ("new", "repeat"), _share(stats, ["new", "repeat"])))
    return f"{types} | {skills} | {visits}"


def guests_table(rows, base=None):
    """(ステージ, 遊び方) ごとの、最後の年の客層。base（前の結果）を渡すと、その下に前の行もならべる。"""
    def merged(group):
        out = Game._new_guest_stats()
        for r in group:
            for key, entry in r.get("guests", {}).items():
                for i, n in enumerate(entry):
                    out[key][i] += n
        return out
    for stage in STAGES:
        for style in STYLES:
            for name, data in (("", rows), ("前", base)):
                group = [r for r in data or () if r["stage"] == stage and r["style"] == style]
                if not group:
                    continue
                n = len(group)
                print(f"{stage:<8} {style:<5} {name or '  '} 水{sum(r.get('water', 0) for r in group) / n:>4.1f}℃ "
                      f"冷{sum(r.get('cold', 0) for r in group) / n:>4.1f}点 かたむき{sum(r['lean'] for r in group) / n:+.2f} | {guest_line(merged(group))}")


def _job(args):
    return simulate(*args, out=lambda *a, **k: None)


def matrix(years, seeds, path=None):
    """ステージ × 遊び方 × 乱数の種 をまとめて回し、表にする。path を渡すと、結果を JSON で残す（compare で比べる）。"""
    import json
    from multiprocessing import Pool
    jobs = [(years, seed, style, stage) for stage in STAGES for style in STYLES for seed in range(1, seeds + 1)]
    with Pool() as pool:
        rows = pool.map(_job, jobs)
    if path:
        Path(path).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print_table(summarize(rows))
    return rows


def summarize(rows):
    """(ステージ, 遊び方) ごとに、種をまたいでならす。"""
    out = {}
    for stage in STAGES:
        for style in STYLES:
            group = [r for r in rows if r["stage"] == stage and r["style"] == style]
            if not group:
                continue
            n = len(group)
            totals = [r["total"] for r in group]
            endings = {}
            for r in group:
                endings[r["ending"]] = endings.get(r["ending"], 0) + 1
            out[stage, style] = dict(
                n=n, total=sum(totals) / n, low=min(totals), high=max(totals), first=sum(r["first"] for r in group) / n,
                hats=sum(r["hats"] for r in group) / n, profit=sum(r["profit"] for r in group) / n,
                shop=sum(r["shop"] - r["goods_cost"] for r in group) / n, missed=sum(r["missed"] for r in group) / n,
                repeat=sum(r["repeat"] for r in group) / n, lean=sum(r["lean"] for r in group) / n,
                endings=" ".join(f"{k}{v}" for k, v in sorted(endings.items())))
    return out


def print_table(summary, base=None):
    """まとめの表。base（前の結果のまとめ）を渡すと、点と利益の差もならべる。"""
    head = "ステージ 遊び方   最後の点(最小-最大)  1年目 ハット  利益(万)  グッズの粗利(万) 売り逃し リピーター かたむき  結末"
    print(head)
    for (stage, style), v in summary.items():
        line = (f"{stage:<8} {style:<6} {v['total']:>6.1f} ({v['low']:>2}-{v['high']:>2})    {v['first']:>5.1f} {v['hats']:>5.1f}"
                f" {v['profit'] / 10_000:>9,.0f} {v['shop'] / 10_000:>12,.0f} {v['missed']:>10,.0f} {v['repeat']:>8.0%} {v['lean']:>+8.2f}  {v['endings']}")
        b = base.get((stage, style)) if base else None
        if b:
            line += f"   ← 前: {b['total']:.1f}点 ({v['total'] - b['total']:+.1f}) 利益 {b['profit'] / 10_000:,.0f}万 {b['endings']}"
        print(line)


def main(argv):
    import json
    if argv[1:2] == ["matrix"]:  # matrix [年数] [種の数] [残すファイル]
        matrix(int(argv[2]) if len(argv) > 2 else 5, int(argv[3]) if len(argv) > 3 else 3, argv[4] if len(argv) > 4 else None)
        return
    if argv[1:2] == ["guests"]:  # guests 結果.json [前.json]: 最後の年の客層をならべる
        import json
        rows = [json.loads(Path(p).read_text(encoding="utf-8")) for p in argv[2:4]]
        return guests_table(rows[0], rows[1] if len(rows) > 1 else None)
    if argv[1:2] == ["compare"]:  # compare 前.json 後.json
        before, after = (json.loads(Path(p).read_text(encoding="utf-8")) for p in argv[2:4])
        print_table(summarize(after), summarize(before))
        return
    years = int(argv[1]) if len(argv) > 1 else 2
    seed = int(argv[2]) if len(argv) > 2 else 1
    style = argv[3] if len(argv) > 3 else "idle"
    simulate(years, seed, style, os.environ.get("STAGE", "tokyo"), tuned=len(argv) > 4)


if __name__ == "__main__":
    main(sys.argv)
