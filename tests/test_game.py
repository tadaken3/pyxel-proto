import pytest
import json

import const
from sim.game import Game
from sim import location as loc


# テスト用のステージ "lab": 山あいの条件に、どのステージにも寄らない基本の間取り（const.START_ROOMS・幅 12）。
# 仕組みのテストが、ステージごとの間取りや難しさの調整に引きずられないようにする
from sim import rivals as _rivals
loc.STAGES.setdefault("lab", dict(loc.STAGES["mountain"], rooms=const.START_ROOMS, start=const.START_WIDTH, spots=(),
                                  theme="standard", season=(0.75, 1.2, 1.3, 1.15), applicant=0.55))
_rivals.RIVALS.setdefault("lab", _rivals.RIVALS["mountain"])
import text_ja as _t
_t.LOCATIONS.setdefault("lab", _t.LOCATIONS["mountain"])


def G(seed=None, stage="lab"):
    """テストでは "lab"（山あいの条件・基本の間取り）で動かす。"""
    return Game(seed, stage)
from sim import economy as eco

MONTH = const.TICKS_PER_MONTH


def run(game, ticks):
    for _ in range(ticks):
        game.step()


def test_starts_in_year1_spring_with_movie_values():
    g = G(1)
    assert (g.year, g.season, g.funds, g.rating) == (1, 0, const.START_FUNDS, 2.5)
    assert g.kinds == ["reception", "locker", "sauna", "water", "rest"]
    assert all(r["floor"] == 0 for r in g.rooms) and not g.has_2f and g.rank == 100


def test_month_and_season_advance():
    g = G(1)
    changed = [g.step() for _ in range(MONTH)]
    assert changed.count(True) == 1 and changed[-1]
    assert (g.month, g.season) == (1, 0)
    run(g, MONTH * 2)
    assert (g.month, g.season) == (3, 1)  # 3 か月で夏
    run(g, MONTH * 9)
    assert (g.year, g.season) == (2, 0)


def test_customers_pay_and_funds_grow():
    g = G(1, "tokyo")                          # 最初のステージは通りすがりが多く、すぐ黒字になる
    run(g, MONTH * 3)
    sales = sum(m["sales_total"] for m in g.history) + sum(g.sales.values())
    costs = sum(sum(m["costs"].values()) for m in g.history)
    assert sales > 0 and sales % (g.price * const.GROUP) == 0  # 開業時の収入は入浴料だけ
    assert g.funds == const.START_FUNDS + sales - costs
    assert g.funds > const.START_FUNDS                    # 何もしなくても最初は黒字
    assert g.stats["served"] > 0 and len(g.reviews) > 0
    assert 1 <= g.rating <= 5


def test_capacity_is_never_exceeded_and_spots_match_customers():
    g = G(2)
    for _ in range(MONTH * 6):
        g.step()
        for fac in g.world.facilities:
            holders = [o for o in fac.occupants if o is not None]
            assert len(holders) == len(set(map(id, holders))) <= fac.capacity
            for o in holders:
                assert o.facility is fac and o in g.customers
            for waiting in fac.queue:
                assert waiting.state == "wait" and waiting.facility is fac
        assert g.guests <= const.MAX_GUESTS


def test_everyone_eventually_leaves():
    g = G(3)
    run(g, MONTH * 3)
    assert g.guests > 0
    g.inspections, g.inspector_tick = [], -1
    const_rate, const.ARRIVAL_PER_TICK = const.ARRIVAL_PER_TICK, 0  # 新しい客を止める
    try:
        run(g, MONTH * 4)
    finally:
        const.ARRIVAL_PER_TICK = const_rate
    assert g.guests == 0
    assert all(f.used == 0 and not f.queue for f in g.world.facilities)
    assert g.stats["served"] == g.stats["arrived"]


def test_same_seed_gives_same_result():
    a, b = G(42), G(42)
    run(a, MONTH * 2)
    run(b, MONTH * 2)
    assert a.to_dict() == b.to_dict() and a.stats == b.stats


def test_higher_price_brings_fewer_customers():
    cheap, dear = G(5), G(5)
    dear.price = 4_000
    assert dear.arrival_rate() < cheap.arrival_rate()


def test_save_roundtrip_and_rejects_bad_data():
    g = G(1)
    run(g, MONTH + 7)
    g2 = Game.from_dict(g.to_dict())
    assert g2.to_dict() == g.to_dict()
    assert g2.guests == 0  # 店内の客は保存しない
    assert Game.from_dict(None) is None
    assert Game.from_dict({"version": 999}) is None
    for i, key, value in ((0, "kind", "no_such_facility"), (1, "level", 9), (3, "kind", "sauna"),
                          (1, "x", 2), (0, "w", 99), (0, "y", 1), (2, "floor", 1)):
        bad = json.loads(json.dumps(g.to_dict()))
        bad["rooms"][i][key] = value         # 知らない施設・グレード超え・受付なし・重なり・はみ出し・宙に浮く・ない階
        assert Game.from_dict(bad) is None, (key, value)


# --- M3: 建設・増設・とりこわし・客層・業態 ----------------------------
from sim import business as biz  # noqa: E402
from sim import facilities as fa  # noqa: E402


RECEPTION, LOCKER, SAUNA, WATER, REST = 1, 2, 3, 4, 5  # 開業時の部屋の id


def rich(seed=1, stage="lab"):
    """お金持ちで、建物もステージの幅いっぱいまで増築した店。"""
    g = G(seed, stage)
    g.funds = 10_000_000_000
    while g.extend():
        pass
    return g


def energy_cost(g):
    """電気代 ＋ ガス・薪代（むかしの「光熱費」）。"""
    costs = eco.monthly_costs(g)
    return costs["electric"] + costs["gas"]


def add(g, kind, floor=0, side=None, w=None, d=None):
    """空いている場所に建てて、部屋の id を返す。"""
    spot = g.find_space(kind, floor, w, d, side)
    while spot is None and g.extend_cost() is not None:  # 空きがなければ増築する
        g.funds += g.extend_cost()
        g.extend()
        spot = g.find_space(kind, floor, w, d, side)
    assert spot is not None, kind
    room_id = g.build(kind, floor, spot[0], spot[1], w, d)
    assert room_id is not None, kind
    return room_id


def test_build_costs_money_and_needs_funds_and_empty_space():
    g = G(1)
    assert g.build("loyly", 0, 12, "up") is None     # 資金不足
    g.funds = 30_000_000
    assert g.build("loyly", 0, 9, "up") is None      # サウナ室・水風呂と重なる
    assert g.build("reception", 0, 12, "up") is None   # 建設メニューにないもの
    assert g.build("locker", 0, 12, "full") is None    # 更衣室も 1 つだけ
    assert g.build("loyly", 0, 13, "up") is None     # 建物からはみ出す（開業時の幅は 15 マス）
    assert g.build("loyly", 0, 12, "up", 4, 2) is None  # 奥行きは決まっている（廊下から壁まで）
    g.funds = 30_000_000
    room_id = g.build("loyly", 0, 12, "up")
    assert room_id and g.funds == 30_000_000 - fa.FACILITIES["loyly"]["cost"]
    room = g.room(room_id)
    assert (room["kind"], room["level"], room["w"], room["d"]) == ("loyly", 1, 3, const.ROOM_D)
    assert room["y"] + room["d"] == const.ZONES["up"][1]  # 廊下に面している
    assert g.world.by_id[room_id].kind == "loyly"


def test_rooms_go_in_their_zone():
    """入口 → ロビー → 更衣室 → 浴場。浴場の奥の列は屋内、手前の列は屋外。"""
    g = G(1)
    g.funds = 10 ** 9
    g.unlocked = list(const.UNLOCK_RATING)
    left, right = g.gate
    locker = g.room(LOCKER)
    assert (left, right) == (4, 6) and (locker["y"], locker["d"]) == (0, const.GRID_H)   # 更衣室は建物を横切る
    D = const.ROOM_D
    assert not g.can_place("sauna", 0, 9, "down", 3, D) and not g.can_place("bath", 0, 9, "down", 3, D)  # 屋内のものは奥の列
    assert not g.can_place("rest", 0, 12, "up", 3, D) and not g.can_place("open_bath", 0, 12, "up", 3, D)  # 屋外のものは手前の列
    assert g.can_place("indoor_rest", 0, 12, "up", 3, D) and g.can_place("open_bath", 0, 9, "down", 3, D)
    assert g.can_place("shop", 0, 0, "down", 2, D) and not g.can_place("shop", 0, 9, "down", 2, D)       # 売店はロビー
    assert not g.can_place("bath", 0, 0, "down", 3, D) and not g.can_place("rest", 0, 0, "down", 3, D)   # ロビーにお風呂は置けない
    assert g.can_place("water", 0, 9, "down", 2, D) and not G(1, "city").can_place("water", 0, 19, "down", 2, D)  # 庭の水風呂は山あいだけ
    assert g.is_open(0, 9, "down") and not g.is_open(0, 0, "down") and not g.is_open(0, 9, "up")
    assert not g.demolish(LOCKER) and not g.demolish(RECEPTION)
    assert g.world.by_id[REST].open and not g.world.by_id[SAUNA].open
    # 2 階: ぜんぶ浴場の続き。手前はベランダ（屋外）。食堂と休憩所は 2 階にも置ける
    g.buy_second_floor()
    assert g.can_place("bath", 1, 0, "up", 3, D) and not g.can_place("bath", 1, 0, "down", 3, D)
    assert g.can_place("rest", 1, 0, "down", 3, D) and not g.can_place("rest", 1, 0, "up", 3, D)
    assert g.can_place("restaurant", 1, 0, "up", 4, D) and not g.can_place("shop", 1, 0, "up", 2, D)
    assert not g.can_place("locker", 1, 0, "full", 2, const.GRID_H)


def test_lobby_rooms_push_the_locker_and_bath_right():
    """ロビーがせまくても、建物の右はしに空きがあれば、更衣室と浴場を右へずらして足せる。"""
    g = G(1)
    g.funds = 10 ** 9
    assert g.build("restaurant", 0, 0, "down", 4)             # ロビーの手前の 4 列はそのまま使える
    assert g.find_space("shop", w=2) == (4, "up")             # もう空きがない: 更衣室の位置に足す
    before = {r["id"]: r["x"] for r in g.rooms}
    shop = g.build("shop", 0, 4, "up", 2)
    assert shop and g.gate == (6, 8) and g.room(shop)["x"] == 4
    assert all(g.room(i)["x"] == x + (2 if i in (LOCKER, SAUNA, WATER, REST) else 0) for i, x in before.items())
    assert g._valid_rooms()
    assert g.build("lounge", 0, 6, "up", 4) is None           # 右はしの空きは 1 列だけ: もうずらせない
    assert g.extend() and g.extend() and g.build("lounge", 0, 6, "down", 4) and g.gate == (10, 12)
    run(g, MONTH * 3)                                         # ずらしても店は回る
    assert len(g.reviews) > 0


def test_locker_widens_by_pushing_the_bath():
    g = G(1)
    g.funds = 10 ** 9
    cap = g.world.by_id[LOCKER].capacity
    assert g.expand(LOCKER, "w") and g.room(LOCKER)["w"] == 3 and g.gate == (4, 7)
    assert g.room(SAUNA)["x"] == 7 and g.room(REST)["x"] == 7 and g.world.by_id[LOCKER].capacity > cap
    assert g.expand(LOCKER, "w") and g.expand(LOCKER, "w") and g.expand_cost(LOCKER, "w") is None  # 右はしまで来た
    assert g._valid_rooms()


def test_lobby_room_widens_by_pushing_the_locker():
    """更衣室のすぐ左のロビーの部屋は、更衣室と浴場を右へずらして広げられる。"""
    g = G(1)
    g.funds = 10 ** 9
    shop = g.build("shop", 0, 0, "down", 4)
    assert shop and g.gate == (4, 6)
    assert g.expand(shop, "w") and g.room(shop)["w"] == 5 and g.gate == (5, 7)
    assert g.room(SAUNA)["x"] == 7 and g.room(RECEPTION)["x"] == 0 and g._valid_rooms()
    run(g, MONTH * 3)                                         # ずらしても店は回る
    assert len(g.reviews) > 0


def test_customers_change_before_bathing_and_eat_after_changing_back():
    from sim.customer import _plan, _with_locker
    import random
    kinds = {"reception", "locker", "wash", "sauna", "water", "rest", "restaurant", "shop"}
    steps = _with_locker(["reception", "warm", "water", "rest"], kinds, ["restaurant", "shop"])
    assert steps == ["reception", "locker", "wash", "warm", "water", "rest", "locker", "restaurant", "shop"]
    steps = _with_locker(["reception", "warm"], kinds, ["restaurant", "shop"], inner={"restaurant"})
    assert steps == ["reception", "locker", "wash", "warm", "restaurant", "locker", "shop"]  # 2 階の食堂は湯着のまま
    for seed in range(20):
        plan = _plan(random.Random(seed), "sauner", kinds)
        assert plan[:3] == ["reception", "locker", "wash"] and plan.count("locker") == 2
        assert all(k in ("restaurant", "shop") for k in plan[len(plan) - plan[::-1].index("locker"):])
    g = rich(3)
    add(g, "restaurant")
    g.buy_second_floor()
    up = add(g, "restaurant", floor=1)
    assert g.world.inner_kinds() == {"restaurant"}
    seen = set()
    for _ in range(MONTH * 4):
        g.step()
        for cu in g.customers:
            if cu.state == "use" and cu.facility.kind == "restaurant":
                assert (cu.facility.id == up) == cu.changed   # 2 階は湯着、ロビーは服
                seen.add(cu.facility.id == up)
            if cu.state == "use" and cu.facility.group in ("warm", "water", "rest", "bath"):
                assert cu.changed                              # 浴場では着替えている
    assert seen == {True}                                      # 2 階にもあれば、湯着のまま 2 階で食べる


def test_bigger_rooms_hold_more_and_cost_more():
    g = rich()
    small = g.build_cost("bath", 3)
    big = g.build_cost("bath", 6)
    assert big > small
    g.buy_second_floor()
    a = add(g, "bath", w=3)
    b = add(g, "bath", w=6)
    assert g.world.by_id[b].capacity > g.world.by_id[a].capacity
    before = energy_cost(g)
    add(g, "bath", floor=1, w=8)
    assert energy_cost(g) > before  # 広い部屋ほど光熱費がかかる


def test_sauna_depth_is_the_number_of_tiers():
    g = rich()
    for kind, side in (("tent", "down"), ("sauna", "up")):  # テントは屋外の列、サウナ室は屋内の列
        f = g.world.by_id[add(g, kind, w=4, side=side)]
        assert len(set(f.heights)) == const.ROOM_D   # 奥行き（決まっている）= ひな壇の段数
        ys = [y for _, y in f.spots]
        far_y = min(ys) if side == "up" else max(ys)  # 出入口（廊下）から一番遠い段がいちばん高い
        assert all(h == max(f.heights) for y, h in zip(ys, f.heights) if y == far_y)


def test_expand_and_upgrade():
    g = rich()
    rest = g.world.by_id[REST]
    cap = rest.capacity
    assert g.expand_cost(REST, "w") > 0 and g.expand(REST, "w")
    assert rest.capacity > cap and g.room(REST)["w"] == 4
    assert g.expand_cost(REST, "d") is None and not g.expand(REST, "d")  # 奥行きは決まっている
    assert g.expand_cost(RECEPTION, "w") is None   # 受付は広げられない
    assert g.upgrade_cost(REST) == 5_000_000
    quality = rest.quality
    assert g.upgrade(REST) and rest.quality > quality
    assert g.upgrade(REST) and g.upgrade_cost(REST) is None and not g.upgrade(REST)
    assert not g.upgrade(999)


def test_expand_goes_left_when_the_right_is_taken():
    g = rich()
    rest = g.build("rest", 0, 10, "down", 3)
    assert rest and g.build("rest", 0, 14, "down", 3)
    # 外気浴（10〜12 列）の右には 1 列空けてもう 1 つ（14〜）がある。左は 9 列目が空き。右に 1 マスは広げられる
    assert g.expand(rest, "w") and g.room(rest)["x"] == 10
    assert g.expand(rest, "w") and g.room(rest)["x"] == 9  # 右がふさがったので左へ


def test_every_room_seats_inside_its_walls():
    for kind in fa.FACILITIES:
        if kind == "pier":  # 湖の桟橋は、庭のふちの外（湖）で泳ぐ
            continue
        (min_w, min_d), (max_w, max_d), _ = fa.size_limits(kind)
        for w in range(min_w, max_w + 1):
            for d in range(min_d, max_d + 1):
                for side in ((fa.room_side_of(kind),) if fa.zone(kind) == "hall" else ("up", "down")):
                    y = Game.place_y(side, d)
                    for level in range(1, fa.MAX_LEVEL + 1):
                        spots, heights = fa.layout(kind, level, 0, y, w, d, side)
                        assert spots and len(spots) == len(set(spots)) == len(heights), (kind, w, d)
                        for x, sy in spots:
                            assert 0 <= x <= w * const.CELL - const.SPRITE, (kind, w, d, x)
                            assert y * const.CELL <= sy <= (y + d) * const.CELL - const.SPRITE, (kind, w, d, sy)


def test_demolish_moves_customers_on_and_reception_stays():
    g = rich(4)
    sauna = g.world.by_id[SAUNA]
    for _ in range(MONTH * 4):  # サウナに人が入るまで回す
        g.step()
        if sauna.used:
            break
    assert sauna.used > 0
    assert not g.demolish(RECEPTION)
    assert g.demolish(SAUNA) and g.room(SAUNA) is None
    assert all(cu.facility is not sauna for cu in g.customers)
    run(g, MONTH * 2)                         # 行き先を失っても止まらずに回る
    for fac in g.world.facilities:
        assert all(o is None or o in g.customers for o in fac.occupants)


def test_business_type_follows_what_is_built():
    g = rich()
    assert g.business == "hut"
    loyly = add(g, "loyly")
    assert g.business == "sauna_spec"
    add(g, "bath")
    assert g.business == "onyoku"
    g.demolish(SAUNA), g.demolish(loyly)
    assert g.business == "sento"
    for kind in ("open_bath", "soda", "restaurant", "lounge"):
        add(g, kind)
    assert g.business == "sento"             # 2 階がないうちはスーパー銭湯にならない
    assert g.buy_second_floor()
    assert g.business == "super"
    assert ("business", 0, 0, "super") in g.action_events


def test_baths_bring_bathers_and_families():
    g = rich(6)
    run(g, MONTH * 3)
    assert g.stats["bather"] == g.stats["family"] == 0
    assert g.stats["sauner"] > 0
    for kind in ("bath", "open_bath", "restaurant", "lounge"):
        add(g, kind)
    before = g.arrival_rate()
    run(g, MONTH * 3)
    assert g.stats["bather"] > 0 and g.stats["family"] > 0
    assert before > G(6).arrival_rate()    # お風呂のある店のほうが客が来る


def test_bather_enjoys_variety():
    """お風呂の種類が多いと「湯めぐりが楽しい」と言われる（★は混雑にも左右されるので、口コミの一言で見る）。"""
    one, three = G(9, "city"), G(9, "city")    # 地方都市ははじめから内湯がある
    three.funds = 10_000_000_000
    for kind in ("open_bath", "soda"):
        add(three, kind)
    run(one, MONTH * 4), run(three, MONTH * 4)
    assert "baths" in three.review_keys and "baths" not in one.review_keys


def test_full_shop_still_empties_out():
    g = rich(9)
    for kind in ("loyly", "restaurant", "lounge", "shop"):
        add(g, kind)
    run(g, MONTH * 4)
    g.inspections, g.inspector_tick = [], -1  # 覆面調査員も止める（発表のあとの予定も）
    g._schedule_inspections = lambda: None
    saved, const.ARRIVAL_PER_TICK = const.ARRIVAL_PER_TICK, 0
    try:
        run(g, MONTH * 5)
    finally:
        const.ARRIVAL_PER_TICK = saved
    assert g.guests == 0 and g.stats["served"] == g.stats["arrived"]


def test_fair_price_rises_with_facilities():
    g = rich()
    assert biz.fair_price(g.kinds, g.levels, "sauner") == 1_400
    add(g, "loyly")
    assert biz.fair_price(g.kinds, g.levels, "sauner") > 1_900


# --- M4: 設定・支出・スタッフ・借入・口コミ ----------------------------
from sim import economy as eco  # noqa: E402
from sim import review  # noqa: E402
import text_ja  # noqa: E402


def test_settings_stay_in_range():
    g = G(1)
    for name, rng in (("price", const.PRICE_RANGE), ("sauna_temp", const.SAUNA_RANGE),
                      ("water_temp", const.WATER_RANGE), ("bath_temp", const.BATH_RANGE)):
        for _ in range(100):
            g.change(name, 1)
        assert getattr(g, name) == rng[1]
        for _ in range(100):
            g.change(name, -1)
        assert getattr(g, name) == rng[0]
    for _ in range(10):
        g.change("loyly", 1)
    assert const.LOYLY_MINUTES[g.loyly] == 15


def test_hotter_sauna_and_colder_water_cost_more():
    g = G(1)
    base = energy_cost(g)
    for _ in range(5):
        g.change("sauna_temp", 1)              # 全室まとめて 100℃
    hot = energy_cost(g)
    g.water_temp = 12
    assert base < hot < energy_cost(g)


def test_month_end_charges_costs_and_records_history():
    g = G(1)
    expected = eco.monthly_costs(g)
    run(g, MONTH)
    last = g.history[-1]
    fixed = ("wages", "electric", "gas", "rent")             # 客の数で変わらない費用
    assert {k: last["costs"][k] for k in fixed} == {k: expected[k] for k in fixed}
    assert last["profit"] == last["sales_total"] - sum(last["costs"].values())
    assert sum(g.sales.values()) == 0


def test_temperature_changes_reviews():
    good, bad = G(11), G(11)
    for _ in range(5):
        bad.change("sauna_temp", -1)          # ぬるいサウナ（全室 80℃）
    bad.water_temp = 20                       # ぬるい水風呂
    run(good, MONTH * 6), run(bad, MONTH * 6)
    assert good.rating > bad.rating
    cold = ("sauna_cool", "water_warm")
    assert sum(k in cold for k in bad.review_keys) > sum(k in cold for k in good.review_keys)


def test_underpaid_staff_lose_morale_and_quit():
    g = G(1)
    assert g.staff["front"]["morale"] == const.START_MORALE
    g.staff["front"]["wage"] = 100
    quit_seen = False
    for _ in range(12):
        run(g, MONTH - 1)
        g.step()
        quit_seen |= ("quit", 0, 0, "front") in g.events
    assert quit_seen and g.staff["front"] is None


def test_well_paid_staff_gain_morale():
    g = G(1)
    g.staff["front"]["wage"] = g.staff["front"]["ask"] * 2
    run(g, MONTH * 2)
    assert g.staff["front"]["morale"] > const.START_MORALE


def test_applicants_have_traits_and_you_choose():
    """応募者は 2 人まで来て、特徴がちがう。選んだ人の特徴が店に効く。"""
    g = rich()
    seen = set()
    for _ in range(40):
        g._refresh_candidates()
        for role, cands in g.candidates.items():
            assert len(cands) <= const.CANDIDATES_MAX and len({cd["trait"] for cd in cands}) == len(cands)
            assert all(cd["trait"] in const.STAFF_TRAITS[role] for cd in cands)
            seen |= {(role, cd["trait"]) for cd in cands}
    assert len(seen) == sum(len(v) for v in const.STAFF_TRAITS.values())   # どの特徴も出る
    g._refresh_candidates()
    while len(g.candidates["aufguss"]) < 2:
        g._refresh_candidates()
    first, second = g.candidates["aufguss"]                       # 熱波師は名前のある人。特徴は人ごとに決まっている
    assert first["who"] != second["who"] and all(cd["trait"] == const.MASTER_TRAITS[cd["who"]] for cd in (first, second))
    from view import iso as _iso
    assert len(_t.MASTER_NAMES) == len(_t.MASTER_PROFILES) == len(const.MASTER_TRAITS) == len(_iso.MASTER_LOOKS)
    assert set(const.MASTER_TRAITS) == set(const.STAFF_TRAITS["aufguss"])
    assert g.hire("aufguss", 1) and _t.master_name(g.staff["aufguss"]) == _t.MASTER_NAMES[second["who"]]
    g.candidates["clean"] = [{"level": 1, "ask": 1100, "trait": "steady"}, {"level": 2, "ask": 1300, "trait": "thorough"}]
    assert not g.hire("clean", 2) and g.hire("clean", 1)
    assert g.staff["clean"]["level"] == 2 and g.trait("clean") == "thorough" and g.candidates["clean"] == []

    def with_trait(role, trait):
        game = rich()
        if role == "cook":                                        # 調理は、食事処が建ってから
            assert game.build("restaurant", 0, 0, "down", 4)
        game.candidates[role] = [{"level": 2, "ask": 1300, **({"trait": trait} if trait else {})}]
        assert game.hire(role)
        return game
    assert with_trait("aufguss", "power").loyly_bonus() == pytest.approx(with_trait("aufguss", None).loyly_bonus() * const.TRAIT["power"])
    assert with_trait("cook", "chef").meal_factor() == pytest.approx(with_trait("cook", None).meal_factor() + const.TRAIT["chef"])
    assert with_trait("clean", "learner").train_cost("clean") == const.TRAIN_COST_PER_LEVEL * 2 * const.TRAIT["learner"]
    assert eco.monthly_costs(with_trait("clean", "handy"))["repair"] < eco.monthly_costs(with_trait("clean", None))["repair"]
    plain, quick = rich(), rich()                                      # 受付は開業時からいる: 入れ替える
    for game, trait in ((plain, None), (quick, "quick")):
        game.staff["front"] = game._new_staff(2, 1300, trait)
    fac = plain.world.by_id[RECEPTION]
    assert quick.use_ticks(quick.world.by_id[RECEPTION]) < plain.use_ticks(fac)
    lazy, steady = with_trait("clean", None), with_trait("clean", "steady")   # 安い給料でも、まじめな人はやる気が落ちにくい
    for game in (lazy, steady):
        game.staff["clean"]["wage"] = game.staff["clean"]["ask"] // 2
        run(game, MONTH + 3)
    assert steady.staff["clean"]["morale"] > lazy.staff["clean"]["morale"]
    saved = with_trait("aufguss", "show").to_dict()                     # セーブに残る。知らない特徴・前の形の応募者も読める
    assert Game.from_dict(saved).trait("aufguss") == "show"
    saved["staff"]["aufguss"]["trait"] = "no_such"
    saved["candidates"] = {"clean": {"level": 2, "ask": 1200}, "cook": [{"level": 9, "ask": 1}, {"level": 1, "ask": 1100, "trait": "chef"}]}
    back = Game.from_dict(saved)
    assert back.trait("aufguss") is None and back.candidates["clean"] == [{"level": 2, "ask": 1200}]
    assert back.candidates["cook"] == [{"level": 1, "ask": 1100, "trait": "chef"}] and back.candidates["front"] == []
    saved["candidates"] = {"aufguss": [{"level": 1, "ask": 1300, "trait": "power", "who": 0}, {"level": 1, "ask": 1300, "who": 99}],
                           "clean": [{"level": 1, "ask": 1100, "who": 1}, {"level": 1, "ask": 1100, "who": 99}]}
    back = Game.from_dict(saved)
    assert back.candidates["aufguss"] == [{"level": 1, "ask": 1300, "trait": "power", "who": 0}, {"level": 1, "ask": 1300}]
    assert back.candidates["clean"] == [{"level": 1, "ask": 1100, "who": 1}, {"level": 1, "ask": 1100}]  # 名前の番号は範囲の中だけ


def test_month_bill_and_running_cost_help_decide():
    """月末に払う見こみと、建てると毎月ふえる費用がわかる。"""
    g = rich()
    run(g, MONTH // 2)
    bill, funds = g.month_bill(), g.funds
    assert bill["repay"] == 0 and bill["wages"] > 0 and bill["rent"] == g.rent
    rooms, next_id = [dict(r) for r in g.rooms], g.next_id
    more = g.running_cost("loyly", 4)
    assert more > g.running_cost("loyly", 3) > 0                  # 広いほど高い
    assert g.rooms == rooms and g.next_id == next_id and g.funds == funds   # 数えるだけで、店は変わらない
    before = sum(g.month_bill()[k] for k in g.RUNNING_KEYS)
    x, side = g.find_space("loyly", w=4)
    assert g.build("loyly", 0, x, side, 4)
    assert sum(g.month_bill()[k] for k in g.RUNNING_KEYS) - before == more   # 建てると、そのとおりに増える
    g.loan = const.LOAN_UNIT
    assert g.month_bill()["repay"] == sum(eco.loan_payment(g.loan))
    g2 = G(1)
    bill = g2.month_bill()
    run(g2, MONTH)
    paid = g2.history[-1]["costs"]                                # 月初の見こみと、月末に実際に払った額
    assert all(bill[k] == paid[k] for k in ("wages", "electric", "gas", "rent"))
    assert bill["repair"] <= paid["repair"] <= bill["repair"] * 1.1   # 保守は、月のあいだの傷みのぶんだけ増える


def test_change_running_tells_the_monthly_cost_before_buying():
    """グレード・横に広げる・ストーブ・温度: 手を入れる前に、毎月の費用の増減がわかり、そのとおりに変わる。"""
    g = rich()
    run(g, MONTH // 3)

    def running():
        costs = eco.monthly_costs(g)
        return sum(costs[k] for k in g.RUNNING_KEYS)

    rooms, funds = [dict(r) for r in g.rooms], g.funds
    plans = {a: g.change_running(SAUNA, a) for a in ("upgrade", "expand_w", "stove", "temp_up", "temp_down")}
    assert g.rooms == rooms and g.funds == funds                   # 数えるだけで、店は変わらない
    assert plans["temp_up"] > 0 > plans["temp_down"]               # 熱くするほど電気代が上がる
    assert plans["upgrade"] > 0                                    # グレードを上げると保守が増える
    assert g.change_running(WATER, "stove") is None
    assert g.change_running(WATER, "temp_down") > 0 > g.change_running(WATER, "temp_up")   # 水風呂は、冷やすほど電気代が上がる
    assert g.water_temps == {}                                     # 数えるだけで、水温は変わらない
    for action, do in (("temp_up", lambda: g.change_room_temp(SAUNA, 1)),
                       ("upgrade", lambda: g.upgrade(SAUNA)),
                       ("stove", lambda: g.set_stove(SAUNA, g.next_stove(SAUNA)))):
        plan, before = g.change_running(SAUNA, action), running()
        assert do()
        assert running() - before == plan, action
    room = next(r for r in g.rooms if g.change_running(r["id"], "expand_w") is not None)  # 広げると家賃・光熱費が増える
    plan, before = g.change_running(room["id"], "expand_w"), running()
    assert plan > 0 and g.expand(room["id"], "w")
    assert running() - before == plan


def test_month_forecast_warns_before_cash_runs_out():
    """月末の着地の見こみ: いまのペースが続いたら月末にいくら残るか。買うと足りなくなるかもわかる。"""
    g = G(1, "tokyo")
    run(g, MONTH + MONTH // 2)
    f = g.month_forecast()
    assert f["bill"] >= sum(g.month_bill().values())               # 客が来るぶん、支払いは増える見こみ
    assert f["after"] == g.funds + f["sales"] - f["bill"]
    run(g, MONTH - g.tick - 1)
    near_end = g.month_forecast()["after"]
    run(g, 1)
    assert abs(near_end - g.funds) <= 0.1 * g.history[-1]["sales_total"] + 500_000  # 月末まぎわの見こみは、ほぼ当たる
    assert g.short_after(0) == 0 or g.month_forecast()["after"] < 0
    assert g.short_after(g.month_forecast()["after"] + 1_000_000) == 1_000_000   # 買うと 100 万円足りない
    assert g.short_after(0, running=g.month_forecast()["after"] + 1) == 1
    g2 = G(1, "tokyo")                                            # 開業した月も、来店の強さから売上を見こむ
    run(g2, MONTH // 10)
    assert g2.month_forecast()["sales"] > 0


def test_spending_goal_waits_until_the_month_ends_in_the_black():
    """お金を使う目標は、月末に資金が足りない見こみのあいだ、すすめない（足りない額を返す）。"""
    from sim import goals
    g = G(1, "tokyo")
    run(g, MONTH // 2)
    assert goals.current(g)[0] in goals.SPENDING
    assert goals.tight(g) == 0                                     # 開業資金があるうちは、そのまますすめる
    g.funds = 0
    assert goals.tight(g) == -g.month_forecast()["after"] > 0      # 足りないなら、その額
    g.goal = [k for k, _, _ in goals.GOALS].index("rating35")      # お金を使わない目標は、そのまま
    assert goals.tight(g) == 0


def test_bank_loan_clears_the_warning_but_a_loan_shark_does_not():
    """銀行で借りて足りるなら目標をすすめる（返済は月末の支払いに入る）。まちかど金融で借りたお金は足りている数に入れない。"""
    from sim import goals
    g = G(1, "tokyo")
    run(g, MONTH // 2)
    g.funds = 0
    short = goals.tight(g)
    assert short > 0 and g.repay_monthly() == 0
    assert g.borrow()
    assert goals.tight(g) == 0                                     # 銀行で借りれば、すすめてよい
    assert g.month_bill()["repay"] == g.repay_monthly() > 0        # その返済は、月末の支払いに入っている
    g2 = G(1, "tokyo")
    run(g2, MONTH // 2)
    g2.funds = 0
    before = goals.tight(g2)
    g2.shark, g2.funds = const.SHARK["limit"], const.SHARK["limit"]   # まちかど金融で借りても
    assert goals.tight(g2) >= before > 0                           # 「まず黒字に」のまま
    assert g2.short_after(0) == goals.tight(g2)


def test_room_panel_warns_before_buying_when_cash_runs_short():
    """部屋のパネル: 買う前の 1 回目のタップで、毎月の費用の増減と、月末に足りなくなる知らせを出す。"""
    from view.panel import Panel
    from view.layout import Layout
    import text_ja as t
    g = G(1, "tokyo")
    run(g, MONTH // 2)
    panel = Panel(g, Layout(256), None, None)
    panel.open_room(SAUNA)
    panel.armed = ("upgrade", "sauna")
    assert panel.shortage() == 0
    assert panel.description() == t.CHANGE_RUNNING.format(v=t.signed_short(g.change_running(SAUNA, "upgrade")))
    cost = g.upgrade_cost(SAUNA)
    g.funds = cost + g.month_forecast()["bill"] - g.month_forecast()["sales"] - 1   # 買うと、ちょうど足りなくなる
    short = panel.shortage()
    assert short == g.short_after(cost, g.change_running(SAUNA, "upgrade")) > 0
    assert panel.description() == t.MSG_SHORT_AFTER.format(v=t.yen_short(short))
    panel.armed = ("info", "sauna")                                # 買わないカードでは知らせない
    assert panel.shortage() == 0
    g.funds = 10**10
    assert g.borrow()                                             # 借りているときは、来月からの返済も添える
    panel.armed = ("upgrade", "sauna")
    assert t.REPAY_NOTE.format(v=t.yen_short(g.repay_monthly())) in panel.description()


def test_star_target_points_to_the_next_unlock_or_half_star(monkeypatch):
    """店の評価の「次の目標 ★」: まだ建てられない施設の★が近ければそれ、なければ 0.5 きざみの次。"""
    from sim import scorecard
    monkeypatch.setattr(const, "UNLOCK_RATING", {"open_bath": 3.0, "jet": 3.0, "soda": 3.3, "single": 3.6})
    g = G(1)
    g.reviews = [3] * const.REVIEW_WINDOW                         # ★3.0 ちょうど
    g.review_keys = ["so_so"] * const.REVIEW_WINDOW
    target = scorecard.star_target(g)
    assert target == (3.3, "soda")                                # ★3.0 にはもう届いているので、その次の施設
    g.unlocked = set(const.UNLOCK_RATING)
    assert scorecard.star_target(g) == (3.5, None)                # みな建てられるなら 0.5 きざみ
    g.reviews = [5] * const.REVIEW_WINDOW
    assert scorecard.star_target(g) is None


def test_todo_rows_lead_to_the_place_to_fix_it():
    """やることの行から、直せるところへ: 混雑 → その部屋の「横に広げる」、汚れ → スタッフ、高い → 設定。"""
    from sim import scorecard
    g = G(1)
    assert scorecard.fix_place(g, "minus", "dirty") == ("tab", "スタッフ")
    assert scorecard.fix_place(g, "minus", "pricey") == ("tab", "料金・温度")
    assert scorecard.fix_place(g, "minus", "manners") == ("tab", "方針")
    assert scorecard.fix_place(g, "goal", "chairs") == ("goal",)
    assert scorecard.fix_place(g, "want", "restaurant") == ("build", "restaurant")
    assert scorecard.fix_place(g, "crowded", "rest") == ("room", REST, ("expand_w", "rest"))
    assert scorecard.fix_place(g, "minus", "sauna_cool") == ("room", SAUNA, ("temp_up", "sauna"))
    assert scorecard.fix_place(g, "aspect", "heat") == ("score", "heat")   # 観点は、評価のタブで上げ方を見せる


def test_building_tells_the_screen_which_room_to_light_up():
    """建てる・グレード・広げるは、どの部屋かを画面に知らせる（完成した部屋が光る）。"""
    g = rich()
    g.action_events.clear()
    assert g.upgrade(SAUNA)
    x, side = g.find_space("shop")
    rid = g.build("shop", 0, x, side)
    assert ("built", SAUNA, 0, "sauna") in g.action_events and ("built", rid, 0, "shop") in g.action_events


def test_cook_needs_a_restaurant_and_rooms_can_shrink():
    g = rich()
    g.candidates["cook"] = [{"level": 1, "ask": 1100, "trait": "chef"}]
    assert not g.can_recruit("cook") and not g.hire("cook") and g.can_recruit("clean")
    shop = g.build("shop", 0, 0, "down", 4)                     # 売店をロビーいっぱいに広げてしまった
    assert shop and g.find_space("restaurant", w=4) == (4, "up")   # 更衣室を押さないと置けない
    funds = g.funds
    assert g.shrink(shop) and g.shrink(shop) and not g.shrink(shop)   # いちばんせまい幅まで。お金は戻らない
    assert g.room(shop)["w"] == 2 and g.funds == funds and not g.can_shrink(RECEPTION) and not g.shrink(RECEPTION)
    assert g.build("restaurant", 0, 2, "down", 4) and g.gate == (6, 8)   # あいた所から、更衣室を押して食事処
    assert g.can_recruit("cook") and g.hire("cook") and g.trait("cook") == "chef"
    assert g.expand(LOCKER, "w") and g.gate == (6, 9)
    sauna_x = g.room(SAUNA)["x"]
    assert g.shrink(LOCKER) and g.gate == (6, 8) and g.room(SAUNA)["x"] == sauna_x - 1   # 更衣室は、浴場ごとつめる
    assert not g.shrink(LOCKER) and g._valid_rooms()
    run(g, MONTH * 3)
    assert len(g.reviews) > 0


def test_build_list_starts_with_what_fits_the_tapped_place():
    """建てる一覧は、タップした場所（ロビー / 浴場の屋内 / 屋外）に置けるものから並ぶ。"""
    from view.panel import Panel
    g = rich()
    g.unlocked = list(const.UNLOCK_RATING)
    panel = Panel.__new__(Panel)
    panel.game, panel.room_id, panel.place = g, None, None

    def first(cx, side, n):
        panel.empty = (0, cx, side)
        return [k for action, k in panel._cards() if action == "build"][:n]
    assert set(first(1, "down", 3)) == {"restaurant", "shop", "lounge"}          # ロビー: 食事・売店・休憩ラウンジ
    indoor = first(g.gate[1] + 1, "up", 4)
    assert "sauna" in indoor and all(fa.zone(k) == "bath" for k in indoor)       # 浴場の奥: サウナ・お風呂
    yard = [k for k in first(g.gate[1] + 1, "down", 4) if fa.zone(k) == "open" or k in g.stage.get("yard", ())]
    assert "rest" in yard and "open_bath" in yard                                # 浴場の手前: 外気浴・露天風呂
    panel.empty = (0, 1, "down")
    kinds = [k for action, k in panel._cards() if action == "build"]
    panel.empty = (0, g.gate[0], "up")                                           # 更衣室の上: いつもの順
    assert sorted(kinds) == sorted(k for action, k in panel._cards() if action == "build")
    assert [k for action, k in panel._cards() if action == "build"] == [k for k in fa.BUILDABLE if g.buildable(k)]


def test_hire_train_fire():
    g = rich()
    g.candidates["clean"] = [{"level": 2, "ask": 1200, "trait": "thorough"}]
    assert g.staff["clean"] is None and g.hire("clean") and not g.hire("clean")
    level, ask = g.staff["clean"]["level"], g.staff["clean"]["ask"]
    assert g.train_cost("clean") == const.TRAIN_COST_PER_LEVEL * level
    assert g.train("clean")
    assert g.staff["clean"]["level"] == level + 1 and g.staff["clean"]["ask"] > ask
    assert g.fire("clean") and g.staff["clean"] is None and g.train_cost("clean") is None


def test_reception_is_slower_without_staff():
    g = G(1)
    fac = g.world.by_id[RECEPTION]
    with_staff = g.use_ticks(fac)
    g.fire("front")
    assert g.use_ticks(fac) > with_staff


def test_cleaner_keeps_the_shop_clean():
    dirty, clean = G(3), G(3)
    clean.hire("clean")
    run(dirty, MONTH * 9), run(clean, MONTH * 9)
    assert clean.dirt < dirty.dirt


def test_loyly_needs_aufguss_master_or_self_loyly():
    g = rich()
    fac = g.world.by_id[add(g, "loyly")]
    g.rules["self_loyly"] = False
    without = g.warm_quality(fac)
    g.rules["self_loyly"] = True               # セルフロウリュができれば、熱波師がいなくても質は落ちない
    assert g.warm_quality(fac) == fac.quality > without
    g.hire("aufguss")
    assert g.warm_quality(fac) > fac.quality
    g.loyly = 0                                # ロウリュなし
    assert g.warm_quality(fac) == fac.quality


def test_loan_borrow_repay_and_monthly_payment():
    g = G(1)
    limit = g.loan_limit()
    assert limit == const.LOAN_LIMIT[0]
    assert g.borrow() and g.borrow() and not g.borrow()
    assert (g.loan, g.funds) == (2 * const.LOAN_UNIT, const.START_FUNDS + 2 * const.LOAN_UNIT)
    assert g.repay() and g.loan == const.LOAN_UNIT
    run(g, MONTH)
    assert g.history[-1]["costs"]["repay"] == 1_000_000 + 100_000  # 元金（最低 100 万円）＋ 利息 1%
    assert g.loan == const.LOAN_UNIT - 1_000_000


def test_debt_for_three_months_means_bankruptcy():
    g = G(1)
    g.funds = -5_000_000
    run(g, MONTH * 2)
    assert not g.bankrupt
    run(g, MONTH)
    assert g.bankrupt


def test_every_comment_and_name_has_text():
    for key in review.POSITIVE + review.NEGATIVE + ("good", "so_so"):
        assert key in text_ja.COMMENTS
    for kind in fa.FACILITIES:
        assert len(text_ja.FACILITIES[kind]) == 3
    assert set(text_ja.ROLES) == set(const.STAFF_ROLES)
    assert set(text_ja.CUSTOMER_TYPES) == set(biz.TYPES)
    g = G(2)
    run(g, MONTH * 4)
    assert all(k in text_ja.COMMENTS for k in g.review_keys)


def test_save_keeps_management_state():
    g = rich(5)
    g.hire("clean"), g.borrow(), g.change("price", 1), g.change("loyly", -1)
    run(g, MONTH * 2 + 5)
    g2 = Game.from_dict(__import__("json").loads(__import__("json").dumps(g.to_dict())))
    assert g2 is not None and g2.to_dict() == g.to_dict()
    assert g2.staff["clean"] and g2.loan == g.loan and g2.history == g.history


# --- M5: 2 階・立地・ランキング・イベント・小目標 ----------------------
from sim import goals  # noqa: E402
from sim import location as loc  # noqa: E402


def test_second_floor_must_be_bought_before_building_upstairs():
    g = rich()
    assert g.build("bath", 1, 0, "up") is None
    before = g.funds
    assert g.buy_second_floor() and not g.buy_second_floor()
    assert g.funds == before - const.SECOND_FLOOR_COST
    bath = g.build("bath", 1, 0, "up")
    assert bath and g.build("lounge", 1, 4, "up") and g.build("rest", 1, 0, "down")
    assert g.world.by_id[bath].floor == 1


def test_customers_use_the_stairs_and_come_back_down():
    g = rich(3)
    g.buy_second_floor()
    g.demolish(REST)              # 外気浴を 2 階だけにする
    add(g, "rest", floor=1)
    seen_upstairs = False
    for _ in range(MONTH * 3):
        g.step()
        for cu in g.customers:
            seen_upstairs |= cu.floor == 1
            if cu.state == "use":
                assert cu.floor == cu.facility.floor
            if cu.x < 0:          # 入口の外にいるのは 1 階だけ
                assert cu.floor == 0
    assert seen_upstairs
    saved, const.ARRIVAL_PER_TICK = const.ARRIVAL_PER_TICK, 0
    try:
        run(g, MONTH * 4)
    finally:
        const.ARRIVAL_PER_TICK = saved
    assert g.guests == 0


def test_stages_differ_in_width_rent_and_customers():
    tokyo, city, mountain = G(1, "tokyo"), G(1, "city"), G(1, "mountain")
    wide = {k: s["width"] for k, s in loc.STAGES.items()}  # 増築で広げられる幅
    assert wide["tokyo"] < wide["mountain"] < wide["city"]
    assert (tokyo.width, city.width, mountain.width) == (18, 24, 16)   # 開業時の広さもステージごと（銭湯は広い）
    for g in (tokyo, city, mountain):                                  # 開業時の間取りもステージごと。どれも収まっている
        assert g._valid_rooms() and max(r["x"] + r["w"] for r in g.rooms) <= g.width
    assert {"bath", "wash"} <= set(city.kinds) and "bath" not in tokyo.kinds   # 地方都市は銭湯を継ぐ
    for g in (tokyo, city, mountain):                                  # どこも 受付 → 更衣室 → 浴場 の順
        assert g.kinds[:2] == ["reception", "locker"] and all(r["x"] >= g.gate[1] for r in g.rooms[2:])
    yard = [r["kind"] for r in mountain.rooms if r["y"] >= const.ZONES["down"][0]]
    assert sorted(yard) == ["rest", "water"]                           # 山あいは庭に川の水風呂と森の外気浴
    assert tokyo.rent > city.rent > mountain.rent
    assert eco.monthly_costs(tokyo)["rent"] > eco.monthly_costs(mountain)["rent"]
    assert tokyo.demand()["worker"] > city.demand()["worker"] > mountain.demand()["worker"]
    assert tokyo.build("loyly", 0, 14, "up") is None   # 東京は狭いので、はみ出す
    tokyo.funds = 10_000_000_000
    while tokyo.find_space("loyly", w=5) is None:   # 開業時は狭いので、増築してから
        assert tokyo.extend()
    assert tokyo.find_space("loyly", w=5)[0] + 5 <= tokyo.width <= wide["tokyo"]


def test_stages_unlock_in_order_after_an_award():
    assert loc.ORDER == ("tokyo", "city", "mountain")
    assert loc.unlocked("tokyo", []) and not loc.unlocked("city", []) and not loc.unlocked("mountain", ["tokyo"])
    assert loc.unlocked("city", ["tokyo"]) and loc.unlocked("mountain", ["tokyo", "city"])


def test_reach_depends_on_the_stage():
    tokyo, mountain = G(1, "tokyo"), G(1, "mountain")
    # 山あいは SNS 頼み: 話題が冷めると客足が大きく落ちる。東京は通りすがりが多くあまり変わらない
    drop = {}
    for g in (tokyo, mountain):
        before = g.arrival_rate()
        g.buzz = 0.0
        drop[g.location] = g.arrival_rate() / before
    assert drop["mountain"] < drop["tokyo"] < 1.0


def test_buzz_cools_down_and_photo_rooms_keep_it_warm():
    plain, photo = G(1, "mountain"), rich(1, "mountain")
    for kind in ("open_bath", "soda"):
        spot = photo.find_space(kind)
        photo.build(kind, 0, spot[0], spot[1])
    const_viral = dict(const.VIRAL)
    try:
        const.VIRAL["chance"] = 0.0
        for g in (plain, photo):
            g.buzz = 1.0
            for _ in range(6):
                g._update_reach()
    finally:
        const.VIRAL.update(const_viral)
    assert plain.buzz < 0.5 and photo.buzz > plain.buzz


def test_regulars_follow_how_happy_customers_are():
    g = G(1)
    g.month_served, g.month_happy = 100, 100
    before = g.regulars
    g._update_reach()
    assert g.regulars > before
    g.month_served, g.month_happy = 100, 0
    high = g.regulars
    g._update_reach()
    assert g.regulars < high


def test_mountain_has_natural_water_and_fewer_applicants(monkeypatch):
    monkeypatch.setitem(loc.STAGES["mountain"], "applicant", 0.0)
    g = G(1, "mountain")
    g.goal = goals.INDEX["cleaner"] + 1  # 最初の清掃スタッフの目標を終えたあと（それまでは清掃の応募が必ず来る）
    g._refresh_candidates()
    assert all(v == [] for v in g.candidates.values()) and not g.hire("clean")
    assert loc.STAGES["mountain"]["water"] > loc.STAGES["tokyo"]["water"]


def test_snow_stops_customers_in_winter(monkeypatch):
    monkeypatch.setitem(loc.STAGES["mountain"], "snow", 1.0)
    g = G(1, "mountain")
    g.month = 9                                # 冬
    base = g.arrival_rate()
    g._random_event()
    assert g.boost and g.boost["name"] == "snow" and g.arrival_rate() < base * 0.3


def test_rank_updates_each_season_and_better_shops_rank_higher():
    idle, good = G(7), rich(7)
    for kind in ("loyly", "restaurant", "lounge"):
        add(good, kind)
    for room in list(good.rooms):
        good.upgrade(room["id"]), good.upgrade(room["id"])
        good.expand(room["id"], "w")
    for role in const.STAFF_ROLES:
        good.hire(role)
    run(idle, MONTH * 3 - 1), run(good, MONTH * 3 - 1)
    assert idle.rank == good.rank == 100       # 季節末までは変わらない
    idle.step(), good.step()
    assert any(e[0] == "rank" for e in good.events)
    run(idle, MONTH * 9), run(good, MONTH * 9)
    assert good.rank < idle.rank < 100
    assert good.season_served < 60             # 季節ごとに数え直している


def test_first_place_wins_once():
    g = G(1)
    g.reviews, g.review_keys = [5] * 50, ["good"] * 50
    g.season_served, g.season_happy = 300, 300
    g._close_season()
    assert g.rank == 1 and g.won and ("win", 0, 0, g.business) in g.events
    g.events.clear()
    g.season_served, g.season_happy = 300, 300
    g._close_season()
    assert not any(e[0] == "win" for e in g.events)


def test_aufguss_event_needs_staff_money_and_cooldown():
    g = rich()
    assert not g.hold_event()                  # 熱波師がいない
    g.hire("aufguss")
    base = g.arrival_rate()
    before = g.funds
    assert g.hold_event()
    assert g.funds == before - const.AUFGUSS_EVENT["cost"]
    assert g.arrival_rate() > base and g.boost_value("quality") > 0
    assert not g.hold_event()                  # 開催中
    run(g, MONTH + 1)
    assert g.boost is None or g.boost["name"] != "aufguss"
    assert not g.can_hold_event()              # しばらく開けない
    run(g, MONTH * 3)
    assert g.can_hold_event() or g.boost is not None


def test_breakdown_costs_money(monkeypatch):
    monkeypatch.setitem(const.BREAKDOWN, "chance", 1.0)
    g = G(1)
    run(g, MONTH)
    costs = [e[3] for e in g.events if e[0] == "breakdown"]
    assert costs and const.BREAKDOWN["low"] <= costs[0] <= const.BREAKDOWN["high"]


def test_goals_complete_in_order_with_rewards():
    g = G(1)
    assert goals.current(g)[0] == "chairs"
    g.funds = 100_000_000
    assert g.expand(REST, "w") and g.expand(REST, "w")  # 外気浴を広げてイスをふやす
    run(g, const.GOAL_CHECK_TICKS + 1)
    assert goals.current(g)[0] == "cleaner"
    assert g.goal == 1
    g.hire("clean")
    before = g.funds
    run(g, const.GOAL_CHECK_TICKS + 1)
    assert g.goal >= 2 and g.funds >= before + 5_000 - 2_000
    for key, _, _ in goals.GOALS:
        assert key in text_ja.GOALS


def test_every_event_and_location_has_text():
    for key in ("aufguss", "cold_wave", "tv", "snow"):
        assert key in text_ja.EVENTS
    for key in loc.STAGES:
        assert key in text_ja.LOCATIONS


# --- レビュー指摘への対応 ----------------------------------------------
import json  # noqa: E402


def test_action_events_survive_until_the_view_reads_them():
    g = rich()
    add(g, "loyly")                            # 操作（step の外）で業態が変わる
    assert ("business", 0, 0, "sauna_spec") in g.action_events
    g.step()
    g.step()
    assert ("business", 0, 0, "sauna_spec") in g.action_events  # step では消えない
    g.action_events.clear()                    # 画面側が読んだら消す
    g.hire("aufguss")
    assert g.hold_event() and ("event", 0, 0, "aufguss") in g.action_events


def test_running_event_is_saved_and_restored():
    g = rich()
    g.hire("aufguss")
    assert g.hold_event()
    run(g, 100)
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert g2.boost == g.boost and g2.boost["ticks"] == const.EVENT_TICKS - 100
    assert g2.arrival_rate() == g.arrival_rate() and g2.event_wait == g.event_wait
    run(g2, const.EVENT_TICKS)
    assert g2.boost is None or g2.boost["name"] != "aufguss"


def test_old_save_without_event_field_still_loads_and_bad_event_is_rejected():
    g = G(1)
    data = g.to_dict()
    del data["boost"]
    assert Game.from_dict(data) is not None and Game.from_dict(data).boost is None
    for bad in ({"name": "x", "ticks": 5, "arrival": 1.5, "quality": 0.0},
                {"name": "tv", "ticks": -1, "arrival": 1.5, "quality": 0.0},
                {"name": "tv", "ticks": 5, "arrival": 99, "quality": 0.0}, "tv", 3):
        data["boost"] = bad
        assert Game.from_dict(data) is None


def test_customers_who_could_not_check_in_do_not_count_for_ranking():
    g = G(1)
    g.fire("front")
    g.world.by_id[RECEPTION].occupants[0] = object()  # 受付がふさがったまま
    run(g, MONTH * 2)
    assert g.stats["served"] > 0 and len(g.reviews) == g.stats["served"]  # 口コミは残る
    assert set(g.reviews) == {const.UNPAID_STARS}
    assert g.season_served == 0 and g.season_happy == 0


def test_chair_goal_needs_a_bigger_rest_area_anywhere():
    g = G(1)
    g.demolish(REST)                           # こわしただけでは達成にならない
    run(g, const.GOAL_CHECK_TICKS + 1)
    assert g.goal == 0 and g.funds <= const.START_FUNDS
    g.funds = 200_000_000
    add(g, "rest", w=4, d=3, side="down")      # 別の場所に広く建て直してもよい
    run(g, const.GOAL_CHECK_TICKS + 1)
    assert g.goal >= 1


def test_demolish_is_free_even_in_debt():
    g = G(1)
    g.funds = -1
    assert g.demolish(REST) and g.room(REST) is None and g.funds == -1


def test_pc_save_files_roundtrip(tmp_path, monkeypatch):
    import device
    monkeypatch.setattr(device, "js", None)
    monkeypatch.setattr(device, "_data_dir", lambda: str(tmp_path))
    assert device.load() is None
    assert device.load_meta() == {"best_rank": const.START_RANK, "cleared": [], "bgm": True, "se": True, "tutorial": None,
                                  "achievements": [], "review": [], "awake": False, "guide": False, "slot": 0}
    g = rich(2)
    run(g, MONTH + 3)
    device.save(g.to_dict())
    device.save_meta({"best_rank": 12, "cleared": ["tokyo", "nowhere"], "bgm": False, "se": True,
                      "achievements": ["tiny", "no_such", "first_hat"], "review": ["year", "x"]})
    assert Game.from_dict(device.load()).to_dict() == g.to_dict()
    assert device.load_meta() == {"best_rank": 12, "cleared": ["tokyo"], "bgm": False, "se": True, "tutorial": None,
                                  "achievements": ["first_hat", "tiny"], "review": ["year"], "awake": False, "guide": False, "slot": 0}
    device.save_meta({"awake": True})                       # 画面を消さない設定（True のときだけオン）
    assert device.load_meta()["awake"] is True
    device.save_meta({"best_rank": 12, "awake": "yes"})
    assert device.load_meta()["awake"] is False
    assert device.set_keep_awake(True) is False and device.awake_on   # PC では覚えるだけ
    device.set_keep_awake(False)
    device.clear_save()
    assert device.load() is None and device.load_meta()["best_rank"] == 12
    (tmp_path / (device.SAVE_KEY + ".json")).write_text("こわれたデータ", encoding="utf-8")
    assert device.load() is None


def test_three_save_slots_are_kept_apart(tmp_path, monkeypatch):
    """セーブの枠は 3 つ。1 つめは昔からの保存先（古いセーブがそのまま読める）。消すのは選んだ枠だけ。"""
    import device
    monkeypatch.setattr(device, "js", None)
    monkeypatch.setattr(device, "_data_dir", lambda: str(tmp_path))
    assert device.SLOTS == 3 and device.slot_key(0) == device.SAVE_KEY
    assert len({device.slot_key(i) for i in range(device.SLOTS)}) == 3
    games = [Game(location=k) for k in ("tokyo", "city", "tokyo")]
    device.save(games[0].to_dict())                          # 枠のない頃のセーブ → 1 つめの枠
    for i in (1, 2):
        device.save(games[i].to_dict(), device.slot_key(i))
    assert [Game.from_dict(device.load(device.slot_key(i))).location for i in range(3)] == ["tokyo", "city", "tokyo"]
    device.clear_save(1)
    assert [device.load(device.slot_key(i)) is None for i in range(3)] == [False, True, False]
    device.clear_save()                                      # 引数なしは 1 つめ
    assert [device.load(device.slot_key(i)) is None for i in range(3)] == [True, True, False]
    for bad, want in ((2, 2), (3, 0), (-1, 0), ("1", 0), (True, 0), (None, 0)):  # さいごに遊んだ枠は、確かめて読む
        device.save_meta({"slot": bad})
        assert device.load_meta()["slot"] == want


def test_app_saves_also_go_to_the_backup(monkeypatch):
    """アプリでは、セーブを localStorage のほかに控え（saunaBackup）にも書く。消すときは控えも消す。"""
    import device
    calls, ls = [], {}

    class Backup:
        def set(self, key, raw):
            calls.append(("set", key, raw))

        def remove(self, key):
            calls.append(("remove", key))

    class LS:
        def getItem(self, key):
            return ls.get(key)

        def setItem(self, key, raw):
            ls[key] = raw

        def removeItem(self, key):
            ls.pop(key, None)

    fake = type("JS", (), {"localStorage": LS(), "window": type("W", (), {"saunaBackup": Backup()})()})()
    monkeypatch.setattr(device, "js", fake)
    device.save({"a": 1}, device.slot_key(1))
    assert calls == [("set", device.slot_key(1), json.dumps({"a": 1}))] and device.load(device.slot_key(1)) == {"a": 1}
    device.clear_save(1)
    assert calls[-1] == ("remove", device.slot_key(1)) and device.load(device.slot_key(1)) is None
    fake.window = object()                                   # 控えがなくても（ブラウザの古いページ）、セーブはできる
    device.save({"b": 2})
    assert device.load() == {"b": 2}


def test_memories_can_be_erased_except_live_shops(monkeypatch):
    """思い出は 2 回押して消せる。いま枠にあるお店の思い出は消せない。"""
    import view.memories as vm
    clock = type("P", (), {"frame_count": 100})()
    monkeypatch.setattr(vm, "px", clock)
    m = vm.Memories(256, 512, None, None, [{"id": "a"}, {"id": "b"}, {"id": "c"}], live=["a"])
    mid = lambda r: (r[0] + r[2] // 2, r[1] + r[3] // 2)  # noqa: E731
    erase, nxt = mid(m._buttons()["erase"]), mid(m._buttons()["next"])
    assert not m.can_erase()
    m.tap(*erase), m.tap(*erase)                             # 営業中のお店: 押しても消えない
    assert len(m.entries) == 3 and not m.changed
    m.tap(*nxt)
    assert m.can_erase() and m.tap(*erase) is False and len(m.entries) == 3   # 1 回めは確かめるだけ
    m.tap(*nxt), m.tap(*erase)                               # めくったら、確かめからやり直し
    assert len(m.entries) == 3
    m.tap(*erase)
    assert [e["id"] for e in m.entries] == ["a", "b"] and m.changed and m.page == 1
    m.tap(*erase)
    clock.frame_count += vm.CONFIRM_FRAMES                   # 時間がたったら、確かめからやり直し
    m.tap(*erase)
    assert len(m.entries) == 2
    m.tap(*erase)
    assert [e["id"] for e in m.entries] == ["a"] and m.page == 0


def test_contact_opens_line_only_with_https(monkeypatch):
    """お問い合わせ: https のアドレスだけ開く。アドレスが決まるまで（空のあいだ）は、ボタンを出さない。"""
    import device
    opened = []
    fake = type("JS", (), {"window": type("W", (), {"saunaOpenUrl": lambda self, url: opened.append(url) or True})()})()
    monkeypatch.setattr(device, "js", fake)
    assert device.open_url("https://lin.ee/abc") is True and opened == ["https://lin.ee/abc"]
    for bad in ("", None, "http://lin.ee/abc", "line://ti/p/abc", "javascript:alert(1)"):
        assert device.open_url(bad) is False
    assert opened == ["https://lin.ee/abc"]
    fake.window = object()                                   # 古いページ（窓口がない）でも落ちない
    assert device.open_url("https://lin.ee/abc") is False

    from view.manage import Manage
    m = Manage.__new__(Manage)
    m.lay = type("L", (), {"ox": 0})()
    m.contact_result = None
    calls = []
    monkeypatch.setattr(device, "open_url", lambda url: calls.append(url) or True)
    r = m._other_buttons()["contact"]
    monkeypatch.setattr(const, "CONTACT_LINE_URL", "")
    m._tap_other(r[0] + 2, r[1] + 2)
    assert calls == [] and m.contact_result is None          # アドレスが空: 押しても何も起きない
    monkeypatch.setattr(const, "CONTACT_LINE_URL", "https://lin.ee/abc")
    m._tap_other(r[0] + 2, r[1] + 2)
    assert calls == ["https://lin.ee/abc"] and m.contact_result is True


def test_slot_screen_taps(monkeypatch):
    """枠えらび: うまった枠は「つづける」、あいた枠は「はじめる」。閉店は 2 回押して確定。"""
    from view.slots import Slots, CONFIRM_FRAMES
    monkeypatch.setattr("view.slots.px", type("P", (), {"frame_count": 100})())
    import view.slots as vs
    s = Slots(256, None, [{"name": "A"}, None, {"name": "C"}], current=2)
    mid = lambda r: (r[0] + r[2] // 2, r[1] + r[3] // 2)  # noqa: E731
    assert s.tap(*mid(s._play(0))) == ("play", 0)
    assert s.tap(*mid(s._play(1))) == ("new", 1)
    assert s.tap(*mid(s._erase(1))) is None                  # あいた枠に「閉店」はない
    assert s.tap(*mid(s._erase(2))) is None                  # 1 回めは確かめるだけ
    assert s.tap(*mid(s._erase(0))) is None                  # ほかの枠を押したら、そちらの確かめに変わる
    assert s.tap(*mid(s._erase(0))) == ("erase", 0)
    assert s.tap(*mid(s._erase(2))) is None
    vs.px.frame_count += CONFIRM_FRAMES                      # 時間がたったら、確かめからやり直し
    assert s.tap(*mid(s._erase(2))) is None
    assert s.tap(*mid(s._back())) == "back"


# --- M9: ムシュラン -------------------------------------------------------
from sim import judging  # noqa: E402


def test_five_judges_visit_once_each_and_judging_comes_in_november():
    g = G(11)
    seen = []
    for _ in range(MONTH * const.JUDGING_MONTH):
        g.step()
        seen += [e for e in g.events if e[0] in ("inspector", "judging")]
    kinds = [e[0] for e in seen]
    assert kinds.count("inspector") == len(judging.JUDGES) == const.INSPECTOR_VISITS
    assert kinds[-1] == "judging" and kinds.count("judging") == 1
    r = g.judgments[0]
    assert r["year"] == 1 and r["visits"] == len(judging.JUDGES)
    assert set(r["scores"]) == set(judging.ASPECTS)
    assert [p["judge"] for p in r["panel"]] == list(judging.JUDGE_KEYS)
    assert 0 <= r["hats"] <= 3 and g.visits == []
    assert r["rank"] == judging.national_rank(r["total"]) and r["selected"] == (r["rank"] <= const.SELECT_COUNT)
    assert sorted(g.inspection_order) == sorted(judging.JUDGE_KEYS)
    assert g.years_left == const.DEADLINE_YEARS - 1


def test_each_judge_follows_their_own_route():
    from sim.customer import Customer
    import random
    kinds = {"sauna", "water", "rest", "bath", "open_bath", "restaurant", "shop", "lounge"}
    routes = {}
    for spec in judging.JUDGES:
        cu = Customer(random.Random(1), spec["ctype"], kinds, inspector=spec["key"])
        assert cu.skill == spec["skill"] and cu.inspector == spec["key"]
        routes[spec["key"]] = cu.steps
    assert routes["hot"] == ["reception"] + ["warm", "water", "rest"] * const.INSPECTOR_SETS
    assert {"bath", "open_bath"} <= set(routes["yu"])
    assert "restaurant" in routes["meshi"] and "shop" in routes["mono"]


def _visit(**scores):
    out = dict.fromkeys(judging.VISIT_ASPECTS, 0.0)
    out.update(scores)
    return out


def test_panel_decides_hats_by_the_middle_judge(monkeypatch):
    assert [judging.hats(s) for s in (0, 69, 70, 82, 92, 100)] == [0, 0, 1, 2, 3, 3]
    g = rich()
    g.month = 12  # 1 年目の発表
    full = dict.fromkeys(judging.VISIT_ASPECTS, 20.0)
    visits = [dict(full, judge=k) for k in judging.JUDGE_KEYS]
    r = judging.judge(g, visits)
    assert {"stove", "cold", "towel", "bath", "food", "goods", "hosp", "fun", "rookie"} <= set(r["awards"])
    assert r["scores"]["character"] == judging.character(g)
    assert all(p["points"] == judging.JUDGE_POINTS for p in r["panel"])
    # サウナだけの店: 湯・食・物の審査員は専門の設備がないので 2 個までしか推さない（3 個には幅が要る）
    monkeypatch.setattr(judging, "character", lambda game: 15)  # 個性の強い店
    sauna_only = [dict(_visit(heat=20, cold=20, rest=20, hosp=20, fun=20, place=20), judge=k) for k in judging.JUDGE_KEYS]
    r2 = judging.judge(g, sauna_only)
    panel = {p["judge"]: p for p in r2["panel"]}
    assert panel["hot"]["hats"] == 3 and panel["totonoi"]["hats"] == 3
    assert all(panel[k]["hats"] == judging.JUDGE_CAP for k in ("yu", "meshi", "mono"))
    assert panel["meshi"]["comment"] == ["none", "food"]
    assert r2["hats"] == judging.JUDGE_CAP
    # 食事処があるのに料理がまずい → 食の審査員は低く推す。真ん中の数がハットになる
    add(g, "restaurant")
    r3 = judging.judge(g, [dict(v, food=0) for v in sauna_only])
    recommended = sorted(p["hats"] for p in r3["panel"])
    assert r3["hats"] == recommended[2] and min(recommended) < r3["hats"]
    assert judging.judge(g, [])["hats"] == 0  # 審査員が来なかった年は 0 点


def test_judges_comment_on_what_they_care_about():
    g = rich()
    g.month = 12
    add(g, "restaurant")
    visits = [dict(_visit(food=2, place=20, bath=20, rest=20, hosp=20), judge="meshi")]
    panel = {p["judge"]: p for p in judging.judge(g, visits)["panel"]}
    assert panel["meshi"]["comment"] == ["low", "food"]   # 料理がもう一歩
    assert panel["hot"]["comment"][0] == "absent"         # 来なかった審査員
    for key in judging.JUDGE_KEYS:
        assert key in text_ja.JUDGES


def test_character_rewards_signature_facilities_and_bold_settings():
    g = rich()
    base = judging.character(g)
    add(g, "loyly")
    g.change("sauna_temp", 3)                  # 全室 96℃
    g.water_temp = 14
    assert judging.character(g) == base + 5 + 2 + 2 + 1  # 施設の種類が 5 つになった 1 点も


def test_ending_after_five_judgments_and_play_continues():
    g = G(3)
    events = []
    for year in range(const.DEADLINE_YEARS + 1):
        g.month = 12 * (year + 1)
        g.events.clear()
        g._close_year()
        events += g.events
    assert len(g.judgments) == const.DEADLINE_YEARS + 1
    endings = [e for e in events if e[0] == "ending"]
    assert len(endings) == 1 and g.ending == endings[0][3] in judging.ENDINGS
    assert g.years_left == 0


def test_ending_branches():
    def res(h, selected=True):
        return {"hats": h, "selected": selected}
    assert judging.ending([res(0), res(3)], 0) == "legend"
    assert judging.ending([res(1)], 0) == "listed"
    assert judging.ending([res(3, False), res(0)], 0) == "listed"  # 選出とハット 3 個は同じ年に
    assert judging.ending([res(2, False)], 10) == "local"           # ハットがあっても選出されなければ
    assert judging.ending([res(0, False)], 10) == "local"
    assert judging.ending([res(0, False)], -10) == "struggle"
    crowd = dict(res(0, False), report={"guests": const.ENDING_POPULAR_GUESTS})
    assert judging.ending([crowd], 10) == "popular"                 # 賞はなくても、客がたくさん来た
    assert judging.ending([crowd], -10) == "struggle"               # 赤字なら人気店ではない
    assert judging.ending([crowd, res(1)], 10) == "listed"          # 選出のほうが上
    assert set(judging.ENDINGS) == set(text_ja.ENDINGS)


def test_national_rank_picks_eleven():
    assert judging.national_rank(100) == 1 and judging.national_rank(20) == const.NATION_FACILITIES
    ranks = [judging.national_rank(t) for t in range(20, 101)]
    assert ranks == sorted(ranks, reverse=True)
    assert judging.national_rank(78) > const.SELECT_COUNT >= judging.national_rank(81)


def test_awards_bring_more_customers_next_year():
    g = G(1)
    plain = g.arrival_rate()
    g.fame = judging.fame({"hats": 2, "awards": ["stove"]})
    assert g.arrival_rate() > plain


def test_judging_survives_save_and_old_saves_still_load():
    import json
    g = G(4)
    run(g, MONTH * 12 + 10)
    assert g.judgments
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert g2 is not None and g2.to_dict() == g.to_dict()

    for version in (5, 6, 7):                    # 前の版（間取りの決まりがちがう）は読まない
        assert Game.from_dict(dict(g.to_dict(), version=version)) is None

    bad = g.to_dict()
    bad["judgments"][0]["hats"] = 9
    assert Game.from_dict(bad) is None


def test_queues_stay_inside_the_building():
    g = G(3, "tokyo")
    for _ in range(MONTH * 6):
        g.step()
        right = loc.stairs_x(g.width)
        for fac in g.world.facilities:
            for i, _ in enumerate(fac.queue):
                x, _ = fac.wait_point(i, 60, right)
                assert 0 <= x <= right
        for cu in g.customers:
            if cu.state == "wait":
                assert cu.x <= right + 1


# --- M10・M11: 客層の方針・マナー・営業時間 ----------------------------
def _lean_to(g, hard):
    """店の温度を、ガチ勢寄り（熱いサウナ・冷たい水風呂）か、ビギナー寄り（ぬるめ）にする。"""
    for r in g.rooms:
        if r.get("temp") is not None:
            r["temp"] = 100 if hard else 80
    g.water_temp = 12 if hard else 20


def test_guest_lean_follows_what_the_shop_offers():
    """客層は、決めるものではなく、店の中身の結果: 熱いサウナと冷たい水風呂はガチ勢を、ぬるめとお風呂はビギナーを呼ぶ。"""
    g = G(1)
    assert g.guest_lean() == 0 and g.guest_lean_parts() == []                 # はじめの店（90℃・16℃）は、ふつう
    assert g.skill_mix() == list(const.POLICY_SKILLS[1])
    begin, hard = G(1), G(1)
    _lean_to(begin, False), _lean_to(hard, True)
    assert begin.guest_lean() < -const.LEAN_NAME and hard.guest_lean() > const.LEAN_NAME
    assert {k for k, _, _ in hard.guest_lean_parts()} == {"heat", "cold"}
    assert begin.skill_mix()[0] > g.skill_mix()[0] > hard.skill_mix()[0] and hard.skill_mix()[2] > g.skill_mix()[2]
    assert abs(sum(hard.skill_mix()) - 100) < 1e-9
    assert begin.arrival_rate() > hard.arrival_rate() and begin.arrival_rate() > g.arrival_rate()
    mild = G(1)                                                               # 少しのかたむきでは、客層は「ふつう」のまま
    mild.water_temp = 15
    assert 0 < mild.guest_lean() <= const.LEAN_NAME and mild.skill_mix() == g.skill_mix() and mild.arrival_rate() == g.arrival_rate()
    assert hard.fair_price("sauner") > g.fair_price("sauner") > begin.fair_price("sauner")
    assert hard.fair_price("family") == begin.fair_price("family")
    lean = hard.guest_lean()
    hard.toggle_rule("silent")                                                # 黙浴はガチ勢寄り、お風呂と食事処はビギナー寄り
    assert hard.guest_lean() > lean
    r = rich()
    base = r.guest_lean()
    x, side = r.find_space("bath")
    assert r.build("bath", 0, x, side) is not None and r.guest_lean() < base
    x, side = r.find_space("restaurant")
    low = r.guest_lean()
    assert r.build("restaurant", 0, x, side) is not None and r.guest_lean() < low
    r2 = rich()
    for room in r2.rooms:
        if room.get("temp") is not None:
            room["temp"] = 110
    r2.water_temp = 12
    r2.toggle_rule("silent")
    assert -1 <= r2.guest_lean() <= 1
    for key, _, _ in r.guest_lean_parts() + hard.guest_lean_parts():
        assert key in text_ja.LEAN_PARTS
    for g2 in (begin, hard):
        run(g2, MONTH * 3)
    skill = [sum(cu.skill for cu in g2.customers) / max(1, len(g2.customers)) for g2 in (begin, hard)]
    assert skill[1] > skill[0]                 # ガチ勢寄りの店にはガチ勢が多い
    assert hard.manners > begin.manners        # マナーも良い
    old = dict(hard.to_dict(), policy=0)       # 方針を決めていたころのセーブ: 方針は読まない
    assert Game.from_dict(old).guest_lean() == hard.guest_lean()


def test_rules_raise_manners_but_have_a_price():
    plain, strict = G(2), G(2)
    _lean_to(plain, False), _lean_to(strict, False)
    for rule in ("sign", "patrol", "silent"):
        strict.toggle_rule(rule)
    run(plain, MONTH * 2), run(strict, MONTH * 2)
    assert strict.manners > plain.manners + 20
    dirty = G(3)
    clean = G(3)
    clean.toggle_rule("patrol")                # 巡回にまわると掃除が遅くなる
    dirty.dirt = clean.dirt = 50.0
    dirty.customers = clean.customers = []
    dirty.hire("clean"), clean.hire("clean")
    dirty._step(), clean._step()
    assert clean.dirt > dirty.dirt


def test_bad_manners_make_the_shop_dirtier():
    good, bad = G(4), G(4)
    good.manners, bad.manners = 90.0, 20.0
    good.customers = bad.customers = []        # マナーを固定する
    from sim.customer import Customer
    import random
    for g in (good, bad):
        g.dirt = 0.0
        cu = Customer(random.Random(1), "sauner", g.world.kinds())
        cu.paid = True
        g._review(cu)
    assert bad.dirt > good.dirt


def test_self_loyly_with_bad_manners_breaks_stoves(monkeypatch):
    monkeypatch.setattr(const, "STOVE_BREAK", (0.0, 1.0, 80))
    g = rich()
    g.manners = 0.0
    fac = g.world.by_id[SAUNA]
    before = g.funds
    g._stove_breakdowns()
    assert fac.broken and g.funds < before and ("stove", SAUNA, 0, before - g.funds) in g.events
    assert g.world.pick(("sauna",)) is None    # 修理中は使えない
    g.rules["self_loyly"] = False
    g.world.by_id[SAUNA].broken = 0
    g._stove_breakdowns()
    assert not fac.broken                      # セルフロウリュ禁止なら壊れない


def test_late_hours_bring_workers_but_cost_more():
    day, night = G(5, "tokyo"), G(5, "tokyo")
    night.change_hours(2)
    assert night.demand()["worker"] > day.demand()["worker"] * 1.5
    day.hire("clean"), night.hire("clean")
    assert eco.monthly_costs(night)["wages"] > eco.monthly_costs(day)["wages"]
    for g in (day, night):
        g.staff["clean"]["morale"] = 70
        g._close_month()
    assert night.staff["clean"]["morale"] < day.staff["clean"]["morale"]


def test_noise_complaints_only_for_24h_in_the_city(monkeypatch):
    monkeypatch.setitem(const.NOISE_COMPLAINT, "chance", 1.0)
    city, tokyo = G(1, "city"), G(1, "tokyo")
    for g in (city, tokyo):
        g.change_hours(2)
        g._random_event()
    assert any(e[0] == "noise" for e in city.events) and not any(e[0] == "noise" for e in tokyo.events)


def test_policy_hours_and_rules_are_saved():
    g = G(1)
    g.change_hours(1), g.toggle_rule("silent")
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert (g2.hours, g2.rules["silent"]) == (1, True)
    bad = g.to_dict()
    bad["rules"] = {"sign": True}
    assert Game.from_dict(bad) is None


# --- M12: サウナ室のつくり込み（ストーブ・部屋ごとの温度）----------------
def test_each_sauna_room_has_its_own_temperature():
    g = rich()
    cool = add(g, "sauna", side="up")
    for _ in range(5):
        g.change_room_temp(SAUNA, 1)           # 100℃
        g.change_room_temp(cool, -1)           # 80℃
    assert (g.room(SAUNA)["temp"], g.room(cool)["temp"]) == (100, 80)
    hot_fac, cool_fac = g.world.by_id[SAUNA], g.world.by_id[cool]
    assert g.warm_match(hot_fac, 2) > g.warm_match(cool_fac, 2)   # ガチ勢は熱い部屋が合う
    assert g.warm_match(cool_fac, 0) > g.warm_match(hot_fac, 0)   # ビギナーはぬるい部屋
    assert g.room(WATER)["temp"] is None                           # 水風呂の温度は、部屋の外（water_temps）に持つ
    g.change("sauna_temp", 1)                  # 経営メニューの「サウナ」は全室をそろえる
    assert g.room(SAUNA)["temp"] == g.room(cool)["temp"] == 92


def test_customers_pick_the_room_that_suits_them():
    g = rich(2)
    cool = add(g, "sauna", side="up")
    for _ in range(5):
        g.change_room_temp(SAUNA, 1), g.change_room_temp(cool, -1)
    from sim.customer import Customer
    import random
    picks = {}
    for skill in (0, 2):
        cu = Customer(random.Random(1), "sauner", g.world.kinds())
        cu.skill, cu.step = skill, 2           # 受付・更衣室のつぎ = サウナ
        cu.next_step(g)
        picks[skill] = cu.facility.id
    assert picks == {0: cool, 2: SAUNA}


def test_stoves_trade_quality_for_cost():
    g = rich()
    fac = g.world.by_id[SAUNA]
    electric = g.warm_quality(fac)
    cost0 = energy_cost(g)
    assert g.next_stove(SAUNA) == "gas" and g.set_stove(SAUNA, "gas")
    assert energy_cost(g) < cost0         # ガスは光熱費が安い
    assert g.set_stove(SAUNA, "wood") and g.warm_quality(fac) < electric  # 世話をする人がいないと薪は質が落ちる
    g.hire("clean")
    assert g.warm_quality(fac) > electric
    assert eco.monthly_costs(g)["gas"] >= const.WOOD_FUEL_PER_CELL * 8  # 薪代（4×2 マス）
    before = g.funds
    assert g.set_stove(SAUNA, "stone") and g.funds == before - g.stove_cost(SAUNA, "stone")
    assert not g.set_stove(SAUNA, "stone") and not g.set_stove(WATER, "gas")


def test_gas_stove_means_no_loyly_and_stone_loyly_is_strongest():
    g = rich()
    g.hire("aufguss")
    fac = g.world.by_id[add(g, "loyly")]
    q = {}
    for stove in const.STOVES:
        g.set_stove(fac.id, stove)
        q[stove] = g.warm_quality(fac) - const.STOVE[stove]["quality"]
    assert q["stone"] > q["electric"] and q["gas"] < fac.quality  # ガスではロウリュできない


def test_old_rooms_without_stove_get_one():
    g = G(1)
    data = json.loads(json.dumps(g.to_dict()))
    for r in data["rooms"]:
        del r["stove"], r["temp"]
    g2 = Game.from_dict(data)
    assert g2 is not None and g2.room(SAUNA)["stove"] == "electric" and g2.room(SAUNA)["temp"] == g.sauna_temp
    assert g2.room(WATER)["stove"] is None
    bad = g.to_dict()
    bad["rooms"][0]["stove"] = "nuclear"
    assert Game.from_dict(bad) is None


def test_money_stays_whole_yen():
    g = rich()
    g.set_stove(SAUNA, "gas"), g.expand(SAUNA, "w"), g.set_stove(SAUNA, "stone")
    run(g, MONTH)
    assert type(g.funds) is int and type(g.stove_cost(SAUNA, "wood")) is int


def test_no_argument_hides_the_pyxel_module():
    """pyxel を px と呼ぶファイルで、引数にも px を使うと、pyxel のつもりで数字を見てしまう（はじめからで落ちた）。"""
    import ast
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent / "sauna_inc"
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        aliases = {a.asname for node in ast.walk(tree) if isinstance(node, ast.Import)
                   for a in node.names if a.name == "pyxel" and a.asname}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.Lambda)):
                names = {arg.arg for arg in node.args.args}
                assert not names & aliases, (path.name, getattr(node, "name", "lambda"), names & aliases)


# --- M13: ロゴとグッズ ----------------------------------------------------
def _shopper(g, ctype="sauner", skill=1):
    from sim.customer import Customer
    import random
    cu = Customer(random.Random(1), ctype, g.world.kinds())
    cu.skill = skill
    return cu


def test_brand_parts_cycle_and_are_saved():
    g = G(1)
    g.change_brand("mark", -1)
    assert g.brand["mark"] == len(const.LOGO_MARKS) - 1
    g.change_brand("name_b", 2)
    g.goods_auto["sticker"] = "high"
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert g2.brand == g.brand and g2.goods_auto == g.goods_auto
    bad = g.to_dict()
    bad["brand"] = dict(bad["brand"], color=99)
    assert Game.from_dict(bad) is None
    for key in const.GOODS_ORDER:
        assert key in text_ja.GOODS_NAMES
    assert len(text_ja.NAME_A) == len(text_ja.NAME_B) == 6 and len(text_ja.LOGO_MARKS) == len(const.LOGO_MARKS)


# --- M15: ライバル店 ------------------------------------------------------
from sim import rivals  # noqa: E402


def test_every_stage_has_rivals_with_names():
    for stage in loc.ORDER:
        roster = rivals.roster(stage)
        assert 2 <= len(roster) <= 3
        for spec in roster:
            assert spec["key"] in text_ja.RIVALS and len(spec["scores"]) == len(judging.ASPECTS)


def test_rivals_are_judged_with_us_and_grow_each_year():
    g = G(1, "tokyo")
    g.month = 12
    g._close_year()
    first = g.judgments[-1]["rivals"]
    assert [r["key"] for r in first] == [s["key"] for s in rivals.roster("tokyo")]
    for month in (24, 36):  # 2 年たつと、伸びる観点が 2 点上がる
        g.month = month
        g._close_year()
    second = g.judgments[-1]["rivals"]
    assert all(b["total"] >= a["total"] for a, b in zip(first, second))
    assert any(b["total"] > a["total"] for a, b in zip(first, second))


def _force(monkeypatch, action, index=0):
    monkeypatch.setattr(rivals, "ACTION_CHANCE", 1.0)
    monkeypatch.setattr(rivals, "ACTIONS", (action,))


def test_rival_renewal_raises_their_score(monkeypatch):
    _force(monkeypatch, "renew")
    g = G(1, "city")
    before = rivals.results("city", 1, g.rival_bonus)
    g._rival_moves()
    after = rivals.results("city", 1, g.rival_bonus)
    gained = sum(sum(r["scores"].values()) for r in after) - sum(sum(r["scores"].values()) for r in before)
    assert gained == rivals.RENEW_GAIN and sum(r["total"] for r in after) >= sum(r["total"] for r in before)
    assert any(e[0] == "rival" and e[3] == "renew" for e in g.events)


def test_rival_event_and_branch_take_customers(monkeypatch):
    g = G(1, "city")
    base = g.arrival_rate()
    _force(monkeypatch, "event")
    g._rival_moves()
    assert g.boost["name"] == "rival" and g.arrival_rate() < base
    g.boost = None
    _force(monkeypatch, "branch")
    for _ in range(20):
        g._rival_moves()
    assert g.pressure == rivals.PRESSURE_MIN and g.arrival_rate() < base


def test_rivals_poach_unhappy_staff(monkeypatch):
    _force(monkeypatch, "poach")
    g = G(1, "city")
    g.hire("clean")
    g.staff["clean"]["morale"] = 90
    g._rival_moves()
    assert g.staff["clean"] is not None        # やる気が高ければ引き抜かれない
    g.staff["clean"]["morale"] = 10
    g._rival_moves()
    assert g.staff["clean"] is None and any(e[3] == "poach" for e in g.events)


def test_rivals_are_saved_and_old_saves_get_them():
    g = G(1, "mountain")
    g.rival_bonus[0]["heat"] = 4
    g.pressure = 0.9
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert g2.rival_bonus == g.rival_bonus and g2.pressure == 0.9
    old = g.to_dict()
    del old["rival_bonus"], old["pressure"]
    g3 = Game.from_dict(old)
    assert len(g3.rival_bonus) == len(rivals.roster("mountain")) and g3.pressure == 1.0


# --- お金の桁（実物に合わせる）-------------------------------------------
def test_wages_follow_hours_worked():
    from sim.economy import monthly_wage
    assert monthly_wage(1_200, 0) == 1_200 * 12 * 30          # 〜22 時: 1 日 12 時間
    late = monthly_wage(1_200, 1)
    assert late == round(1_200 * 30 * (12 + 4 * 1.25))        # 深夜 4 時間は 25% 増し
    allday = monthly_wage(1_200, 2)
    assert allday == round(1_200 * 30 * (17 + 7 * 1.25)) and allday > 2 * monthly_wage(1_200, 0)


def test_hourly_wage_depends_on_stage_and_level():
    tokyo, mountain = G(1, "tokyo"), G(1, "mountain")
    assert tokyo.staff["front"]["wage"] == loc.STAGES["tokyo"]["wage"]
    assert tokyo._ask(1) > mountain._ask(1) and tokyo._ask(3) > tokyo._ask(1)


def test_money_is_in_real_yen():
    g = G(1, "tokyo")
    costs = eco.monthly_costs(g)
    front = const.ROLE_CREW * 1_300 * 12 * 30                 # 受付（東京の時給、12 時間 × 30 日）
    attendants = 0.5 * 4 * 1_300 * 12 * 30                     # 4 部屋の係
    assert costs["wages"] == front + attendants
    cells = sum(r["w"] * min(r["d"], const.ROOM_D) for r in g.rooms)  # 家賃は借りている広さに比例（更衣室も奥行き 3 で数える）
    base = round(loc.STAGES["tokyo"]["rent"] * g.width / loc.STAGES["tokyo"]["width"] / 1000) * 1000  # 基本は建物の幅に比例
    assert costs["rent"] == base + loc.STAGES["tokyo"]["rent_cell"] * cells
    assert 100_000 < costs["electric"] < 1_000_000
    run(g, MONTH)
    assert g.history[-1]["sales"]["bath"] % (g.price * const.GROUP) == 0  # 入浴料はグループの人数ぶん


def test_yen_is_easy_to_read():
    assert [text_ja.yen(v) for v in (800, 35_000, 12_500_000, -2_000_000, 150_000_000)] == \
        ["¥800", "3.5万円", "1,250万円", "-200万円", "1.5億円"]


def test_utilities_follow_size_hours_and_settings():
    g = rich()
    base = eco.monthly_costs(g)
    assert g.expand(REST, "w")                                 # 設備を大きくすると、契約 kW と使う量が増える
    bigger = eco.monthly_costs(g)
    assert bigger["electric"] > base["electric"] and bigger["repair"] > base["repair"]  # 保守も増える
    g.change_hours(2)                                          # 24 時間営業は使う時間が 2 倍
    allday = eco.monthly_costs(g)
    assert allday["electric"] > bigger["electric"] * 1.7
    kw, kwh, m3, wood = eco.energy(g)
    add(g, "bath")                                             # お風呂はガスを使う
    assert eco.energy(g)[2] > m3 and eco.monthly_costs(g)["gas"] > allday["gas"]


def test_rooms_wear_out_and_can_be_repaired(monkeypatch):
    g = rich()
    fac = g.world.by_id[SAUNA]
    q0 = fac.quality
    assert g.repair_cost(SAUNA) is None                         # 新しいうちは直すところがない
    fac.uses = 100
    g._wear_rooms()
    assert g.room(SAUNA)["wear"] == const.WEAR_PER_MONTH + const.WEAR_PER_USE * 100
    assert fac.quality < q0                                     # 傷むと質が下がる
    cost = g.repair_cost(SAUNA)
    before = g.funds
    assert g.repair(SAUNA) and g.funds == before - cost and g.room(SAUNA)["wear"] == 0
    assert fac.quality == q0
    monkeypatch.setattr(const, "WEAR_BREAK", (0, 1))            # 傷みきった部屋は故障する
    g.room(SAUNA)["wear"] = 99.0
    g._wear_rooms()
    assert g.world.by_id[SAUNA].broken and any(e[0] == "worn" for e in g.events)


def test_repairs_show_up_in_the_monthly_accounts():
    g = G(1)
    g.funds = 10_000_000_000
    g.room(SAUNA)["wear"] = 50.0
    g._rooms_changed()
    cost = g.repair_cost(SAUNA)
    g.repair(SAUNA)
    run(g, MONTH)
    assert g.history[-1]["costs"]["repair"] >= cost


def test_hospitality_and_fun_come_from_the_visit():
    from types import SimpleNamespace
    g = rich()

    def guest(wait, fun):
        return SimpleNamespace(sets_log=[], bath_log=[], bathed=set(), meal_quality=0.0, shopped=None,
                               unhappy=0.0, inspector="hot", wait_ticks=wait, fun=fun)
    calm, crowded = judging.visit(guest(0, 0.0), g), judging.visit(guest(const.HOSP_WAIT, 1.0), g)
    assert calm["hosp"] > crowded["hosp"]                 # 待たされるほど接客の点が下がる
    assert calm["fun"] == 0 and crowded["fun"] == const.ASPECT_MAX
    g.staff["front"] = g._new_staff(3, 1_500)
    assert judging.visit(guest(0, 0.0), g)["hosp"] > calm["hosp"]  # 受付スタッフがいると上がる
    assert {"hosp", "place"} <= set(calm["seen"]) and "fun" not in calm["seen"]  # 何も楽しまなかった
    assert "fun" in crowded["seen"]


def test_mountain_yard_is_outdoor_with_tent_sauna():
    g = rich()                                  # 山あい
    assert g.buildable("tent") and not G(1, "tokyo").buildable("tent")
    assert g.find_space("tent", side="up") is None       # テントは屋外（1 階の手前）だけ
    tent = add(g, "tent", side="down")
    assert g.room(tent)["stove"] == "wood" and g.next_stove(tent) is None
    assert not g.set_stove(tent, "electric")
    assert g.find_space("rest", side="up") is None       # 外気浴も屋外だけ
    inside, outside = add(g, "indoor_rest", side="up"), add(g, "rest", side="down")
    q_in, q_out = g.world.by_id[inside].quality, g.world.by_id[outside].quality
    assert q_out == pytest.approx(fa.quality("rest", 1) + const.OUTDOOR_QUALITY["rest"]) and q_out > q_in  # 森の外気浴
    city_rest = next(f for f in G(1, "city").world.facilities if f.kind == "rest")
    assert city_rest.open and not city_rest.outdoor      # 坪庭は屋外だが、森の上乗せはない
    base = judging.character(G(1))
    assert judging.character(g) >= base + 3 + 2   # テントサウナと森の外気浴は個性（前の呼び名は革新）


def test_building_starts_small_and_extends_to_the_right():
    g = G(1, "tokyo")
    start = loc.STAGES["tokyo"]["start"]
    assert g.width == start and max(r["x"] + r["w"] for r in g.rooms) <= g.width
    rent0 = g.rent
    cost = g.extend_cost()
    assert cost == loc.STAGES["tokyo"]["extend"] * const.EXTEND_STEP
    g.funds = cost - 1
    assert not g.extend()                       # お金が足りない
    g.funds = 10_000_000_000
    assert g.extend() and g.width == start + const.EXTEND_STEP
    assert g.rent > rent0                       # 建物が広いほど家賃の基本が上がる
    while g.extend():
        pass
    assert g.width == loc.STAGES["tokyo"]["width"] and g.extend_cost() is None
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert g2.width == g.width


def test_pack_stages_need_a_purchase(monkeypatch):
    """追加パックのステージ: 受賞の順番に関係なく、パックを買っていれば遊べる。"""
    stages = dict(loc.STAGES, onsen=dict(loc.STAGES["mountain"], pack="onsen", scene="mountain"))
    monkeypatch.setattr(loc, "STAGES", stages)
    monkeypatch.setattr(loc, "ORDER", tuple(stages))
    monkeypatch.setattr(loc, "PACKS", {"onsen": dict(product="test.onsen")})
    monkeypatch.setattr(rivals, "RIVALS", dict(rivals.RIVALS, onsen=rivals.RIVALS["mountain"]))  # ライバルも中身の一部
    assert loc.lock_reason("onsen", []) == "purchase"
    assert loc.lock_reason("onsen", [], owned={"onsen"}) is None
    assert loc.lock_reason("city", [], owned={"onsen"}) == "clear"   # 本編の順番はそのまま
    assert loc.lock_reason("mountain", ["city"]) is None
    assert Game(1, "onsen").width == loc.STAGES["mountain"]["start"]  # 追加ステージでも遊べる


def test_store_window_is_empty_without_a_plugin():
    import device
    assert device.owned_packs() == frozenset()
    assert not device.request_purchase("nothing") and not device.restore_purchases()


def test_share_text_and_png():
    import io
    from PIL import Image
    from view import share as sharev
    g = G(1)
    text = sharev.share_text(g, "湖畔のサウナ")
    assert "湖畔のサウナ" in text and "#THESAUNA" in text and "★" in text   # 発表の前は ★評価
    g.judgments.append({"year": 1, "rank": 7, "selected": True, "hats": 2, "awards": []})
    assert "全国7位" in sharev.result_text(g) and "ハット2個" in sharev.result_text(g)
    raw = b"".join(b"\x00" + bytes([255, 0, 0]) * 3 for _ in range(2))  # 3×2 の赤
    im = Image.open(io.BytesIO(sharev.encode_png(3, 2, raw)))
    assert im.size == (3, 2) and im.convert("RGB").getpixel((2, 1)) == (255, 0, 0)


def test_shop_name_is_typed_or_built_from_parts():
    from view import iso as isov
    g = G(1, "city")
    assert isov.store_name(g) == "街の湯"                     # 地方都市の開業時の名前
    assert g.rename("  サウナ\n大好き屋さん！！！！！  ") == "サウナ大好き屋さん！"[:const.NAME_MAX]
    assert isov.store_name(g) == g.shop_name
    g.change_brand("name_a", 1)                                # 店名の部品を変えたら、部品の名前にもどる
    assert g.shop_name == "" and isov.store_name(g) != "街の湯"
    assert g.rename("森の\u3000ととのい湯") == "森の\u3000ととのい湯"  # 全角の空白は残す
    g.rename("ととのい湯")
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert g2.shop_name == "ととのい湯"
    bad = g.to_dict()
    bad["shop_name"] = "x" * (const.NAME_MAX + 1)
    assert Game.from_dict(bad) is None
    old = g.to_dict()
    del old["shop_name"]                                       # 名前の入力ができる前のセーブ
    assert Game.from_dict(old).shop_name == ""


def test_typed_names_drop_letters_the_font_lacks(monkeypatch):
    import os
    from view import naming
    monkeypatch.chdir(os.path.join(os.path.dirname(__file__), "..", "sauna_inc"))
    monkeypatch.setattr(naming, "_GLYPHS", None)
    assert naming.fit_font("湖畔のサウナ") == ("湖畔のサウナ", False)
    assert naming.fit_font("サウナ🔥") == ("サウナ", True)       # 絵文字はフォントにない


def test_pay_popup_shows_one_guest_price():
    """資金にはグループ（GROUP 人）ぶん入るが、画面の「＋」には 1 人が払う額を出す。"""
    g = G(1)
    before = g.funds
    g.pay(g.price * const.GROUP, 0, 0, "bath", g.price)
    assert g.funds - before == g.price * const.GROUP
    assert ("pay", 0, 0, g.price) in g.events


def test_licenses_text_has_pyxel_mit_and_wraps():
    import os
    from view import licenses
    path = os.path.join(os.path.dirname(__file__), "..", "sauna_inc", "assets", "licenses.txt")
    text = licenses.load(path)
    assert "Copyright (c) 2018-2026 Takashi Kitao" in text and "MIT License" in text
    assert "Permission is hereby granted, free of charge" in text and "Drifty Co." in text
    lines = licenses.wrap("あいうえお" * 10 + "\nabc", 20)
    assert all(licenses._width(line) <= 20 for line in lines) and lines[-1] == "abc"


def test_tutorial_steps_advance_on_the_asked_action():
    """研修: 頼んだ操作ができたら次の章へ。説明の章は時間を止める。"""
    from types import SimpleNamespace
    from view import tutorial as tv
    g = G(1)
    view = SimpleNamespace(game=g, focus=SimpleNamespace(is_open=False), speed_index=0,
                           manage=SimpleNamespace(is_open=False, tab=0))
    tut = tv.Tutorial(view, tv.KEYS.index("guest"))
    assert not tut.pausing
    tut.update(view)
    assert tut.key == "guest"                      # まだタップしていない
    view.focus.is_open = True
    tut.update(view)
    assert tut.key == "totonou" and tut.pausing    # 説明の章は時間を止める
    tut.advance(view)
    assert tut.key == "expand"
    g.funds = 10**10
    g.expand(REST, "w")
    tut.update(view)
    assert tut.key == "staff"
    g.staff["clean"] = g._new_staff(1, 1_000)
    tut.update(view)
    assert tut.key == "end" and tut.pausing
    tut.advance(view)
    assert tut.done and not tut.pausing
    again = tv.Tutorial(view, tv.KEYS.index("expand"))  # もうやとっていれば、スタッフの章は飛ばす
    again.advance(view)
    assert again.key == "end"
    assert set(text_ja.TUTORIAL) == set(tv.KEYS)
    for key in tv.KEYS:
        assert len(text_ja.TUTORIAL[key]) == 2


def test_tutorial_has_the_player_build_the_water_bath():
    """研修を受けると、開業時の水風呂をとりのぞいて（工事費はもどす）自分で建ててもらう。
    とばした・途中でやめたときは、もとの場所にもどす。やり直し（replay）ではとりのぞかない。"""
    from types import SimpleNamespace
    from view import tutorial as tv
    from sim import facilities as fa
    for stage in ("tokyo", "mountain", "city"):
        g = Game(seed=1, location=stage)
        funds, spot = g.funds, g.start_water()
        assert spot is not None
        view = SimpleNamespace(game=g, focus=SimpleNamespace(is_open=False), manage=SimpleNamespace(is_open=False))
        tut = tv.Tutorial(view, 0)
        tut.accept(view)                                         # 「受ける」
        assert "water" not in g.kinds and g.funds == funds + fa.build_cost("water", *spot[3:])
        for _ in range(3):
            tut.advance(view)
        assert tut.key == "water"
        tut.update(view)
        assert tut.key == "water"                                # 建てるまで進まない
        tut.finish(view)                                         # 途中でやめた: もとの場所に建てなおす
        room = next(r for r in g.rooms if r["kind"] == "water")
        assert (room["floor"], room["x"], room["w"], room["d"]) == (spot[0], spot[1], spot[3], spot[4])
        assert g.funds == funds
    g = G(1)                                                     # 自分で建てたら次の章へ
    view = SimpleNamespace(game=g, focus=SimpleNamespace(is_open=False), manage=SimpleNamespace(is_open=False))
    tut = tv.Tutorial(view, 0)
    tut.accept(view)
    tut.index = tv.KEYS.index("water")
    x, side = g.find_space("water")
    assert g.build("water", 0, x, side) is not None
    tut.update(view)
    assert tut.key == "guest"
    g = G(1)                                                     # 水風呂のある店（やり直し・とばしたあと）は、この章を飛ばす
    view = SimpleNamespace(game=g, focus=SimpleNamespace(is_open=False), manage=SimpleNamespace(is_open=False))
    tut = tv.Tutorial(view, tv.KEYS.index("goal"), replay=True)
    g.demolish(next(r["id"] for r in g.rooms if r["kind"] == "water"))   # 水風呂なしに挑戦中でも、建てさせない
    tut.advance(view)
    assert tut.key == "guest"
    tut.finish(view)
    assert "water" not in g.kinds


def test_archive_keeps_one_entry_per_store_and_rebuilds_its_look():
    from sim import archive
    g = rich(1, "mountain")
    tent = add(g, "tent", side="down")
    g.rename("森の湯")
    e = archive.entry(g)
    assert e["name"] == "森の湯" and e["stage"] == "mountain" and not e["closed"]
    items = archive.merge([], e)
    g.month = 30
    items = archive.merge(items, archive.entry(g))          # 同じお店は書き直す
    assert len(items) == 1 and items[0]["year"] == g.year
    other = G(2, "tokyo")
    items = archive.merge(items, archive.entry(other))
    assert [i["id"] for i in items] == [other.store_id, g.store_id]  # 新しいものが先頭
    items = archive.close(items, g.store_id)
    assert items[1]["closed"]
    back = archive.rebuild(json.loads(json.dumps(items[1])))
    assert back is not None and back.width == g.width and back.room(tent)["kind"] == "tent"
    assert archive.rebuild({"stage": "nowhere"}) is None
    many = items
    for k in range(archive.MAX_ENTRIES + 5):
        many = archive.merge(many, dict(items[0], id=f"x{k}"))
    assert len(many) == archive.MAX_ENTRIES


def test_rooms_can_be_moved_for_a_fee():
    g = rich()
    run(g, MONTH // 3)                                   # お客さんが入っている
    room = g.room(SAUNA)
    w, d, level = room["w"], room["d"], room["level"]
    x = g.width - w
    assert not g.can_move(SAUNA, 4, "up")                # 水風呂とかさなる
    assert g.can_move(SAUNA, x, "up")
    before, cost = g.funds, g.move_cost(SAUNA)
    assert g.move_room(SAUNA, x, "up")
    room = g.room(SAUNA)
    assert (room["x"], room["w"], room["d"], room["level"]) == (x, w, d, level)
    assert g.funds == before - cost and cost >= const.MOVE_COST_MIN
    fac = g.world.by_id[SAUNA]
    assert fac.x == x and fac.used == 0
    served = g.stats["served"]
    run(g, MONTH * 2)                                    # 動かしても、お客さんは回り続ける
    assert g.stats["served"] > served or g.month_served > 0
    tent = add(g, "tent", side="down")
    assert not g.can_move(tent, 0, "up")                 # テントは屋外のまま


def test_scorecard_lists_weak_aspects_and_minus_items():
    from sim import scorecard, judging
    g = G(1)
    assert all(v is None for _, v in scorecard.aspects(g)) and scorecard.weakest(g) is None
    g.judgments.append({"year": 1, "scores": dict(dict.fromkeys(judging.ASPECTS, 15), food=3), "total": 60,
                        "hats": 0, "awards": [], "visits": 5})
    assert scorecard.weakest(g) == "food"
    g.review_keys = ["crowded"] * 6 + ["pricey"] * 2 + ["totonou"] * 2
    g.dirt, g.manners = 80, 30
    g.rooms[0]["wear"] = 70
    items = [k for k, _, _ in scorecard.minus(g)]
    assert items[0] == "dirt_now" and "crowded" in items and "worn" in items and "manners" in items
    assert len(items) <= 5
    for key in judging.ASPECTS:
        assert all(len(line) <= 18 for line in text_ja.SCORE_HINTS[key])
    for key in list(text_ja.MINUS_HINTS):
        assert key in text_ja.MINUS_LABELS or key in text_ja.COMMENTS


def test_ads_boost_the_right_channel_for_a_while():
    tokyo, mountain = rich(1, "tokyo"), rich(1, "mountain")
    assert tokyo.ad_effect("flyer") > 0 and mountain.ad_effect("flyer") == 0    # 山あいに通りすがりはいない
    assert mountain.ad_effect("sns") > tokyo.ad_effect("sns")                  # 山あいは SNS が効く
    g = tokyo
    base = g.arrival_rate()
    before, cost = g.funds, g.ad_cost("flyer")
    assert g.run_ad("flyer") and not g.run_ad("flyer")                          # 実施中は重ねられない
    assert g.funds == before - cost and g.arrival_rate() > base
    run(g, MONTH)
    assert g.history[-1]["costs"]["ads"] == cost                                # 決算に広告費
    assert "flyer" not in g.ads                                                 # 1 か月で切れる
    g.staff["clean"] = None
    g.candidates = {role: [] for role in const.STAFF_ROLES}
    assert g.run_ad("jobs")
    assert len(g.candidates["clean"]) == 2                                      # すぐ応募が来る
    assert Game.from_dict(json.loads(json.dumps(g.to_dict()))).ads == g.ads


def test_tv_cm_costs_100m_and_counts_as_an_achievement():
    from sim import achievements
    tokyo, mountain = rich(1, "tokyo"), rich(1, "mountain")
    assert tokyo.ad_cost("tv_cm") == mountain.ad_cost("tv_cm") == 100_000_000   # ステージの相場をかけない
    g = tokyo
    g.funds = 99_999_999
    assert not g.run_ad("tv_cm") and "tv_cm" not in achievements.check(g)       # 1 億円に届かないと出せない
    g.funds = 150_000_000
    base, effect = g.arrival_rate(), g.ad_effect("tv_cm")
    assert effect > g.ad_effect("flyer") and effect > g.ad_effect("magazine")   # ほかのどの宣伝よりも効く
    assert g.run_ad("tv_cm") and g.funds == 50_000_000 and g.arrival_rate() > base
    assert g.ads["tv_cm"] == 3 and "tv_cm" in achievements.check(g)
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.ads == g.ads and back.ever_tv_cm
    run(g, MONTH * 3)
    assert "tv_cm" not in g.ads and "tv_cm" in achievements.check(g)            # 切れても実績は残る
    old = g.to_dict()
    del old["ever_tv_cm"]                                                       # 前のセーブ（この項目がない）も読める
    assert Game.from_dict(json.loads(json.dumps(old))).ever_tv_cm is False


def test_tv_cm_for_a_whole_year_is_another_achievement():
    from sim import achievements
    g = rich(1, "tokyo")
    for month in range(12):                                                     # 3 か月ごとに打ち直して 1 年
        g.funds = 500_000_000
        if "tv_cm" not in g.ads:
            assert g.run_ad("tv_cm")
        assert "tv_cm_year" not in achievements.check(g)
        run(g, MONTH)
    assert g.tv_cm_streak == 12 and "tv_cm_year" in achievements.check(g)
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.tv_cm_year and back.tv_cm_streak == 12
    lazy = rich(2, "tokyo")                                                     # とちゅうで 1 か月あくと、数え直し
    for month in range(13):
        lazy.funds = 500_000_000
        if "tv_cm" not in lazy.ads and month != 6:
            assert lazy.run_ad("tv_cm")
        run(lazy, MONTH)
    assert not lazy.tv_cm_year and lazy.tv_cm_streak == 6


def _put(g, kind):
    x, side = g.find_space(kind)
    return g.build(kind, 0, x, side)


def test_steam_and_salt_saunas_are_for_beginners():
    from sim import achievements, judging
    g = rich(1, "tokyo")
    sauna = next(r for r in g.rooms if r["kind"] == "sauna")
    lean, supplies = g.guest_lean(), eco.monthly_costs(g)["supplies"]
    steam, salt = g.room(_put(g, "steam")), g.room(_put(g, "salt"))
    assert (steam["temp"], steam["stove"], salt["temp"], salt["stove"]) == (55, "boiler", 50, "boiler")
    assert g.guest_lean() == pytest.approx(lean + 2 * const.LEAN["mild"])       # 1 種類ごとにビギナー寄りへ
    assert ("mild", 2, 2 * const.LEAN["mild"]) in g.guest_lean_parts()
    assert eco.monthly_costs(g)["supplies"] == supplies + const.SALT_COST       # 塩代
    for room in (steam, salt):                                                  # 温度もストーブも変えられない
        fac = g.world.by_id[room["id"]]
        assert not g.change_room_temp(room["id"], 1) and g.next_stove(room["id"]) is None
        assert not g.set_stove(room["id"], "wood")
        assert g.warm_match(fac, 0) == 1.0 > g.warm_match(fac, 1) > g.warm_match(fac, 2)  # ビギナーほど合う
    hot = g.world.by_id[sauna["id"]]
    cool = g.world.by_id[steam["id"]]
    assert len(set(hot.heights)) > 1 and len(set(cool.heights)) == 1            # スチーム・塩は 1 段だけ（ドライはひな壇）
    xs, ys = sorted({x for x, _ in cool.spots}), sorted({y for _, y in cool.spots})
    inner = [(x, y) for x, y in cool.spots if xs[0] < x < xs[-1] and y != ys[0]]
    assert not inner and len(cool.spots) >= 6                                   # コの字: 奥の壁と左右の壁ぞいだけ（まん中は空き）
    assert g.warm_quality(cool) * g.warm_match(cool, 0) > g.warm_quality(hot) * g.warm_match(hot, 0)  # ビギナーはスチームへ
    assert g.warm_quality(cool) * g.warm_match(cool, 2) < g.warm_quality(hot) * g.warm_match(hot, 2)  # ガチ勢はドライへ
    g.change("sauna_temp", 1)                                                   # 全室まとめての温度でも動かない
    assert steam["temp"] == 55 and sauna["temp"] == const.START_SAUNA_TEMP + const.SAUNA_RANGE[2]
    assert "heat" in judging.offered(["reception", "steam"])
    run(g, MONTH - 1)                                                           # 客が入る（月末の前に数える）
    assert g.world.by_id[steam["id"]].uses + g.world.by_id[salt["id"]].uses > 0
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert [r["kind"] for r in back.rooms] == [r["kind"] for r in g.rooms]
    bad = g.to_dict()
    next(r for r in bad["rooms"] if r["kind"] == "steam")["temp"] = 90          # こわれたセーブは読まない
    assert Game.from_dict(json.loads(json.dumps(bad))) is None
    assert len(achievements._warm_rooms(g)) == 3


def test_steam_room_is_not_blamed_for_being_cool():
    g = rich(1, "tokyo")
    g.demolish(next(r for r in g.rooms if r["kind"] == "sauna")["id"])
    _put(g, "steam")
    used = 0
    for _ in range(3):
        run(g, MONTH - 1)
        used += g.world.by_id[g.rooms[-1]["id"]].uses
        run(g, 1)
    assert g.rooms[-1]["kind"] == "steam" and used > 20 and "sauna_cool" not in g.review_keys


def test_dry_sauna_can_be_converted_to_loyly():
    g = rich(1, "tokyo")
    room = next(r for r in g.rooms if r["kind"] == "sauna")
    rid = room["id"]
    assert g.upgrade(rid) and g.set_stove(rid, "wood") and g.change_room_temp(rid, 1)
    keep = {k: room[k] for k in ("x", "y", "w", "d", "level", "stove", "temp")}
    cost = g.convert_cost(rid)
    diff = (fa.build_cost("loyly", room["w"], room["d"]) - fa.build_cost("sauna", room["w"], room["d"])
            + fa.FACILITIES["loyly"]["up_cost"] - fa.FACILITIES["sauna"]["up_cost"])
    assert cost == round(diff * const.CONVERT_RATE, -4) > 0
    assert cost < fa.build_cost("loyly", room["w"], room["d"])                  # 建て直すより安い
    assert g.change_running(rid, "convert") is not None
    g.funds = cost - 1
    assert not g.convert(rid) and room["kind"] == "sauna"
    g.funds = cost
    seats = len(g.world.by_id[rid].spots)
    assert g.convert(rid) and g.funds == 0
    assert room["kind"] == "loyly" and {k: room[k] for k in keep} == keep       # 広さ・グレード・ストーブ・温度はそのまま
    fac = g.world.by_id[rid]
    assert fac.kind == "loyly" and len(fac.spots) == seats and "loyly" in g.kinds
    assert g.convert_cost(rid) is None and not g.convert(rid)                   # ロウリュサウナは、もう改修できない
    assert g.style_parts(rid) == const.STYLE_SETS["loyly"]                      # ロウリュのこだわりもえらべる
    assert Game.from_dict(json.loads(json.dumps(g.to_dict()))).room(rid)["kind"] == "loyly"


def test_premium_rooms_unlock_with_rating_and_single_bath_suits_gachi(monkeypatch):
    monkeypatch.setattr(const, "UNLOCK_RATING", {"loyly": 3.0, "single": 3.8})
    g = rich()
    assert not g.buildable("loyly") and g.find_space("loyly") is not None
    assert g.build("loyly", 0, *g.find_space("loyly")) is None          # まだ建てられない
    g.reviews, g.review_keys = [5] * 40, ["good"] * 40
    g._check_unlocks()
    assert g.buildable("loyly") and g.buildable("single") and "loyly" in g.unlocked
    assert ("unlock", 0, 0, "loyly") in g.events
    g.reviews = [1] * 40                                                 # 下がっても解放のまま
    assert g.buildable("loyly")
    single = add(g, "single")
    from sim.customer import Customer, _water_pref, _quality
    import random
    fac = g.world.by_id[single]
    water = g.world.by_id[WATER]
    gachi = _quality(*_water_pref(g, fac, 2)), _quality(*_water_pref(g, water, 2))
    beginner = _quality(*_water_pref(g, fac, 0)), _quality(*_water_pref(g, water, 0))
    assert gachi[0] > gachi[1] and beginner[0] < beginner[1]             # ガチ勢はシングル、ビギナーはふつう
    old = g.to_dict(); del old["unlocked"]
    assert set(Game.from_dict(old).unlocked) == set(const.UNLOCK_RATING)  # 古いセーブはぜんぶ解放


def test_items_need_their_room_and_add_small_bonuses():
    g = rich()
    assert g.item_cost("manga") is None                                   # 休憩ラウンジがない
    rest = g.world.by_id[REST]
    q = rest.quality
    before, cost = g.funds, g.item_cost("awning")
    assert g.buy_item("awning") and not g.buy_item("awning")              # 1 つだけ
    assert g.funds == before - cost
    assert rest.quality == pytest.approx(q + const.ITEMS["awning"]["quality"])
    assert g.buy_item("dryer") and g.item_points("hosp") == const.ITEMS["dryer"]["hosp"]
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert g2.items == g.items and g2.world.by_id[REST].quality == pytest.approx(rest.quality)
    for key in const.ITEMS:
        assert key in text_ja.ITEMS


def test_wash_area_comes_after_the_locker_and_keeps_the_shop_cleaner():
    from sim.customer import Customer
    import random
    g = rich()
    add(g, "wash")
    cu = Customer(random.Random(1), "sauner", g.world.kinds())
    assert cu.steps[:3] == ["reception", "locker", "wash"] and cu.steps[-1] == "locker"
    plain, washed = rich(), rich()
    a, b = Customer(random.Random(2), "sauner", plain.world.kinds()), Customer(random.Random(2), "sauner", plain.world.kinds())
    b.washed = True
    plain.dirt = washed.dirt = 0
    plain._review(a)
    washed._review(b)
    assert washed.dirt < plain.dirt


def test_todo_and_numbers():
    from sim import scorecard
    g = G(1)
    items = scorecard.todo(g)
    assert items and items[0][0] in ("goal", "minus")                  # 発表前は小目標
    g.dirt = 90
    assert scorecard.todo(g)[0][:2] == ("minus", "dirt_now")
    fac = g.world.by_id[SAUNA]
    fac.queue.extend([object(), object(), object()])
    assert ("crowded", "sauna", 3) in scorecard.todo(g)
    fac.queue.clear()
    nums = dict(scorecard.numbers(g))
    assert nums["profit"] is None and "funds" not in nums               # 決算の前。資金は上の帯にある
    run(g, MONTH)
    nums = dict(scorecard.numbers(g))
    assert nums["profit"] == g.history[-1]["profit"] and nums["per_day"] is not None


def test_loan_shark_only_when_the_bank_refuses_and_costs_a_lot():
    g = G(1)
    assert not g.bank_refuses() and not g.borrow_shark()
    while g.borrow():
        pass
    assert g.bank_refuses()
    before = g.funds
    assert g.borrow_shark() and g.funds == before + const.SHARK["unit"]
    for _ in range(20):
        g.borrow_shark()
    assert g.shark == const.SHARK["limit"]                      # 上限まで
    p, i = eco.shark_payment(g.shark)
    bp, bi = eco.loan_payment(g.shark)
    assert i == 2 * bi                                          # 銀行の 2 倍の利息
    shark = g.shark
    run(g, MONTH)
    assert g.shark == shark - p
    assert Game.from_dict(json.loads(json.dumps(g.to_dict()))).shark == g.shark


# --- 部屋ごとのこだわり（サウナ室・水風呂・休憩） ---------------------------------
class _Guest:
    def __init__(self, skill, ctype):
        self.skill, self.ctype = skill, ctype


def _room_of(g, kind):
    return next(r["id"] for r in g.rooms if r["kind"] == kind)


def test_each_room_kind_has_its_own_style_parts():
    g = G(1)
    assert g.style_parts(_room_of(g, "sauna")) == ("wood", "sound", "light", "aroma")
    assert g.style_parts(_room_of(g, "water")) == ("depth", "source", "flow")
    assert g.style_parts(_room_of(g, "rest")) == ("chair", "view")
    assert g.style_parts(_room_of(g, "reception")) == ()
    assert g.style(_room_of(g, "sauna")) == {"wood": "sugi", "sound": "silent", "light": "normal", "aroma": "none"}
    assert not g.set_style(_room_of(g, "water"), "sound", "tv")  # 水風呂にテレビは置けない


def test_tv_pleases_beginners_and_annoys_experts():
    g = G(1)
    sid = _room_of(g, "sauna")
    funds = g.funds
    assert g.set_style(sid, "sound", "tv") and g.funds == funds - const.STYLES["sound"]["tv"]["cost"]
    assert not g.set_style(sid, "sound", "tv")                   # 同じものは二度買わない
    gain, pain, fun = g.style_reaction(sid, _Guest(0, "bather"))
    assert gain > 0 and pain == 0 and fun > 0
    gain, pain, _ = g.style_reaction(sid, _Guest(2, "sauner"))
    assert pain > 0 and gain == 0


def test_view_options_depend_on_stage():
    rest = lambda g: _room_of(g, "rest")
    mountain, tokyo = G(1, "mountain"), G(1, "tokyo")
    tokyo.funds = 500_000_000                                         # 東京の外気浴は屋上（2 階）に建てる
    assert tokyo.buy_second_floor() and tokyo.build("rest", 1, 10, "up", 3, 3)
    assert not mountain.set_style(rest(mountain), "view", "night")   # 夜景は東京だけ
    assert mountain.set_style(rest(mountain), "view", "forest")
    assert not tokyo.set_style(rest(tokyo), "view", "forest")         # 森は山あいだけ
    options = set()
    for _ in range(5):
        options.add(tokyo.next_style(rest(tokyo), "view"))
        tokyo.styles.setdefault(str(rest(tokyo)), {})["view"] = tokyo.next_style(rest(tokyo), "view")
    assert "forest" not in options and "night" in options


def test_styles_raise_quality_character_and_survive_save():
    g = G(1)
    wid = _room_of(g, "water")
    fac = type("Fac", (), {"id": wid, "kind": "water"})()
    base = g.style_character()
    assert g.set_style(wid, "source", "well") and g.set_style(wid, "flow", "kakenagashi")
    assert g.style_character() == base + 2
    assert g.style_quality(fac) == pytest.approx(0.09)
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.style(wid) == {"depth": "normal", "source": "well", "flow": "kakenagashi"}


# --- ロウリュの流儀と熱波師のファン -------------------------------------------
def _with_loyly(level=3):
    g = G(1)
    g.funds += 100_000_000
    built = next(g.build("loyly", 0, x, side, 3) for side in ("up", "down") for x in range(40)
                 if g.can_place("loyly", 0, x, side, 3, const.ROOM_D))
    g.candidates["aufguss"] = [{"level": level, "ask": 1500}]
    assert g.hire("aufguss")
    return g, built


def test_aufguss_moves_need_master_level():
    g, lid = _with_loyly(level=1)
    assert g.style_choices(lid, "move") == ["towel", "calm"]       # Lv1 では大うちわ・ショーはまだ
    assert not g.set_style(lid, "move", "show")
    g.staff["aufguss"]["level"] = 3
    assert g.set_style(lid, "move", "show")
    gain, pain, fun = g.style_reaction(lid, _Guest(0, "family"))
    assert gain > 0 and fun >= 0.8
    g.fire("aufguss")                                               # 熱波師がいなければ効かない
    assert g.style_spec(lid, "move") == const.STYLES["move"]["towel"]


def test_master_fans_grow_and_bring_guests():
    g, lid = _with_loyly(level=3)
    base = g.arrival_rate() / (1 + g.fans_bonus())
    for _ in range(24):
        g._update_fans()
    assert g.fans > const.FANS["star"] and g.star_master()
    assert g.fans_bonus() > 0 and g.arrival_rate() > base
    assert any(e[0] == "fans" and e[3] == const.FANS["star"] for e in g.events)
    g.rename_master("ゆげ太郎")
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.fans == g.fans and back.staff["aufguss"]["name"] == "ゆげ太郎"
    g.fire("aufguss")
    g._update_fans()
    assert g.fans == 0 and not g.star_master()


# --- 奥行きの決まった部屋と、建てる枠 ----------------------------------------
def test_build_ghost_snaps_and_fits_the_gap():
    from view.panel import Panel
    from view.layout import Layout
    g = G(1)
    g.funds = 10 ** 9
    assert g.extend()                                # 幅 17: 奥の列は 12〜16 列、手前の列は 9〜16 列が空き
    panel = Panel(g, Layout(512), None, lambda *a: None)
    panel.open_empty(0, 13, "up")
    assert panel._start_place("indoor_rest")
    p = panel.place
    assert (p["side"], p["x"], p["w"]) == ("up", 12, 2)  # 水風呂（10〜11 列）にくっつく
    panel.move_place(13, "up")                       # 右へずらしても、1 列のスキマは残さない
    assert p["x"] == 12
    panel.move_place(13, "down")                     # 屋内のものは、屋外の列には置けない
    assert p["side"] == "down" and not panel._can(p) and panel._cant_text() == text_ja.ZONE_HINT["bath"]
    panel.move_place(13, "up")
    panel._fit()                                     # 空き（12〜16 列）いっぱいに広げる
    assert (p["x"], p["w"]) == (12, 5)
    panel.open_empty(0, 12, "down")                  # 外気浴は屋外の列へ
    assert panel._start_place("rest") and panel.place["side"] == "down" and panel._can(panel.place)
    panel.open_empty(0, 13, "up")                    # 売店は、開いた場所から遠くてもロビーに出る
    assert panel._start_place("shop") and panel.place["x"] + panel.place["w"] <= g.gate[0]
    g.add_decor("lantern", 0, 14, "up")              # 飾りのとなりに建てても、枠が飾りに重ならない
    panel.open_empty(0, 15, "up")
    assert panel._start_place("indoor_rest") and panel._can(panel.place)
    assert panel.place["x"] == 15 and panel._free_run(panel.place) == (15, 17)


# --- 見た目のこだわり（テーマ・外観・飾り）-------------------------------------
def test_theme_and_facade_cost_and_add_place_points():
    g = G(1, "mountain")
    assert g.theme == "cabin"                                # 山あいは、はじめから丸太小屋
    g.theme = "standard"
    g.funds = 10 ** 9
    base = g.look_points()
    assert g.theme_cost("standard") is None                  # いまのテーマ
    cost = g.theme_cost("cabin")
    assert cost == const.THEMES["cabin"]["cost"] + const.THEMES["cabin"]["per_col"] * g.width
    assert g.set_theme("cabin") and g.theme_matches()        # 山あいには森の小屋が合う
    assert g.look_points() == base + const.THEME_POINTS["match"] and g.look_character() == 1
    assert g.set_theme("industrial") and not g.theme_matches()
    assert g.look_points() == base + const.THEME_POINTS["plain"] and g.look_character() == 0
    assert g.set_facade("lattice") and g.facade_matches()
    assert g.arrival_rate() > 0


def test_decor_fills_one_column_and_blocks_building():
    g = G(1)
    g.funds = 10 ** 9
    assert g.can_place("indoor_rest", 0, 12, "up", 2, const.ROOM_D)
    assert g.add_decor("lantern", 0, 12, "up")
    assert not g.add_decor("plant", 0, 12, "up")              # 同じ列には 1 つ
    assert not g.add_decor("plant", 0, 7, "up")               # 部屋の上には置けない
    assert not g.add_decor("plant", 0, 4, "down")             # 更衣室は手前まで横切っている
    assert not g.can_place("indoor_rest", 0, 12, "up", 2, const.ROOM_D)  # 飾りの列には建てられない
    assert g.can_place("indoor_rest", 0, 13, "up", 2, const.ROOM_D)
    assert g.decor_at(0, 12, 1) == 0 and g.decor_at(0, 12, 6) is None
    for x in (13, 14):
        g.add_decor("plant", 0, x, "up")
    for x in range(9, 15):
        g.add_decor("jar", 0, x, "down")
    assert g.look_points() == const.DECOR_MAX                 # 飾りの点には上限
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.decor == g.decor
    assert g.remove_decor(0) and len(g.decor) == 8
    bad = json.loads(json.dumps(g.to_dict()))
    bad["decor"].append({"kind": "plant", "floor": 0, "x": 6, "side": "up"})  # サウナ室の上
    assert Game.from_dict(bad) is None


def test_debt_warns_before_bankruptcy():
    g = G(1)
    g.funds = -50_000_000
    run(g, MONTH)
    assert ("debt", 0, 0, const.DEBT_MONTHS_LIMIT - 1) in g.events and not g.bankrupt   # あと 2 か月
    run(g, MONTH)
    assert ("debt", 0, 0, const.DEBT_MONTHS_LIMIT - 2) in g.events and not g.bankrupt   # あと 1 か月
    run(g, MONTH)
    assert g.bankrupt


# --- 珍客とハプニング ---------------------------------------------------------
def test_incidents_fire_wait_for_a_choice_and_apply_effects(monkeypatch):
    from sim import incidents
    import text_ja as t
    assert set(t.INCIDENTS) == set(incidents.INCIDENTS)
    from view import incident_art
    assert set(incident_art.SCENES) == set(incidents.INCIDENTS)   # 一枚絵もそろっている
    assert set(incident_art.RESULTS) == set(incidents.INCIDENTS)  # 結果の絵も
    for key, spec in incidents.INCIDENTS.items():   # 結果の一言がそろっている
        for i, option in enumerate(spec["options"]):
            assert "ab"[i] in t.INCIDENTS[key][4]
            if "luck" in option:
                assert "ab"[i] + "_lucky" in t.INCIDENTS[key][4]
    monkeypatch.setattr(incidents, "CHANCE", 1.0)
    g = G(1)
    seen = []
    for _ in range(MONTH * (incidents.FIRST_MONTH + 1)):
        g.step()
        seen += [e for e in g.events if e[0] == "incident"]
    key = g.incident
    assert key in incidents.eligible(g) and seen == [("incident", 0, 0, key)]
    run(g, MONTH)
    assert g.incident == key                         # 選ぶまで次は起きない
    g.incident = "big_stove"
    funds = g.funds
    assert g.resolve_incident(0) == "a" and g.funds == funds - 1_500_000
    assert g.incident is None and g.incident_wait == incidents.WAIT and g.incident_log[-1] == ["big_stove", "a"]
    g.incident = "viral"
    assert g.resolve_incident(1) == "b" and g.boost["name"] == "viral" and g.boost["arrival"] == 1.7
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.incident_log == g.incident_log and back.boost["name"] == "viral"


def test_judges_speak_in_their_own_voice():
    import text_ja as t
    from sim import judging
    assert set(t.JUDGE_VOICE) == set(judging.JUDGE_KEYS)
    for judge in judging.JUDGE_KEYS:
        words = {t.judge_words(judge, kind, "cold") for kind in ("high", "low", "none", "mid", "absent")}
        assert len(words) == 5 and all(words)
    assert t.judge_words("hot", "high", "cold") != t.judge_words("yu", "high", "cold")


def test_every_text_can_be_drawn_with_the_font():
    """画面に出す文に、フォントにない字がない（あると空白になる）。"""
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent / "sauna_inc"
    known = {int(line.split()[1]) for line in (root / "assets" / "umplus_j12r.bdf").read_text("latin-1").splitlines()
             if line.startswith("ENCODING ")}
    source = "\n".join(line.split("#")[0] for line in (root / "text_ja.py").read_text("utf-8").splitlines())
    missing = {ch for s in re.findall(r'"([^"\n]*)"', source) for ch in s if ord(ch) > 127 and ord(ch) not in known}
    assert not missing, missing


def test_shop_title_follows_play_style():
    from sim import titles
    import text_ja as t
    assert set(t.TITLES) == set(titles.KEYS)
    g = G(1)
    assert titles.title(g) == "newcomer"
    g.funds = 10 ** 9
    sid = _room_of(g, "sauna")
    g.set_style(sid, "sound", "tv")
    assert titles.title(g) == "tv_room"
    wid = _room_of(g, "water")
    assert g.set_style(wid, "depth", "deep") and g.set_style(wid, "source", "well")
    assert titles.title(g) == "cold_demon"
    g.shark, g.month = 1_000_000, 13
    assert titles.title(g) == "survivor"
    g.judgments.append({"selected": True})
    assert titles.title(g) == "legend"


def test_year_report_is_kept_with_the_judging():
    g = rich(2)
    run(g, MONTH * 8)                        # 4 月に開業 → 11 月に発表
    assert g.judgments and "report" in g.judgments[-1]
    r = g.judgments[-1]["report"]
    assert r["guests"] > 0 and r["sales"] > 0 and r["top_room"] in ("sauna", "water", "rest")
    assert r["title"] == "newcomer" and r["master"] is None
    assert g.year_stats["months"] <= 1 and g.year_stats["guests"] < r["guests"]   # 次の年度を数え直している
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.judgments[-1]["report"] == r and back.year_stats == g.year_stats


def test_funny_quotes_are_rare_and_kept(monkeypatch):
    from sim import quotes
    import text_ja as t
    assert set(t.QUOTES) == set(quotes.KEYS)
    assert quotes.pick(G(1), 3, __import__("random").Random(1)) is None        # ★3 は迷言にならない
    monkeypatch.setattr(quotes, "CHANCE", 1.0)
    g = G(3)
    run(g, MONTH * 3)
    assert 0 < len(g.quotes) <= quotes.KEEP
    assert all(k in quotes.KEYS for k, _ in g.quotes)
    kinds = set(g.kinds)
    needs = {k: n for k, n, _ in quotes.QUOTES}
    assert all(not needs[k] or kinds & set(needs[k]) for k, _ in g.quotes)   # ない設備の迷言は出ない
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.quotes == g.quotes


def test_achievements_and_challenges():
    from sim import achievements
    import text_ja as t
    assert set(t.ACHIEVEMENTS) == set(achievements.KEYS)
    g = G(1)
    assert achievements.check(g) == set()
    g.judgments.append({"hats": 1, "rank": 80, "report": {"max_price": 1400}})
    assert achievements.check(g) == {"first_hat", "top100"}             # しばりは、発表のときだけたしかめる
    done = achievements.check(g, judged=True)
    assert {"tiny", "cheap"} <= done and "no_water" not in done and "shark_hat" not in done
    g.judgments[-1]["report"]["max_price"] = 1600                       # 年度のどこかで高くしていたら、だめ
    assert "cheap" not in achievements.check(g, judged=True)
    g.demolish(WATER)
    assert "no_water" in achievements.check(g, judged=True)
    g.funds = 0
    while g.borrow():
        pass
    assert g.ever_loan and g.borrow_shark() and "shark_hat" in achievements.check(g, judged=True)
    g.ending = "local"
    assert "ending" in achievements.check(g) and "no_loan" not in achievements.check(g, judged=True)
    g.judgments.clear()
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.ever_loan


# --- ストアに出す文（store/）---------------------------------------------------
def test_store_metadata_fits_app_store_limits():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / "tools" / "asc_metadata.py"
    spec = importlib.util.spec_from_file_location("asc_metadata", path)
    meta = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(meta)
    errors, todos = meta.check()
    assert errors == []                                   # 文字数の上限・URL の形（TODO は公開の前に埋める）
    texts = meta.load_locale("ja")
    assert texts["name"] and texts["description"] and texts["keywords"]
    assert meta.load_app()["bundle_id"] == "tadaken3.saunainc"
    assert meta.is_todo("TODO（あとで）") and not meta.is_todo("https://example.com")


def test_rating_ask_moments():
    """App Store の評価のお願い: 初めてのハットと、2 年目からの黒字の年に、それぞれ 1 度だけ。"""
    from sim import rating_ask
    good = {"profit": 100}
    assert rating_ask.moment({"year": 1, "hats": 0, "report": good}, []) is None      # 1 年目でハットなし
    assert rating_ask.moment({"year": 1, "hats": 1, "report": good}, []) == "hat"
    assert rating_ask.moment({"year": 1, "hats": 1, "report": good}, ["hat"]) is None  # もうお願いした
    assert rating_ask.moment({"year": 2, "hats": 0, "report": {"profit": -5}}, []) is None  # 赤字の年には出さない
    assert rating_ask.moment({"year": 2, "hats": 0, "report": good}, []) == "year"
    assert rating_ask.moment({"year": 3, "hats": 2, "report": good}, ["hat", "year"]) is None
    g = G(1)  # 本物の発表の結果でも読める
    while not g.judgments:
        g.step()
    assert rating_ask.moment(g.judgments[-1], ["hat", "year"]) is None
    assert rating_ask.moment(g.judgments[-1], []) in (None, "hat")


def test_expand_block_and_capacity_preview():
    """広げられないわけ（いちばん広い / となりが空いていない）と、広げた後の定員が分かる。"""
    g = Game(1, "lab")
    rest = next(r for r in g.rooms if r["kind"] == "rest")
    assert g.expand_block(rest["id"]) is None
    before = g.world.by_id[rest["id"]].capacity
    assert g.capacity_at(rest["id"], rest["w"]) == before
    preview = g.capacity_at(rest["id"], rest["w"] + 1)
    g.funds = 10 ** 9
    assert g.expand(rest["id"], "w")
    assert g.world.by_id[rest["id"]].capacity == preview > before
    while g.expand(rest["id"], "w"):
        pass
    assert g.expand_block(rest["id"]) in ("max", "blocked")
    rest["w"] = fa.size_limits("rest")[1][0]
    assert g.expand_block(rest["id"]) == "max"


def test_small_early_goals_and_old_save_index():
    """清掃をやとったあとは、小物 → こだわり → 飾りの小さな目標。古いセーブの番号は、足したぶんずらす。"""
    keys = [k for k, _, _ in goals.GOALS]
    assert keys[:6] == ["chairs", "cleaner", "item", "style", "decor", "rating35"]
    for key in keys:
        assert key in _t.GOALS
    g = Game(1, "lab")
    g.goal = keys.index("item")
    before = g.funds
    assert g.buy_item("mat")
    g.check_goal()
    assert goals.current(g)[0] == "style" and g.funds == before - const.ITEMS["mat"]["cost"] + 300_000
    sauna = next(r for r in g.rooms if r["kind"] == "sauna")
    assert g.set_style(sauna["id"], "aroma", "birch")
    g.check_goal()
    assert goals.current(g)[0] == "decor"
    # セーブ: いまの版はそのまま、「goal_set」がない古いセーブは 2 番目から後ろを 3 つずらす
    data = g.to_dict()
    assert Game.from_dict(json.loads(json.dumps(data))).goal == g.goal
    old = dict(data, goal=3)
    del old["goal_set"]
    assert goals.GOALS[Game.from_dict(old).goal][0] == "build5"
    early = dict(old, goal=1)
    assert Game.from_dict(early).goal == 1
    assert Game.from_dict(dict(data, goal="x")) is None


def test_goal_guide_points_to_where_the_goal_can_be_done():
    """目標ごとに、どこを開けばいいかが決まる。やり方の文は、すべての目標にある。"""
    keys = [k for k, _, _ in goals.GOALS]
    for key in keys:
        assert key in _t.GOAL_HINTS
    g = Game(1, "lab")
    rest = next(r for r in g.rooms if r["kind"] == "rest")
    assert goals.guide(g) == ("card", rest["id"], ("expand_w", "rest"))
    g.goal = keys.index("cleaner")
    assert goals.guide(g) == ("staff",)
    g.goal = keys.index("item")
    kind, room_id, card = goals.guide(g)
    item = card[0][5:]
    assert kind == "card" and g.room(room_id)["kind"] in const.ITEMS[item]["rooms"]
    assert g.item_cost(item) == min(c for c in (g.item_cost(k) for k in const.ITEMS_ORDER) if c is not None)
    g.goal = keys.index("style")
    kind, room_id, card = goals.guide(g)
    part = card[0][6:]
    assert kind == "card" and g.set_style(room_id, part, g.next_style(room_id, part))
    g.goal = keys.index("decor")
    assert goals.guide(g)[0] == "build" and goals.guide(g)[1][0] == "decor"
    g.goal = keys.index("floor2")
    assert goals.guide(g) == ("floor",)
    g.goal = keys.index("rank50")
    assert goals.guide(g) == ("score",)
    g.goal = len(keys)
    assert goals.guide(g) is None


def test_features_open_step_by_step_in_a_guided_shop():
    """案内つきの店では、目標を進めるごとに機能が開く。案内なし（古いセーブ・受賞した人）は、はじめから全部。"""
    g = Game(1, "lab")
    assert not g.guided and all(goals.is_open(g, f) for f, _ in goals.FEATURES)
    g.guided = True
    assert not any(goals.is_open(g, f) for f, _ in goals.FEATURES)
    keys = [k for k, _, _ in goals.GOALS]
    for feature, need in goals.FEATURES:  # その機能を使う目標が出るときには、もう開いている
        assert feature in _t.FEATURES and goals.needs(feature) == keys[need - 1]
        g.goal = need - 1
        assert not goals.is_open(g, feature)
        g.goal = need
        assert goals.is_open(g, feature) and feature in goals.opened_by(need)
    for key, feature in (("cleaner", "staff"), ("item", "items"), ("style", "styles"), ("decor", "decor")):
        g.goal = keys.index(key)
        assert goals.is_open(g, feature)
    # セーブ: 案内つきは残る。項目がない古いセーブは、案内なし
    data = g.to_dict()
    assert Game.from_dict(json.loads(json.dumps(data))).guided is True
    old = dict(data)
    del old["guided"]
    assert Game.from_dict(old).guided is False
    assert Game.from_dict(dict(data, guided=1)) is None


def test_steps_list_shows_open_next_and_later():
    """「できること」の一覧: 開いたもの・次に開くもの（条件つき）・その先。文はすべてある。"""
    g = Game(1, "lab")
    g.guided = True
    rows = goals.steps(g)
    features = [r for r in rows if r[0] == "feature"]
    assert [r[1] for r in features] == [f for f, _ in goals.FEATURES]
    assert [r[2] for r in features] == ["next"] + ["later"] * (len(features) - 1)
    assert features[0][3] == "chairs"
    g.goal = 3
    states = [r[2] for r in goals.steps(g) if r[0] == "feature"]
    assert states == ["open"] * 4 + ["next"] + ["later"] * 2  # 目標 3 つ: スタッフ・小物・方針・こだわりまで開いている
    g.guided = False
    assert all(r[2] == "open" for r in goals.steps(g) if r[0] == "feature")
    facilities = [r for r in goals.steps(g) if r[0] == "facility"]
    assert all(r[2] == ("open" if g.is_unlocked(r[1]) else "next") for r in facilities)
    for feature, _ in goals.FEATURES:
        assert len(_t.FEATURE_NOTES[feature]) == 2


def test_totonou_is_counted_from_the_start():
    """開業したままの店でも、ととのう人が出る（ととのい度が const.TOTONOU_AT に届いたら数える）。"""
    assert const.TOTONOU_AT < 100
    g = Game(1, "tokyo")
    start = g.month
    while g.month < start + 6:
        g.step()
    assert 0 < g.stats["totonou"] <= g.stats["served"]
    assert g.year_stats["totonou"] == g.stats["totonou"]


def test_other_staff_have_names_too():
    """受付・清掃・調理の応募者にも名前と顔の番号がつき、雇ったあとも同じ名前。"""
    g = Game(1, "lab")
    for role in ("front", "clean", "cook"):
        assert len(_t.STAFF_NAMES[role]) == const.STAFF_FACES
        cands = g._applicants(role, (1, 1, 1), 2)
        assert len({cd["who"] for cd in cands}) == 2 and all(0 <= cd["who"] < const.STAFF_FACES for cd in cands)
        assert _t.staff_name(role, cands[0]["who"]) in _t.STAFF_NAMES[role]
    g.staff["clean"] = None
    g.candidates["clean"] = [{"level": 1, "ask": 1100, "trait": "thorough", "who": 3}]
    assert g.hire("clean") and g.staff["clean"]["nick"] == 3
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.staff["clean"]["nick"] == 3
    assert _t.staff_name("clean", None) == "" and _t.staff_name("aufguss", 1) == ""


def _shop_with_cook(level=2):
    """食事処があり、調理スタッフ（その Lv）がいる店。"""
    g = rich()
    x, side = g.find_space("restaurant")
    assert g.build("restaurant", 0, x, side) is not None
    g.candidates["cook"] = [{"level": level, "ask": 1500}]
    assert g.hire("cook")
    return g


def test_sameshi_opens_with_the_cook_level():
    """サ飯は、調理スタッフが育つと開く: Lv2 で 1 品、Lv3 でひと工夫、Lv5 で 2 品目。"""
    from sim import sameshi
    g = rich()
    assert g.sameshi_slots() == 0 and g.sameshi_block(0, "curry", "spicy") == "restaurant"
    g = _shop_with_cook(1)
    assert g.sameshi_slots() == 0 and not g.develop_sameshi(0, "curry", "spicy")
    g.action_events.clear()
    assert g.train("cook")
    assert ("sameshi_open", 0, 0, 2) in g.action_events  # 画面に知らせる
    assert g.sameshi_slots() == 1
    assert g.sameshi_block(0, "curry", "spicy", "large") == "extra"  # ひと工夫は Lv3 から
    funds = g.funds
    assert g.develop_sameshi(0, "curry", "spicy")
    assert g.funds == funds - g.sameshi_cost() and sameshi.stage(g.sameshi[0]) == 0
    assert not g.develop_sameshi(1, "ramen", "salty")  # 2 品目は Lv5 から
    assert g.train("cook") and g.sameshi_block(0, "curry", "spicy", "large") is None
    assert g.sameshi_block(0, "curry", "spicy") == "same"  # 同じものは作れない
    while g.train("cook"):
        pass
    assert g.sameshi_slots() == 2 and g.develop_sameshi(1, "ramen", "salty", "cold")
    g.sameshi[0]["sold"] = 5000
    assert g.develop_sameshi(0, "don", "rich") and g.sameshi[0]["sold"] == 0  # 作り直すと 0 から


def test_sameshi_sells_to_the_customers_it_suits():
    """相性のよい客層ほどサ飯を頼む。頼んだ客は通常メニューより多く払い、売上は「サ飯」に分かれる。"""
    from sim import sameshi
    import random
    from sim.customer import Customer
    assert sameshi.fit(sameshi.new("ramen", "salty"), "sauner") > sameshi.fit(sameshi.new("teishoku", "light"), "sauner")
    assert sameshi.fit(sameshi.new("curry", "spicy"), "family") < sameshi.fit(sameshi.new("curry", "rich"), "family")
    counts = {}
    for main, taste in (("ramen", "salty"), ("teishoku", "light")):
        g = _shop_with_cook(2)
        assert g.develop_sameshi(0, main, taste)
        for i in range(300):
            g.serve_sameshi(Customer(random.Random(i), "sauner", g.world.kinds()))
        d = g.sameshi[0]
        counts[main] = d["sold"]
        assert d["seen"]["sauner"] == 300 * const.GROUP and d["orders"]["sauner"] == d["sold"] == d["month"]
        assert sameshi.order_rate(d, "sauner") == d["sold"] / d["seen"]["sauner"] and sameshi.order_rate(d, "family") is None
    assert counts["ramen"] > counts["teishoku"] * 1.2
    g = _shop_with_cook(2)
    fac = next(f for f in g.world.facilities if f.kind == "restaurant")
    assert g.serve_sameshi(Customer(random.Random(1), "sauner", g.world.kinds())) is None  # サ飯がなければ通常メニュー
    assert g.develop_sameshi(0, "ramen", "salty")
    d = g.sameshi[0]
    assert g.sameshi_price(d, fac) > g.extra_price(fac) and g.sameshi_gain(d, "sauner") > 1.0
    assert g.sameshi_draw("sauner") > 1.0  # 相性のよい客層は、食事処に寄りやすくなる
    for _ in range(const.TICKS_PER_MONTH * 2):
        g.step()
    assert g.history[-1]["sales"]["sameshi"] > 0 and d["last"] > 0  # 損益で「食事」と分かれる


def test_sameshi_grows_with_sales_and_weakens_without_a_cook():
    """売れるほど 新作 → 名物 → 看板 → 伝説 と上がり、値段も上がる。調理スタッフがいないと味が落ちる。"""
    from sim import sameshi
    import random
    from sim.customer import Customer
    g = _shop_with_cook(2)
    assert g.develop_sameshi(0, "ramen", "salty")
    d = g.sameshi[0]
    prices = []
    for i, sold in enumerate(const.SAMESHI["stages"]):
        d["sold"] = sold
        assert sameshi.stage(d) == i
        prices.append(g.sameshi_price(d))
    assert prices == sorted(prices) and len(set(prices)) == len(prices) and sameshi.to_next(d) is None
    d["sold"] = const.SAMESHI["stages"][1] - const.GROUP
    g.events.clear()
    g._in_step = True
    rng = 0
    while sameshi.stage(d) == 0:  # あと 1 組で名物
        rng += 1
        g.serve_sameshi(Customer(random.Random(rng), "sauner", g.world.kinds()))
    g._in_step = False
    assert ("sameshi_stage", 0, 0, 1) in g.events
    strong = g.sameshi_gain(d, "sauner")
    assert g.sameshi_power() == 1.0
    g.fire("cook")
    assert g.sameshi_power() == const.SAMESHI["weak"] and g.sameshi_gain(d, "sauner") < strong
    assert g.sameshi_slots() == 0 and len(g.sameshi) == 1  # レシピは残る。作り直しはできない


def test_sameshi_is_saved_and_old_saves_still_load():
    """サ飯はセーブに入る。サ飯ができる前のセーブ（売上にサ飯の行がない）も読める。こわれた品は捨てる。"""
    g = _shop_with_cook(3)
    assert g.develop_sameshi(0, "curry", "rich", "local")
    g.rename_sameshi(0, "ととのいカレー")
    g.sameshi[0]["sold"] = 9000
    data = json.loads(json.dumps(g.to_dict()))
    back = Game.from_dict(data)
    assert back.sameshi == g.sameshi and _t.sameshi_name(back.sameshi[0]) == "ととのいカレー"
    old = json.loads(json.dumps(g.to_dict()))
    del old["sameshi"]
    del old["sales"]["sameshi"]
    back = Game.from_dict(old)
    assert back is not None and back.sameshi == [] and back.sales["sameshi"] == 0
    bad = json.loads(json.dumps(g.to_dict()))
    bad["sameshi"] = [dict(bad["sameshi"][0], main="sushi"), {"main": "curry"}, 3]
    assert Game.from_dict(bad).sameshi == []
    assert _t.sameshi_name({"main": "ramen", "taste": "salty", "extra": "cold", "name": ""}) == "冷やし塩ラーメン"


def test_goods_history_keeps_monthly_sales_for_the_chart():
    """グッズの売れた数は月ごとに残る（グラフ用。const.GOODS_HISTORY か月ぶん）。前のセーブ・おかしな値は空から。"""
    g = rich()
    for n in range(const.GOODS_HISTORY + 3):
        g.goods_month["towel"] = n * const.GROUP
        g._close_goods()
    assert len(g.goods_history) == const.GOODS_HISTORY
    assert g.goods_history[-1]["towel"] == (const.GOODS_HISTORY + 2) * const.GROUP and g.goods_history[0]["towel"] == 3 * const.GROUP
    data = json.loads(json.dumps(g.to_dict()))
    assert Game.from_dict(data).goods_history == g.goods_history
    old = dict(data)
    del old["goods_history"]
    assert Game.from_dict(old).goods_history == []
    assert Game.from_dict(dict(data, goods_history=[{"hat": 1}])).goods_history == []


def test_guest_card_tells_who_they_are_and_what_they_think():
    """客のカード: 人物像は同じ人ならいつも同じ。思っていることは、いまの状態から決まり、文がある。"""
    from types import SimpleNamespace
    from sim import persona
    g = G(5)
    seen = set()
    for _ in range(MONTH):
        g.step()
        for cu in g.customers:
            key = persona.thought(cu, g)
            assert key in text_ja.THOUGHTS
            seen.add(key)
            jobs = text_ja.PERSONA_CHILD if persona.is_child(cu) else text_ja.PERSONA_JOBS[cu.ctype]
            assert 0 <= persona.job(cu) < len(jobs) and 0 <= persona.visits(cu) < len(text_ja.PERSONA_VISITS)
            lo, hi = (persona.CHILD_AGES if persona.is_child(cu) else persona.JOB_AGES[cu.ctype])[persona.job(cu)]
            assert lo <= persona.age(cu) <= hi and len(persona.likes(cu)) in text_ja.PERSONA_LIKES
    assert {"next", "wait"} & seen and len(seen) >= 5
    assert set(persona.THOUGHTS) <= set(text_ja.THOUGHTS)
    kid = [(f"kid_{k}", n) for k, n in persona.KID_JOKES.items()]
    for key, n in list(persona.JOKES.items()) + kid:                             # 小ネタの数が合っている
        assert all(f"{key}_{i}" in text_ja.THOUGHTS for i in range(n)) and f"{key}_{n}" not in text_ja.THOUGHTS
    assert any("_" in k and k.rsplit("_", 1)[1].isdigit() for k in seen)        # 小ネタも出る
    assert persona.thought(g.customers[0], g) == persona.thought(g.customers[0], g)
    assert {k: len(v) for k, v in text_ja.PERSONA_JOBS.items()} == {k: len(v) for k, v in persona.JOB_AGES.items()}
    assert len(text_ja.PERSONA_CHILD) == len(persona.CHILD_AGES) and len(text_ja.PERSONA_VISITS) == persona.VISITS
    ages = dict(zip(text_ja.PERSONA_JOBS["bather"], persona.JOB_AGES["bather"]))
    assert ages["ご隠居"][0] >= 60 and persona.JOB_AGES["sauner"][text_ja.PERSONA_JOBS["sauner"].index("大学生")][1] <= 25
    assert persona.CHILD_AGES[text_ja.PERSONA_CHILD.index("園児")][1] <= 6      # 職業と年がちぐはぐにならない
    child = next(cu for look in range(1 << 16) for cu in [SimpleNamespace(ctype="family", look=look, step=0)]
                 if persona.is_child(cu) and persona._joke(cu, "eating") != "eating")
    assert persona._joke(child, "eating").startswith("kid_eating_")             # 子どもの一言も場面に合う
    assert persona._joke(child, "totonotta") == "totonotta"                     # 子どもの文がない場面は、ふつうの一言
    cu = g.customers[0]
    cu.facility, cu.state, cu.path = next(f for f in g.world.facilities if f.group == "warm"), "use", []
    cu.facility.temp = const.PREF_SAUNA[cu.skill] - 10
    assert persona.thought(cu, g) == "sauna_cool"      # ぬるいサウナでは、そう思っている
    cu.facility.temp = const.PREF_SAUNA[cu.skill]
    assert persona.thought(cu, g).startswith("warm_good")


def test_tutorial_frame_points_at_what_can_be_tapped():
    """研修の枠: 画面の外にはみ出さない。関係のないメニューを開いていたら、その「とじる」を指す。枠の中しか押せない。"""
    from types import SimpleNamespace
    from view import tutorial as tv
    assert tv._clip((10, 100, 60, 55), (0, 14, 320, 114)) == (10, 100, 60, 28)       # 操作バーにはみ出したぶんは切る
    assert tv._clip((10, 200, 60, 55), (0, 14, 320, 114)) is None                   # 見えていなければ、枠にしない
    g = G(1)
    off = SimpleNamespace(is_open=False)
    lay = SimpleNamespace(w=320, ox=32, btn_build=(64, 128, 32, 16), btn_manage=(34, 128, 28, 16))
    manage = SimpleNamespace(is_open=False, tab=0, pick=None, _close_rect=lambda: (266, 128, 20, 16),
                             _tab_rect=lambda i: (121, 128, 40, 16))
    panel = SimpleNamespace(place=None, empty=None, is_open=False)
    said = []
    view = SimpleNamespace(game=g, lay=lay, manage=manage, scorecard=off, ads=off, panel=panel,
                           focus=SimpleNamespace(is_open=False), flash=lambda text, frames=0: said.append(text))
    tut = tv.Tutorial(view, tv.KEYS.index("water"))
    assert tut._target(view) == lay.btn_build
    manage.is_open = True                                                           # 経営メニューが下のボタンをかくしている
    assert tut._target(view) == manage._close_rect()
    tut.index = tv.KEYS.index("staff")                                              # 経営メニューの中を案内する章は、そのまま
    assert tut._target(view) == manage._tab_rect(tv.STAFF_TAB)
    view.scorecard = SimpleNamespace(is_open=True, _close_button=lambda: (242, 19, 36, 13))
    assert tut._target(view) == (242, 19, 36, 13)
    # 研修のあいだは、枠の中しか押せない
    view.scorecard, manage.is_open = off, False
    tut.index = tv.KEYS.index("water")
    assert tut.gate(view, 10, 60, 20, 120) == "block" and said == [text_ja.TUTORIAL_HINT]   # 枠の外: 受けずに、ひとこと
    assert tut.gate(view, 70, 130, 140, 260) == "pass"                                       # 枠の中: ふつうに処理
    tut.index = tv.KEYS.index("welcome")                                                     # 説明の章は、カードのボタンだけ
    assert tut.gate(view, 100, 5, 200, 10) == "block" and len(said) == 1
    assert tut.allows_drag("ghost") and not tut.allows_drag("pan") and not tut.allows_drag("strip")
    tut.index = tv.KEYS.index("water")
    assert tut.allows_drag("strip")                                                          # 建てる一覧は、すべらせられる


def test_dev_build_flag_is_off_in_the_repository(monkeypatch):
    """リポジトリの build_info は App Store と同じ（開発用ではない）。手元では SAUNA_DEV=1 で開発用に。"""
    import build_info
    import device
    assert build_info.DEV is False
    monkeypatch.delenv("SAUNA_DEV", raising=False)
    assert device.is_dev() is False
    monkeypatch.setenv("SAUNA_DEV", "1")
    assert device.is_dev() is True


def test_extend_and_second_floor_tell_the_view():
    """建物を広げる・2 階を足すと、画面の演出用に知らせる（広がった列の始めと終わり）。"""
    g = Game(seed=1, location="tokyo")
    g.funds = 10**10
    before = g.lot_width
    assert g.extend()
    assert ("extended", before, 0, g.lot_width) in g.action_events and g.lot_width > before
    assert g.buy_second_floor()
    assert ("floor2", 0, 0, 0) in g.action_events
    g.action_events.clear()
    assert not g.buy_second_floor() and not g.action_events          # もうある: 知らせない


def test_staff_monthly_matches_the_wage_bill():
    """雇う前に見せる「月の人件費」は、雇ったあとに実際にふえる人件費と同じ。"""
    g = G(1)
    before = g.month_bill()["wages"]
    cand = g._applicants("clean", g.stage["staff"], 1)[0]
    g.candidates["clean"] = [cand]
    shown = g.staff_monthly(cand["ask"])
    assert g.hire("clean")
    assert g.month_bill()["wages"] - before == shown > 0


def test_jobs_ad_replaces_applicants_you_do_not_like():
    """応募者がいても、求人広告を出すと空いている役職の応募者が入れかわる（その月は 1 回だけ）。"""
    g = rich()
    g.candidates["clean"] = g._applicants("clean", g.stage["staff"], 1)
    assert g.can_run_ad("jobs") and g.run_ad("jobs")
    assert len(g.candidates["clean"]) == const.CANDIDATES_MAX
    assert not g.can_run_ad("jobs")


# --- グッズ（7-128・7-129）: 在庫・仕入れる量・毎月の発注 ---------------------------
def _shop_owner(width=None):
    """売店のある、お金持ちの店（かならず買う設定）。width を渡すと、売店をその幅で建てる。"""
    g = rich()
    for r in [r for r in g.rooms if r["kind"] == "shop"]:
        g.demolish(r["id"])
    w = width or const.GOODS_ORDER.__len__()
    x, side = g.find_space("shop", w=w)
    assert g.build("shop", 0, x, side, w=w) is not None
    g.goods_appeal = lambda customer=None: 1.0
    return g


def test_goods_are_ordered_in_lots_and_sold_at_the_shop():
    g = _shop_owner()
    assert g.sell_goods(_shopper(g)) is None and g.goods_missed == const.GROUP   # 在庫がなければ売れない: 売り逃し
    cost = g.order_cost("hat")
    before = g.funds
    assert g.order("hat") and g.stock["hat"] == const.GOODS["hat"]["lot"] and g.funds == before - cost
    sales = g.sales["shop"]
    assert g.sell_goods(_shopper(g, skill=2)) == "hat"
    # グループの人数ぶん買う。売値は相場で決まっている
    assert g.sales["shop"] == sales + const.GOODS["hat"]["price"] * const.GROUP and g.goods_sold == const.GROUP
    assert g.stock["hat"] == const.GOODS["hat"]["lot"] - const.GROUP
    while g.order_cost("sticker") is not None:
        assert g.order("sticker")
    assert g.stock["sticker"] <= const.STOCK_MAX and not g.order("sticker")  # 在庫には上限
    g = _shop_owner()
    g.order("towel", "small")
    g.events.clear()
    while g.stock["towel"]:
        g.sell_goods(_shopper(g))
    assert ("sold_out", 0, 0, "towel") in g.events
    sold = g.goods_month["towel"]
    g.month = 5
    g._close_goods()
    g.order("towel")
    assert g.goods_months_left("towel") == g.stock["towel"] / sold and g.goods_months_left("hat") is None


def test_goods_lot_sizes_trade_unit_cost_for_leftover_risk():
    """仕入れる量: 少なめは割高、大量は割安。払ったお金は、その月の決算の「グッズ仕入れ」に出る。在庫には保管代。"""
    g = _shop_owner()
    small, normal, large = (g.order_cost("hat", size) / g.order_units("hat", size) for size in ("small", "normal", "large"))
    assert small > normal > large and normal == const.GOODS["hat"]["cost"]
    assert g.order_units("hat", "small") < const.GOODS["hat"]["lot"] < g.order_units("hat", "large")
    base = eco.monthly_costs(g)["rent"]
    cost = g.order_cost("hat", "large")
    before = g.funds
    assert g.order("hat", "large") and g.funds == before - cost and g.month_goods == cost
    assert eco.monthly_costs(g)["rent"] == base + const.STORAGE_PER_ITEM * g.stock["hat"]
    g.month = 5   # 年度替わり（型落ちの処分）ではない月
    g._close_month()
    assert g.history[-1]["costs"]["goods"] == cost and g.month_goods == 0
    for size, _, _ in const.GOODS_LOTS:
        assert size in text_ja.GOODS_LOTS and size in text_ja.GOODS_LOT_NOTES


def test_leftover_goods_lose_money():
    """売れ残り: 4 月はハットと T シャツが型落ち（仕入れ値の半分で処分）。ステッカーは期限が切れない。"""
    g = _shop_owner()
    for item in ("hat", "tshirt", "towel", "sticker"):
        g.order(item)
    sticker = g.stock["sticker"]
    g.month = 5
    g._close_goods()
    assert g.stock["sticker"] == sticker and g.stock["hat"] > 0
    g.month, before = 12, g.funds
    back = int((g.stock["hat"] * const.GOODS["hat"]["cost"] + g.stock["tshirt"] * const.GOODS["tshirt"]["cost"])
               * const.GOODS_CLEARANCE)
    g.events.clear()
    g._close_goods()
    assert g.stock["hat"] == 0 and g.stock["tshirt"] == 0 and g.stock["towel"] > 0
    assert g.funds == before + back and ("clearance", 0, 0, back) in g.events


def test_goods_ordered_before_april_are_next_seasons():
    """2 月・3 月に仕入れたハットと T シャツは来年度の新作: 4 月に型落ちしない。今年度のぶんから先に売れる。"""
    g = _shop_owner()
    g.month = 9                                  # 1 月: まだ今年度のぶん
    assert not g.new_season_goods() and g.order("hat")
    old = g.stock["hat"]
    assert g.goods_old("hat") == old
    g.month = 11                                 # 3 月: いま仕入れるぶんは新作
    assert g.new_season_goods() and g.order("hat") and g.order("towel")
    new = g.stock["hat"] - old
    assert g.stock_new["hat"] == new and g.goods_old("hat") == old
    g.month, before = 12, g.funds
    g.events.clear()
    g._close_goods()                             # 年度替わり: 今年度のぶんだけ処分
    back = int(old * const.GOODS["hat"]["cost"] * const.GOODS_CLEARANCE)
    assert g.stock["hat"] == new and g.stock_new["hat"] == 0 and g.funds == before + back
    assert ("clearance", 0, 0, back) in g.events


def test_monthly_auto_order_follows_last_months_demand():
    """毎月の発注: 先月ほしがられた数（売れた数 ＋ 品切れで買えなかったぶん）の 8 割・同じ・1.2 倍が、在庫があっても月のはじめにとどく。お金がなければとどかない。"""
    g = _shop_owner()
    assert not g.set_goods_auto("hat", "huge") and not g.set_goods_auto("soap", "same")
    funds = g.funds
    small = g.order_units("hat", "small")
    assert g.set_goods_auto("hat", "same") and g.goods_auto["hat"] == "same"
    assert g.stock["hat"] == small and g.funds < funds                     # 売れた月がまだなく、在庫もない: 少なめを 1 回ぶん
    g.month = 5
    g._close_goods()
    assert g.stock["hat"] == small                                         # 先月売れていなくて在庫がある: とどかない
    g.goods_wanted["hat"] = 1_000
    g.events.clear()
    funds = g.funds
    g._close_goods()                                                       # 先月 1,000 個: 在庫があっても 1,000 個とどく
    assert g.goods_wanted_last["hat"] == 1_000 and g.stock["hat"] == small + 1_000
    cost = 1_000 * const.GOODS["hat"]["cost"]                              # ふつうの量（500 個）以上・大量（1,500 個）未満: ふつうの値段
    assert g.funds == funds - cost and ("auto_ordered", 0, 0, cost) in g.events
    assert g.auto_units("hat", "low") == 800 and g.auto_units("hat", "high") == 1_200 and g.auto_units("hat", "") == 0
    assert g.auto_cost("hat", "low") == 800 * const.GOODS["hat"]["cost"]
    g.goods_wanted_last["hat"] = 2_000                                            # たくさん売れる店は、まとめて安く入る
    assert g.auto_cost("hat", "same") == 2_000 * round(const.GOODS["hat"]["cost"] * 0.8)
    g.goods_wanted_last["hat"] = const.GROUP                                      # 少ない店は割高
    assert g.auto_cost("hat", "same") == const.GROUP * round(const.GOODS["hat"]["cost"] * 1.25)
    g.goods_wanted["hat"], g.funds = 1_000, 0
    stock = g.stock["hat"]
    g.events.clear()
    g._close_goods()
    assert g.stock["hat"] == stock and ("auto_order_failed", 0, 0, 1) in g.events
    g.funds = funds
    assert g.set_goods_auto("hat", "") and g.stock["hat"] == stock        # やめる: もうとどかない
    g.goods_wanted["hat"] = 1_000
    g._close_goods()
    assert g.stock["hat"] == stock and g.stock["towel"] == 0
    g.set_goods_auto("towel", "high")                                      # 在庫の上限まで
    g.stock["towel"], g.goods_wanted["towel"] = const.STOCK_MAX - 100, 1_000
    g._close_goods()
    assert g.stock["towel"] == const.STOCK_MAX
    g.month, g.goods_wanted["tshirt"] = 10, 600                             # 2 月・3 月にとどくぶんは、来年度の新作
    g.stock["tshirt"] = 300
    g.set_goods_auto("tshirt", "same")
    g._close_goods()
    assert g.new_season_goods() and g.stock["tshirt"] == 900 and g.stock_new["tshirt"] == 600
    g = rich()                                                             # 売店がなければ、とどかない
    for r in [r for r in g.rooms if r["kind"] == "shop"]:
        g.demolish(r["id"])
    funds = g.funds
    assert g.set_goods_auto("hat", "same") and g.stock["hat"] == 0
    g._close_goods()
    assert g.stock["hat"] == 0 and g.funds == funds
    for mode, _ in const.GOODS_AUTO:
        assert len(text_ja.GOODS_AUTO[mode]) <= 6
    g = _shop_owner()                                                      # ほしがられた数は、品切れでも数える
    g.order("sticker", "small")
    for _ in range(40):
        g.sell_goods(_shopper(g, "sauner", 2))
    assert sum(g.goods_wanted.values()) == 40 * const.GROUP and g.goods_wanted["hat"] > 0 == g.goods_month["hat"]
    assert g.goods_missed == 40 * const.GROUP - g.goods_month["sticker"]
    g.month = 5
    g._close_goods()
    assert g.goods_wanted_last["hat"] > 0 and sum(g.goods_wanted.values()) == 0
    again = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert again.goods_wanted_last == g.goods_wanted_last
    assert Game.from_dict(dict(g.to_dict(), goods_wanted_last={"hat": -1})).goods_wanted_last["hat"] == 0


def test_each_good_has_its_own_fans():
    """品ごとに喜ぶ客がちがう: ハットはガチ勢、T シャツは家族とビギナー、タオルは風呂好き。"""
    g = _shop_owner()
    like = g.goods_like
    assert like("hat", _shopper(g, "sauner", 2)) > like("hat", _shopper(g, "sauner", 1)) > like("hat", _shopper(g, "family"))
    assert like("tshirt", _shopper(g, "family", 0)) > like("tshirt", _shopper(g, "family", 1)) > like("tshirt", _shopper(g, "sauner", 1))
    assert like("towel", _shopper(g, "bather")) > like("towel", _shopper(g, "worker"))
    g.stock = dict.fromkeys(const.GOODS_ORDER, const.STOCK_MAX)
    bought = [g.sell_goods(_shopper(g, "sauner", 2)) for _ in range(60)]
    assert bought.count("hat") > bought.count("tshirt") and bought.count("hat") > bought.count("towel")
    for item in const.GOODS_ORDER:
        assert item in text_ja.GOODS_NAMES and item in text_ja.GOODS_FANS


def test_goods_sell_better_as_the_shop_gets_popular():
    g = rich()
    g.buzz, g.fans = 0.0, 0.0
    g.reviews = [2] * 20
    low = g.goods_appeal()
    g.reviews = [5] * 20
    g.buzz = const.BUZZ_MAX
    high = g.goods_appeal()
    assert 0 < low < high <= 1.0
    g.buzz = 0.0   # サウナーはよく買う。ガチ勢はさらに
    assert g.goods_appeal(_shopper(g, "family")) < g.goods_appeal(_shopper(g, "sauner", 0)) < g.goods_appeal(_shopper(g, "sauner", 2))
    assert const.CUSTOMER["sauner"]["p_shop"] > const.CUSTOMER["bather"]["p_shop"]
    g.buzz, g.goods_sold = 0.0, 50                 # 売れたグッズは歩く広告
    const_viral = dict(const.VIRAL)
    try:
        const.VIRAL["chance"] = 0.0
        g._update_reach()
    finally:
        const.VIRAL.update(const_viral)
    assert g.buzz >= 50 * const.GOODS_BUZZ and g.goods_sold == 0


def test_own_goods_add_character_and_show_up_on_customers():
    g = _shop_owner()
    base = judging.character(g)
    g.order("hat")
    assert judging.character(g) == base           # 1 種類ではまだ
    g.order("towel")
    assert judging.character(g) == base + const.GOODS_CHARACTER[1]
    assert g.goods_owners("hat") == 0             # 売れた数がたまると、身につけて来る客がふえる（見た目だけ）
    g.stock["towel"] = 0
    assert g.sell_goods(_shopper(g, skill=2)) == "hat" and g.goods_total["hat"] == const.GROUP
    assert 0 < g.goods_owners("hat") < const.GOODS_OWNERS["max"]
    g.goods_total["hat"] = 10 ** 6
    assert g.goods_owners("hat") == const.GOODS_OWNERS["max"]


def test_goods_state_is_saved_and_older_saves_still_load():
    g = _shop_owner()
    g.month = 11
    g.order("hat")
    g.set_goods_auto("towel", "high")
    g.sell_goods(_shopper(g))
    data = g.to_dict()
    g2 = Game.from_dict(json.loads(json.dumps(data)))
    assert g2.stock == g.stock and g2.stock_new == g.stock_new and g2.goods_auto == g.goods_auto
    assert g2.goods_total == g.goods_total and g2.goods_missed_last == g.goods_missed_last
    for bad in (dict(stock={"hat": 1}), dict(stock=dict(g.stock, hat=10 ** 9)), dict(stock_new={"hat": 10 ** 9, "tshirt": 0}),
                dict(goods_auto={"hat": True}), dict(goods_auto=dict(g.goods_auto, hat="huge")),
                dict(goods_auto=dict(g.goods_auto, hat=["same"]))):
        g3 = Game.from_dict(dict(data, **bad))                             # おかしな値は初期値から
        assert g3 is not None
        key = next(iter(bad))
        assert getattr(g3, key) == getattr(Game(1, "lab"), key)
    old = {k: v for k, v in data.items() if k not in ("stock", "stock_new", "goods_auto")}
    old.update(shelf={"hat": True, "tshirt": False, "towel": False, "drink": True},  # ドリンクだったころの名前 goods_tier=dict.fromkeys(const.GOODS_ORDER, 2),
               design_year=1)                                              # 棚に置くだけだったころのセーブ
    g4 = Game.from_dict(old)
    assert g4 is not None and g4.funds == g.funds
    assert g4.stock == {"hat": const.GOODS["hat"]["lot"], "tshirt": 0, "towel": 0, "sticker": const.GOODS["sticker"]["lot"]}
    assert g4.goods_auto == {"hat": "same", "tshirt": "", "towel": "", "sticker": "same"}
    older = {k: v for k, v in data.items() if k not in ("stock_new", "goods_auto")}   # もっと前の、在庫だけのセーブ
    g5 = Game.from_dict(older)
    assert g5.stock == g.stock and g5.stock_new == {"hat": 0, "tshirt": 0} and g5.goods_auto == dict.fromkeys(const.GOODS_ORDER, "")
    assert Game.from_dict(dict(data, goods_last={"hat": -1})).goods_last["hat"] == 0
    lim = dict(data, limited=dict(kind="summer", units=500, left=10, months=1, tier=2), limited_ticket={"kind": "x"})
    g6 = Game.from_dict(lim)                                               # 限定品があったころのセーブ: 残りはお金で戻る
    assert g6.funds == g.funds + 10 * 1_500 and not hasattr(g6, "limited")
    assert Game.from_dict(dict(data, limited="x", limited_ticket=3)).funds == g.funds



def test_fans_limit_and_tips_tell_how_to_grow_the_master():
    """熱波師のファン: いまのやり方で落ち着く人数と、まだ打てる手（回数・研修・技）が分かる。頭打ちは一度だけ知らせる。"""
    g = rich()
    assert g.fans_limit() == 0 and g.fans_tips() == []                      # 熱波師がいない
    if not any(r["kind"] == "loyly" for r in g.rooms):
        x, side = g.find_space("loyly")
        g.build("loyly", 0, x, side)
    g.staff["aufguss"] = dict(level=1, wage=2000, ask=1000, morale=70, trait=None)
    g.loyly = len(const.LOYLY_BONUS) - 1
    assert g.fans_tips() == ["train", "move"]
    low = g.fans_limit()
    assert 0 < low < const.FANS["star"]                                     # Lv1・タオルのままでは名物に届かない
    g.fans, seen = 0.0, 0
    for _ in range(60):
        g.events.clear()
        g._update_fans()
        seen += sum(e[0] == "fans_stuck" for e in g.events)
    assert seen == 1 and abs(g.fans - low) <= 1                            # 落ち着く人数は、見こみどおり
    g.staff["aufguss"]["level"] = 3
    assert g.fans_tips() == ["move"] and g.fans_limit() > const.FANS["star"]
    g.loyly = 1
    assert g.fans_tips() == ["loyly", "move"]
    for key in ("loyly", "train", "move"):
        assert key in text_ja.FANS_TIPS


def test_move_style_stays_in_the_room_but_waits_for_a_skilled_master():
    """技は部屋に残る。熱波師がいない・腕が足りないあいだは効かず、要る Lv が分かる。ファンは解雇で 0 に。"""
    g = rich()
    if not any(r["kind"] == "loyly" for r in g.rooms):
        x, side = g.find_space("loyly")
        g.build("loyly", 0, x, side)
    room = next(r for r in g.rooms if r["kind"] == "loyly")
    g.staff["aufguss"] = dict(level=3, wage=2000, ask=1000, morale=70, trait=None)
    g.styles[str(room["id"])] = {"move": "show"}
    g.fans = 400.0
    assert g.style_waiting(room["id"], "move") == 0 and g.style_spec(room["id"], "move")["fun"] == const.STYLES["move"]["show"]["fun"]
    assert g.fire("aufguss")
    g._update_fans()
    assert g.fans == 0 and g.style(room["id"])["move"] == "show"            # 技は残る
    assert g.style_waiting(room["id"], "move") == const.STYLES["move"]["show"]["level"]
    assert g.style_spec(room["id"], "move") == const.STYLES["move"]["towel"]  # いまは標準として数える
    g.staff["aufguss"] = dict(level=1, wage=2000, ask=1000, morale=70, trait=None)
    assert g.style_waiting(room["id"], "move") == 3
    g.staff["aufguss"]["level"] = 3                                         # 育てれば、買い直さずに効く
    assert g.style_waiting(room["id"], "move") == 0
    assert g.style_waiting(room["id"], "wood") == 0


def test_shrinking_a_full_room_moves_the_guests_on():
    """満席の部屋をせまくしても落ちない: なくなった席の客は次へ進み、席の数と名簿がそろう（実機で落ちた）。"""
    g = rich()
    room = next((r for r in g.rooms if r["kind"] == "restaurant"), None)
    if room is None:
        x, side = g.find_space("restaurant", w=4)
        room = g.room(g.build("restaurant", 0, x, side, w=4))
    while g.can_shrink(room["id"]) is False and g.expand(room["id"], "w"):
        pass
    fac = g.world.by_id[room["id"]]
    guests = []
    for i in range(len(fac.spots)):                                        # 満席にする
        cu = _shopper(g)
        cu.facility, cu.spot, cu.state = fac, i, "use"
        fac.occupants[i] = cu
        g.customers.append(cu)
        guests.append(cu)
    before = len(fac.spots)
    assert g.shrink(room["id"])
    assert len(fac.spots) < before and len(fac.occupants) == len(fac.spots)
    moved = [cu for cu in guests if cu.facility is not fac]
    assert len(moved) == before - len(fac.spots) and all(cu.spot is None or cu.facility is not fac for cu in moved)
    assert fac.free_spot() is None or fac.free_spot() < len(fac.spots)
    for _ in range(600):                                                   # そのまま進めても落ちない
        g.step()


def test_goods_score_follows_the_stock():
    """審査の「物」: 在庫のある品の数で決まる。4 品そろえると満点、切らすと下がる。"""
    g = _shop_owner()
    assert g.goods_score() == 0
    g.order("sticker")
    assert g.goods_score() == round(const.ASPECT_MAX * (0.7 / 4 + 0.3))   # ステッカーだけでも、自分の店のグッズ
    g.order("hat")
    assert g.goods_score() == round(const.ASPECT_MAX * (0.7 * 2 / 4 + 0.3)) < const.ASPECT_MAX
    for item in const.GOODS_ORDER:
        g.order(item)
    assert g.goods_score() == const.ASPECT_MAX
    g.stock["hat"] = 0
    assert g.goods_score() < const.ASPECT_MAX


def test_every_award_says_what_it_praises():
    for key in judging.AWARDS:
        assert key in text_ja.AWARDS and 0 < len(text_ja.AWARD_NOTES[key]) <= 14


def test_being_selected_brings_more_guests_next_year():
    base = dict(hats=1, awards=["towel"])
    plain = judging.fame(dict(base, selected=False))
    assert plain == judging.fame(base) == 1 + const.FAME_PER_HAT + const.FAME_PER_AWARD   # 古い結果（selected なし）も読める
    assert abs(judging.fame(dict(base, selected=True)) - (plain + const.FAME_SELECTED)) < 1e-9


def test_rookie_award_is_for_the_first_year_only():
    assert const.ROOKIE_YEARS == 1 and const.ROOKIE_TOTAL > 50      # 何もしない店（1 年目 49～51 点）では取れない
    g = rich()
    first = judging.judge(g, []) if hasattr(judging, "judge") else None
    assert first is None or "rookie" not in first["awards"]         # 調査員が来なければ点がなく、取れない


def test_guest_stats_tell_who_came_last_month():
    """どんなお客さんが多かったか: 帰った客を客層・慣れごとに数え、月がわりに「先月」に移す。"""
    g = rich()
    assert g.guest_report()["total"] == 0 and g.guest_report()["month"] == "now"
    for _ in range(const.TICKS_PER_MONTH * 3):
        g.step()
        if g.month_served >= 3:
            break
    now = g.guest_report()
    assert now["month"] == "now" and now["total"] == g.month_served * const.GROUP > 0
    assert sum(n for _, n, _, _ in now["types"]) == sum(n for _, n, _, _ in now["skills"]) == now["total"]
    assert sum(row[1] for row in now["visits"]) == now["total"] and [k for k, *_ in now["visits"]] == ["new", "repeat"]
    assert abs(sum(share for _, _, share, _ in now["types"]) - 1) < 1e-9
    assert all(1 <= stars <= 5 for _, n, _, stars in now["types"] if n)
    month = g.month
    while g.month == month:
        g.step()
    last = g.guest_report()
    assert last["month"] == "last" and last["total"] >= now["total"]
    assert [k for k, *_ in last["types"]] == list(const.CUSTOMER) and [k for k, *_ in last["skills"]] == [0, 1, 2]
    for k in const.CUSTOMER:
        assert k in text_ja.CUSTOMER_TYPES
    data = g.to_dict()
    again = Game.from_dict(json.loads(json.dumps(data)))
    assert again.guest_stats_last == g.guest_stats_last and again.guest_stats == g.guest_stats
    old = {k: v for k, v in data.items() if not k.startswith("guest_stats")}      # 古いセーブ・おかしな値は 0 から
    assert Game.from_dict(old).guest_report()["total"] == 0
    for bad in ({"sauner": [1, 2]}, dict(data["guest_stats_last"], sauner=[-1, 0]), dict(data["guest_stats_last"], sauner="x")):
        assert Game.from_dict(dict(data, guest_stats_last=bad)).guest_stats_last == Game._new_guest_stats()
    _lean_to(g, True)                                                      # ガチ勢寄りの店にすると、次の月はガチ勢がふえる
    month = g.month
    while g.month == month:
        g.step()
    assert g.guest_report()["skills"][2][2] > last["skills"][2][2]


def test_new_guests_and_repeaters():
    """新規とリピーター: はじめはみんな新規。常連が育つとリピーターが来る。宣伝でふえるのは新規。"""
    g = G(1)
    assert g.regulars == 0 and g.repeat_share() == 0                       # 開業のとき: みんな新規
    assert Game(1, "city").regulars > 0 and Game(1, "city").repeat_share() > 0.3   # 銭湯を継ぐ地方都市は、先代からの常連がいる
    thin, thick = G(1), G(1)
    thick.regulars = const.REGULARS_MAX
    w = thick.stage["channels"]["regular"]
    assert 0 < thick.repeat_share() < 1 and abs(thick.repeat_share() - w * thick.regulars / sum(
        thick.stage["channels"][k] * thick.channels()[k] for k in thick.stage["channels"])) < 1e-9
    for g2 in (thin, thick):
        for _ in range(400):
            g2._arrive()
    assert not any(cu.repeat for cu in thin.customers)
    share = sum(cu.repeat for cu in thick.customers) / len(thick.customers)
    assert abs(share - thick.repeat_share()) < 0.01                        # 割合どおりに来る
    thick = Game(1, "tokyo")
    thick.regulars, thick.funds = const.REGULARS_MAX, 10 ** 8
    before, rate = thick.repeat_share(), thick.arrival_rate()
    assert thick.run_ad("flyer")                                           # チラシ: 来店はふえ、ふえたぶんは新規
    assert thick.arrival_rate() > rate and thick.repeat_share() < before
    assert abs(thick.arrival_rate() * thick.repeat_share() - rate * before) < 1e-12   # リピーターの来る数は変わらない
    for key in ("new", "repeat"):
        assert key in text_ja.GUESTS_VISITS and key in text_ja.GUESTS_BACK and key in const.RETURN_STARS
    g = G(1)
    run(g, MONTH * 6)                                                      # 回すと、常連が育つ
    assert g.regulars > 0 and g.repeat_share() > 0


def test_becoming_a_repeater_has_a_hurdle():
    """リピーターになるハードル: 新規は★4 から「また来たい」。リピーターは★3 でも続けて来る。その割合で常連が育つ。"""
    assert const.RETURN_STARS["new"] > const.RETURN_STARS["repeat"]
    g = G(1)
    run(g, MONTH)
    month = g.month
    while g.month == month:
        g.step()
    stats = g.guest_stats_last
    for key in ("new", "repeat"):
        n, stars, back = stats[key]
        assert 0 <= back <= n and n <= stars <= 5 * n
    assert stats["new"][2] + stats["repeat"][2] == sum(stats[k][2] for k in const.CUSTOMER)
    rep = g.guest_report()
    assert all(0 <= row[4] <= 1 for row in rep["visits"])
    for stars, repeat, back in ((3, False, 0), (4, False, 1), (2, True, 0), (3, True, 1)):
        g2 = G(1)
        cu = _shopper(g2)
        cu.repeat, cu.paid = repeat, True
        cu.stars = lambda price, fair, s=stars: s
        g2._review(cu)
        assert g2.month_happy == back and g2.guest_stats["repeat" if repeat else "new"] == [1, stars, back]
    g3 = G(1)                                                              # また来たい客が多いほど、常連が育つ
    g3.month_served, g3.month_happy = 100, 100
    g3._update_reach()
    assert g3.regulars > 0


def test_crowded_shop_is_flagged_for_ads():
    """満員ぎみの店は is_crowded になる（宣伝メニューで「効きにくい」と出すため）。"""
    g = Game(1, "lab")
    assert not g.is_crowded()
    g.review_keys = ["crowded"] * 3 + ["pricey"]
    g.reviews = [2] * 4
    assert g.is_crowded()
    g.review_keys, g.reviews = [], []
    g.stats["served"], g.stats["skips"] = 20, 1
    assert not g.is_crowded()
    g.stats["skips"] = 5
    assert g.is_crowded()


def test_water_can_go_single_digit_for_hardcore():
    """水風呂は 7℃ まで下げられる。1 けたはガチ勢には合い、ふつうの人とビギナーにはつめたすぎる。電気代も増える。"""
    from sim.customer import water_quality
    assert const.WATER_RANGE[0] == 7
    g = G(1)
    fac = next(f for f in g.world.facilities if f.kind == "water")

    def at(temp, skill):
        g.water_temp = temp
        return water_quality(g, fac, skill)
    assert at(9, 2) == at(7, 2) == 1.0 > at(16, 2)        # ガチ勢は 1 けたでも下がらない
    assert at(16, 1) > at(12, 1) > at(9, 1)               # ふつうの人は 15～17℃
    assert at(9, 0) == const.MIN_QUALITY                  # ビギナーには無理
    g.water_temp = 12
    twelve_lean = g.guest_lean()
    g.water_temp = 8
    assert g.guest_lean() > twelve_lean                   # 1 けたにすると、さらにガチ勢寄りになる
    g.water_temp = 12
    twelve = energy_cost(g)
    g.water_temp = 7
    assert energy_cost(g) > twelve


def test_goods_score_looks_at_the_whole_year():
    """「物」の点は、調査員が来た日の棚ではなく、1 年のあいだにほしい品が棚にあった割合で決まる。"""
    g = G(1)
    for item in const.GOODS_ORDER:
        g.stock[item] = 1_000
    full = g.goods_score()
    g.goods_fill = [100, 100]                 # 1 年ずっと買えた
    for item in ("towel", "sticker"):
        g.stock[item] = 0                     # 調査員が来た日に、たまたま 2 品が切れていた
    assert g.goods_score(0.5) == full
    g.goods_fill = [100, 40]                  # 品切れが多かった年は、その日に棚がいっぱいでも低い
    for item in const.GOODS_ORDER:
        g.stock[item] = 1_000
    assert g.goods_score(1.0) < full
    g.goods_fill = [3, 0]                     # まだほとんど売れていない: その日の棚で見る
    assert g.goods_score(1.0) == full
    data = g.to_dict()
    assert Game.from_dict(data).goods_fill == [3, 0]
    del data["goods_fill"]                    # 古いセーブ
    assert Game.from_dict(data).goods_fill == [0, 0]
    data["goods_fill"] = [1, 5]               # こわれた値
    assert Game.from_dict(data).goods_fill == [0, 0]


def test_goods_are_scored_even_when_no_judge_reached_the_shop():
    """売店のある店で、調査員がだれも売店に寄れなかった年も、「物」は 1 年の品ぞろえでつく（0 点にならない）。"""
    from sim import judging
    g = G(1)
    spot = g.find_space("shop")
    assert g.build("shop", 0, spot[0], spot[1]) is not None
    for item in const.GOODS_ORDER:
        g.stock[item] = 1_000
    g.goods_fill = [50, 50]
    visit = dict.fromkeys(judging.VISIT_ASPECTS, 0.0)
    visit.update(judge="hot", seen=["place", "hosp"])
    assert judging.judge(g, [visit])["scores"]["goods"] == g.goods_score() > 0


def test_beginner_shop_gets_more_from_ads_and_keeps_beginners():
    """ビギナー寄りの店は宣伝がよく効き、ビギナーの新規は★3 でもまた来たいと思う。"""
    base, begin = Game(1, "tokyo"), Game(1, "tokyo")
    for room in begin.rooms:
        if room.get("temp") is not None:
            room["temp"] = 76
    begin.water_temp = 20
    assert begin.guest_lean() < -const.LEAN_NAME and begin.ad_power() > base.ad_power() == 1.0
    assert begin.ad_effect("flyer") > base.ad_effect("flyer")
    before = begin.channels()["walk"]
    begin.funds = base.funds = 10**8
    assert begin.run_ad("flyer") and base.run_ad("flyer")
    assert begin.channels()["walk"] / before > base.channels()["walk"] > 1
    assert const.RETURN_STARS_BEGINNER < const.RETURN_STARS["new"]


def test_manner_sign_costs_some_atmosphere():
    """マナー掲示は、マナーを上げる代わりに、審査の「場」を少し下げる（一択にしない）。"""
    from sim import judging
    from sim.customer import Customer

    def place(sign):
        g = G(1)
        g.rules["sign"] = sign
        cu = next(iter(g.customers), None) or Customer(g.rng, "sauner", g.world.kinds())
        cu.inspector = "hot"
        return judging.visit(cu, g)["place"]
    assert place(False) - place(True) == const.SIGN_PLACE
    assert text_ja.RULE_HINTS["sign"] != "デメリットなし"


def test_sticker_replaces_drink_and_old_saves_carry_over():
    """ステッカー: 期限が切れない・売れると歩く広告・グッズの種類に数える。ドリンクだったころのセーブは引きつぐ。"""
    g = _shop_owner()
    assert "drink" not in const.GOODS and "sticker" in text_ja.GOODS_NAMES
    assert g.order("sticker") and g.goods_kinds() == 1
    stock = g.stock["sticker"]
    g._close_goods()
    assert g.stock["sticker"] == stock                                      # 月末に減らない（期限がない）
    g.goods_sold = 0
    for _ in range(40):
        g.sell_goods(_shopper(g, "family", 0))
    assert g.goods_month["sticker"] > 0 and g.goods_sold == g.goods_month["sticker"]  # 売れたぶんは歩く広告に数える
    old = g.to_dict()
    for name in ("stock", "goods_auto", "goods_month", "goods_last", "goods_total", "goods_wanted", "goods_wanted_last"):
        old[name] = {("drink" if k == "sticker" else k): v for k, v in old[name].items()}
    old["goods_history"] = [{"hat": 1, "tshirt": 2, "towel": 3, "drink": 4}]
    old["goods_total"]["drink"] = 77
    back = Game.from_dict(json.loads(json.dumps(old)))
    assert back.stock["sticker"] == g.stock["sticker"] and back.goods_total["sticker"] == 77
    assert back.goods_history == [{"hat": 1, "tshirt": 2, "towel": 3, "sticker": 4}]
    assert set(back.to_dict()["stock"]) == set(const.GOODS_ORDER)


def test_sticker_is_cheap_and_barely_profitable():
    """ステッカーはとても安くて、もうけはほとんど出ない。かさばらないので、保管代も安い。"""
    g = _shop_owner()
    sticker = const.GOODS["sticker"]
    others = [const.GOODS[k] for k in const.GOODS_ORDER if k != "sticker"]
    assert sticker["price"] < min(o["price"] for o in others) / 4                      # いちばん安い品の 1/4 より安い
    assert 0 < g.goods_margin("sticker") < min(o["price"] - o["cost"] for o in others) / 10   # もうけはごくわずか
    assert g.order_cost("sticker", "small") / g.order_units("sticker", "small") < sticker["price"]  # 少しだけ仕入れても赤字にはならない
    base = eco.monthly_costs(g)["rent"]
    assert g.order("sticker") and g.order("hat")
    assert g.goods_storage() == sticker["storage"] * g.stock["sticker"] + const.STORAGE_PER_ITEM * g.stock["hat"]
    assert eco.monthly_costs(g)["rent"] == base + g.goods_storage()
    assert sticker["storage"] * 12 < g.goods_margin("sticker")                         # 1 年置いても、保管代でもうけが消えない


def test_guests_wait_for_a_room_that_suits_them_rather_than_a_free_steam_room():
    """ドライサウナが満員でも、ガチ勢と審査員は空いているスチームに流れない（合う部屋に並ぶ）。ビギナーはスチームへ。"""
    from sim.customer import Customer
    import random
    g = rich(1, "tokyo")
    sauna = g.world.by_id[next(r for r in g.rooms if r["kind"] == "sauna")["id"]]
    steam = g.world.by_id[_put(g, "steam")]
    sauna.occupants = [object()] * len(sauna.occupants)   # ドライサウナは満員

    def choice(skill, inspector=False):
        cu = Customer(random.Random(1), "sauner", g.world.kinds(), inspector)
        cu.skill, cu.steps, cu.step = (cu.skill if inspector else skill), ["warm"], 0
        cu.next_step(g)
        return cu.facility

    assert choice(2) is sauna and choice(2, "hot") is sauna    # ガチ勢・熱の審査員は並ぶ
    assert choice(0) is steam                                   # ビギナーは、合うスチームへ
    score = lambda f, skill: g.warm_quality(f) * g.warm_match(f, skill)  # noqa: E731
    assert score(steam, 2) < const.WARM_PICKY * score(sauna, 2)


def test_tv_cm_shows_up_on_the_sauna_room_tv():
    """テレビ CM を流すと、サウナ室にテレビがある店では「うちの店の CM が映った」と知らせが出る（流れている月ごと）。"""
    g = rich(1, "tokyo")
    g.funds = 500_000_000
    sauna = next(r for r in g.rooms if r["kind"] == "sauna")
    assert g.run_ad("tv_cm") and not [e for e in g.events if e[0] == "tv_cm_seen"]   # テレビがなければ出ない
    g.ads.clear()
    assert g.set_style(sauna["id"], "sound", "tv")
    g.events.clear()
    buzz = g.buzz = 0.0
    assert g.run_ad("tv_cm")
    assert ("tv_cm_seen", sauna["id"], 0, 0) in g.events
    assert g.buzz >= buzz + const.TV_CM_SEEN_BUZZ
    seen = 0
    for _ in range(4):                                     # 流れている月（あと 2 か月）は、月はじめにも出る
        g.events.clear()
        g._close_month()
        seen += sum(e[0] == "tv_cm_seen" for e in g.events)
    assert seen == 2 and "tv_cm" not in g.ads
    assert "{name}" in text_ja.MSG_TV_CM_SEEN


def test_inspector_still_inside_at_the_announcement_is_judged():
    """発表のときにまだ店にいる審査員も、そこまでの体験で採点に入れる。帰るときに、来年のぶんとして数え直さない。"""
    from sim.customer import Customer
    import random
    g = rich(1, "tokyo")
    g.inspections, g.inspector_tick = [], -1
    cu = Customer(random.Random(1), "bather", g.world.kinds(), inspector="yu")
    cu.sets_log.append((0.6, 1.0, 1.0))                # 水風呂と外気浴までは終えている
    g.customers.append(cu)
    g.visits = []
    g._close_year()
    result = g.judgments[-1]
    assert result["visits"] == 1 and result["scores"]["cold"] == const.ASPECT_MAX   # いなかったことにならない
    assert g.visits == [] and cu.judged
    g._review(cu)                                       # 発表のあとに帰っても、次の年の調査には入らない
    assert g.visits == []
    late = Customer(random.Random(2), "bather", g.world.kinds(), inspector="yu")
    g._review(late)                                     # 発表のあとに来た審査員は、ふつうに数える
    assert len(g.visits) == 1


def test_room_panel_shows_the_status_at_a_glance():
    """部屋をタップすると、いまの状況（人数・温度・ストーブ・12 分計があるか）が、パネルのとなりの札に出る。"""
    from view.panel import Panel
    from view.layout import Layout
    g = rich(1, "tokyo")

    class Font:
        def text_width(self, s):
            return 8 * len(s)
    panel = Panel(g, Layout(const.CORE_W), Font(), lambda *a, **k: None)
    assert panel.status() is None and panel.status_rect() is None    # 部屋をえらんでいなければ出ない
    sauna = next(r for r in g.rooms if r["kind"] == "sauna")
    panel.open_room(sauna["id"])
    chips = lambda: {text: tone for _, text, tone in panel.status()["chips"]}  # noqa: E731
    fac = g.world.by_id[sauna["id"]]
    st = panel.status()
    assert (st["name"], st["used"], st["capacity"], st["queue"]) == (text_ja.FACILITIES["sauna"][0], 0, fac.capacity, 0)
    assert chips()[f"{sauna['temp']}℃"] == "main"
    assert text_ja.STATUS_STOVE.format(name=text_ja.STOVE_NAMES[sauna["stove"]]) in chips()
    timer = text_ja.ITEMS["timer"][0]
    assert chips()[text_ja.STATUS_ITEM_NONE.format(name=timer)] == "off"   # 12 分計がない: うすく出る
    assert g.buy_item("timer")
    assert chips()[timer] == "on"                                          # 置いたら、明るく出る
    g.change_room_temp(sauna["id"], 1)
    assert f"{sauna['temp']}℃" in chips()                                 # 温度を変えたら、すぐ変わる
    fac.queue.append(object())
    assert panel.status()["queue"] == 1
    water = next(r for r in g.rooms if r["kind"] == "water")
    panel.open_room(water["id"])
    assert chips()[f"{g.water_temp}℃"] == "main" and panel.status()["name"] == text_ja.FACILITIES["water"][0]
    for room in g.rooms:                                                   # どの部屋でも、パネルに重ならず、画面に収まる
        panel.open_room(room["id"])
        x, y, w, h = panel.status_rect()
        px, py, pw, ph = panel.rect()
        assert (y + h <= py or y >= py + ph) and x + w <= px + pw and y >= const.HUD_H


def test_build_list_can_be_narrowed_by_genre_tabs():
    """建てる一覧は、上のタブ（サウナ・水風呂・お風呂…）でジャンルごとにしぼれる。"""
    from view.panel import Panel, GENRES
    from view.layout import Layout
    g = rich(1, "tokyo")
    g.unlocked = list(const.UNLOCK_RATING)

    class Font:
        def text_width(self, s):
            return 8 * len(s)
    panel = Panel(g, Layout(const.CORE_W), Font(), lambda *a, **k: None)
    panel.open_empty(0, g.gate[1] + 1, "up")
    everything = panel._cards()
    assert panel.genre == "all" and set(text_ja.GENRES) == {key for key, _ in GENRES}
    tabs = dict(panel._tab_rects())
    assert list(tabs)[0] == "all" and {"warm", "water", "bath"} <= set(tabs)
    x, y, w, h = tabs["warm"]
    assert panel.tap(x + 2, y + 2) and panel.genre == "warm"
    warm = [k for _, k in panel._cards()]
    assert warm and set(warm) <= set(fa.WARM_KINDS) and {"sauna", "steam", "salt"} <= set(warm)
    x, y, w, h = tabs["water"]
    panel.scroll = 30
    panel.tap(x + 2, y + 2)
    assert {k for _, k in panel._cards()} <= {"water", "single"} and panel.scroll == 0   # タブを変えたら、はじめから
    assert panel.point(("build", "shop")) and panel.genre == "all"                    # 案内がさすときは「すべて」に戻す
    assert panel._cards() == everything
    shown = [card for key in tabs if key != "all" for card in (panel.set_genre(key) or panel._cards())]
    assert sorted(shown) == sorted(everything)                                        # どのカードも、どこかのタブに入る
    panel.set_genre("bath")
    panel.close()
    panel.open_empty(0, 1, "down")
    assert panel.genre == "all"                                                       # 開き直すと「すべて」
    for _, rect in panel._tab_rects():
        assert rect[0] >= 0 and rect[0] + rect[2] <= const.CORE_W


def test_each_water_bath_has_its_own_temperature():
    """水風呂は部屋ごとに水温を決められる。経営メニューの水温は全室まとめて（部屋ごとの水温はそろう）。"""
    from sim.customer import water_quality
    g = rich(1, "tokyo")
    first = next(r for r in g.rooms if r["kind"] == "water")
    second = g.room(_put(g, "water"))
    base = g.water_temp
    assert g.water_temp_of(first["id"]) == g.water_temp_of(second["id"]) == base
    for _ in range(base - 9):
        assert g.change_room_temp(second["id"], -1)                    # 2 つ目だけ 9 ℃ に
    assert (g.water_temp_of(first["id"]), g.water_temp_of(second["id"])) == (base, 9) and g.coldest_water() == 9
    mild, icy = g.world.by_id[first["id"]], g.world.by_id[second["id"]]
    assert water_quality(g, icy, 2) > water_quality(g, mild, 2)        # ガチ勢は冷たいほうが合う
    assert water_quality(g, mild, 0) > water_quality(g, icy, 0)        # ビギナーはぬるいほう
    cold = [p for p in g.guest_lean_parts() if p[0] == "cold"][0]
    assert cold[1] == 9                                                # 客層のかたむきは、いちばん冷たい水風呂で決まる
    low = const.WATER_RANGE[0]
    for _ in range(20):
        g.change_room_temp(second["id"], -1)
    assert g.water_temp_of(second["id"]) == low and not g.change_room_temp(second["id"], -1)   # 下限で止まる
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back.water_temps == {str(second["id"]): low}                # セーブに残る
    old = g.to_dict()
    del old["water_temps"]
    assert Game.from_dict(json.loads(json.dumps(old))).water_temps == {}   # 前のセーブ（この項目がない）も読める
    bad = g.to_dict()
    bad["water_temps"] = {"999": 10}
    assert Game.from_dict(json.loads(json.dumps(bad))).water_temps == {}   # ない部屋のぶんは捨てる
    g.change("water_temp", -1)
    assert g.water_temps == {} and g.water_temp_of(second["id"]) == base - 1   # 全室まとめて変えると、そろう
    single = g.room(_put(g, "single"))
    assert g.water_temp_of(single["id"]) == const.SINGLE_TEMP and not g.change_room_temp(single["id"], 1)


def _far_water(seed):
    """水風呂を、建物を広げきった右はしまで離した店。"""
    g = G(seed)
    g.funds += 10_000_000
    g.lot_width = g.stage["width"]
    g._rooms_changed()
    water = next(r for r in g.rooms if r["kind"] == "water")
    assert g.move_room(water["id"], g.lot_width - water["w"], "up")
    return g


def test_flow_factor_drops_with_walking_distance():
    from sim import world as w
    g = _far_water(1)
    by = {f.kind: f for f in g.world.facilities}
    stairs = loc.stairs_x(g.width)
    assert w.flow(None, by["water"], stairs) == 1.0                   # 起点がなければ下がらない
    assert w.flow(by["sauna"], by["rest"], stairs) == 1.0             # 廊下をはさんだ向かいは近い
    assert w.walk_cells(by["sauna"], by["water"], stairs) >= const.FLOW_FAR
    assert w.flow(by["sauna"], by["water"], stairs) == const.FLOW_MIN  # 遠くても下限まで
    near = G(1)
    by = {f.kind: f for f in near.world.facilities}
    assert w.flow(by["sauna"], by["water"], stairs) == 1.0            # はじめの間取りは下がらない
    by["rest"].floor = 1                                              # 階をまたぐと、階段を回るぶん遠い
    assert w.flow(by["water"], by["rest"], stairs) < 1.0


def test_far_water_bath_lowers_totonoi_and_gets_complaints():
    near, far = G(5), _far_water(5)
    run(near, MONTH * 6), run(far, MONTH * 6)
    assert "far" not in near.review_keys and "far" in far.review_keys
    assert far.year_stats["totonou"] < near.year_stats["totonou"]
    assert "far" in text_ja.MINUS_HINTS


def test_guests_pick_the_nearer_of_two_water_baths():
    g = _far_water(3)
    g.funds += 10_000_000
    assert g.build("water", 0, 10, "up", 2, 3)     # サウナのとなりにも、同じ水風呂
    near = next(f for f in g.world.facilities if f.kind == "water" and f.x == 10)
    far = next(f for f in g.world.facilities if f.kind == "water" and f.x != 10)
    run(g, MONTH - 1)                              # uses は月末に 0 に戻る
    assert near.uses > far.uses * 2


def test_flow_preview_tells_distance_before_building_or_moving():
    g = G(1)
    by = {r["kind"]: r for r in g.rooms}
    water, sauna = by["water"], by["sauna"]
    fac, cells, factor = g.flow_preview("water", 0, water["x"], water["w"], ignore=water["id"])
    assert fac.kind == "sauna" and cells == 3 and factor == 1.0        # いまの場所: サウナから 3 マス
    g.lot_width = g.stage["width"]
    g._rooms_changed()
    _, cells, factor = g.flow_preview("water", 0, g.width - 2, 2, ignore=water["id"])
    assert cells >= const.FLOW_FAR and factor == const.FLOW_MIN        # 右はしは遠い
    assert g.flow_preview("rest", 0, 20, 2)[0].kind == "water"         # 外気浴は水風呂から
    assert g.flow_preview("loyly", 0, 20, 4)[0].kind == "water"        # サウナ室は水風呂まで
    assert g.flow_preview("shop", 0, 0, 2) is None and g.flow_preview("decor:plant", 0, 0, 1) is None
    assert g.flow_preview("rest", 1, 0, 2)[2] < 1.0                    # 2 階の外気浴は、1 階の水風呂から階段を回る
    assert len(text_ja.FLOW_TAGS) == 3


def test_tokyo_is_indoors_downstairs_and_open_air_on_the_roof():
    g = G(1, "tokyo")
    D = const.ROOM_D
    assert "indoor_rest" in g.kinds and "rest" not in g.kinds             # 開業時は内気浴
    assert not any(f.open for f in g.world.facilities)                     # 1 階に屋外はない
    assert g.can_place("water", 0, 12, "down", 2, D) and g.can_place("sauna", 0, 12, "down", 4, D)  # 手前の列も屋内
    assert not g.can_place("rest", 0, 12, "down", 3, D) and not g.can_place("open_bath", 0, 12, "down", 4, D)
    g.funds = 500_000_000
    assert g.buy_second_floor()
    for side in ("up", "down"):                                            # 屋上は奥も手前も屋外
        assert g.can_place("rest", 1, 3, side, 3, D) and g.can_place("open_bath", 1, 8, side, 4, D)
        assert not g.can_place("sauna", 1, 3, side, 4, D) and not g.can_place("water", 1, 3, side, 2, D)
    rid = g.build("rest", 1, 12, "up", 3, D)
    assert rid and g.world.by_id[rid].open and not g.world.by_id[rid].outdoor
    assert g.is_open(1, 0, "up") and not g.is_open(0, 12, "down")
    back = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert back is not None and len(back.rooms) == len(g.rooms)


def test_city_boiler_room_blocks_the_yard_and_moves_with_the_locker():
    g = G(1, "city")
    D = const.ROOM_D
    right = g.gate[1]
    assert g.spots() == [("boiler", "down", right, right + 6)]
    assert not g.can_place("rest", 0, right, "down", 2, D) and not g.can_place("rest", 0, right + 5, "down", 2, D)
    assert not g.can_place("decor", 0, right + 2, "down", 1, D)            # かざりも置けない
    assert g.can_place("rest", 0, right + 6, "down", 2, D)                 # ボイラー室の右は坪庭
    assert g.can_place("jet", 0, g.width - 3, "up", 3, D)                  # 奥の列はふさがない
    g.funds = 500_000_000
    assert g.build("restaurant", 0, 0, "down", 4, D)                       # ロビーの手前はうまる
    rest = next(r for r in g.rooms if r["kind"] == "rest")
    gap = rest["x"] - g.spots()[0][3]
    assert g.build("shop", 0, 4, "down", 2, D) and g.gate[1] == right + 1      # ロビーに売店: ロビーは 5 列なので、更衣室と浴場が 1 列ずれる
    assert next(r for r in g.rooms if r["kind"] == "rest")["x"] - g.spots()[0][3] == gap  # ずれても、ボイラー室との間は同じ
    locker = next(r for r in g.rooms if r["kind"] == "locker")
    for r in g.rooms:                                                      # どの部屋も、地形に重なっていない
        assert g.spot_ok(r["kind"], r["floor"], r["x"], "down" if r["y"] else "up", r["w"]) or r is locker


def test_mountain_river_makes_the_river_bath_and_forest_blocks_the_cabin():
    g = G(1, "mountain")
    D = const.ROOM_D
    river = g.river()
    water = next(f for f in g.world.facilities if f.kind == "water")
    assert river == (g.gate[1], g.gate[1] + 3) and water.outdoor       # 開業時の水風呂は川の上
    assert not g.can_place("rest", 0, river[0], "down", 2, D)              # 川には水風呂しか置けない
    assert not g.can_place("water", 0, river[1] - 1, "down", 2, D)         # 川からはみ出す水風呂も置けない
    g.funds = 500_000_000
    while g.extend():
        pass
    plain = g.build("water", 0, river[1] + 3, "down", 2, D)                # 川の外の庭にも、ふつうの水風呂は作れる
    inside = g.build("water", 0, g.gate[1] + 3, "up", 2, D)                # 小屋の中にも
    assert plain and inside
    assert not g.world.by_id[plain].outdoor and g.world.by_id[plain].open  # 屋外だが、川の水の上乗せはない
    forest = next(s for s in g.spots() if s[0] == "forest")
    assert forest[1:] == ("up", g.gate[1] + 13, g.width)
    assert not g.can_place("sauna", 0, forest[2], "up", 3, D) and g.can_place("rest", 0, forest[2], "down", 2, D)
    lab = G(1)
    assert lab.spots() == [] and lab.river() is None                       # 試験用のステージに地形はない


def test_rooftop_rest_is_better_and_baths_do_not_count_for_flow():
    from sim import world as w
    g = G(1, "tokyo")
    g.funds = 500_000_000
    assert g.buy_second_floor()
    roof = g.world.by_id[g.build("rest", 1, 12, "up", 3, const.ROOM_D)]
    assert roof.quality == pytest.approx(fa.quality("rest", 1) + const.ROOFTOP_QUALITY["rest"])  # 屋上は眺めのぶん良い
    city = G(1, "city")
    yard = next(f for f in city.world.facilities if f.kind == "rest")
    assert yard.quality == pytest.approx(fa.quality("rest", 1))                                  # 坪庭にはつかない
    assert city.flow_preview("jet", 0, 25, 3) is None and "bath" not in w.FLOW_PARTNERS           # お風呂は動線に関係ない
    assert city.flow_preview("water", 0, 25, 2)[0].kind == "sauna"                                # 水風呂はサウナから（内湯からではない）


def test_tokyo_calls_the_second_floor_a_rooftop():
    import text_ja as t
    t.set_stage(True)
    try:
        assert t.BTN_FLOOR[1] == "屋上" and "屋上" in t.GOALS["floor2"] and "屋上" in t.MSG_FLOOR_CONFIRM
        assert t.ZONE_HINT["open"] == "屋上へ" and " もう" in t.MSG_FLOOR_CONFIRM   # 資金不足の知らせは「 もう」で切る
    finally:
        t.set_stage(False)
    assert t.BTN_FLOOR[1] == "2F" and "2階" in t.GOALS["floor2"] and "屋外" in t.ZONE_HINT["open"]


def test_first_goal_is_one_expansion_in_every_stage():
    """休憩所を 1 回広げれば、どのステージでも最初の目標を達成してスタッフが開く（研修の章と同じ条件）。"""
    for stage in loc.ORDER:
        g = Game(1, stage)
        g.guided = True
        assert not goals.is_open(g, "staff")
        room = next(r for r in g.rooms if r["kind"] in goals.REST)
        assert g.expand(room["id"], "w")
        g.check_goal()
        assert g.goal == 1 and goals.is_open(g, "staff"), stage


def test_cleaner_always_applies_until_first_hired():
    """応募の少ないステージでも、目標「清掃スタッフをやとおう」を終えるまでは清掃の応募が来る。"""
    for seed in range(8):
        g = Game(seed, "mountain")
        for _ in range(6):
            assert g.candidates["clean"], seed
            g._refresh_candidates()


def test_tutorial_skips_staff_while_locked():
    """スタッフがまだ開いていない店では、研修はスタッフの章を案内しない（押せないところを指さない）。"""
    from view import tutorial

    class View:
        pass

    v = View()
    v.game = Game(1, "city")
    v.game.guided = True
    tut = tutorial.Tutorial(v, tutorial.KEYS.index("totonou"))
    v.focus = type("F", (), {"is_open": False})()
    tut.index = tutorial.KEYS.index("expand")
    tut.advance(v)   # 広げないまま先へ: スタッフは飛ばす
    assert tut.key == "end"


def test_guide_is_only_for_the_first_shop():
    """研修と案内つきは、はじめての店（都心・未受賞・案内を終えていない）だけ。"""
    assert goals.first_shop("tokyo", [])
    assert not goals.first_shop("tokyo", ["tokyo"])
    assert not goals.first_shop("tokyo", [], graduated=True)   # 一度ぜんぶ開いた人のやり直し
    assert not goals.first_shop("city", []) and not goals.first_shop("mountain", [])
    g = Game(1, "tokyo")
    g.guided = True
    g.goal = max(n for _, n in goals.FEATURES) - 1
    assert not goals.graduated(g)
    g.goal += 1
    assert goals.graduated(g) and all(goals.is_open(g, f) for f, _ in goals.FEATURES)
    g.guided = False
    assert not goals.graduated(g)


def test_each_goal_can_be_done_with_what_is_open():
    """案内つきの店で、いまの目標に要る機能は、その目標が出たときにはもう開いている（開かない目標で止まらない）。"""
    uses = {"cleaner": "staff", "item": "items", "style": "styles", "decor": "decor"}
    need = dict(goals.FEATURES)
    for key, feature in uses.items():
        assert need[feature] <= goals.INDEX[key], key
    g = Game(1, "tokyo")   # 都心の開業時の部屋に、置ける小物・えらべるこだわりがある
    assert any(const.ITEMS[k]["rooms"] and set(const.ITEMS[k]["rooms"]) & set(g.kinds) for k in const.ITEMS)


def test_tutorial_can_be_played_through_with_taps():
    """研修を、タップだけで最後まで通せる（はじめての人・とばす・ほかのステージや育った店でのやり直し）。"""
    import os
    import subprocess
    import sys
    tool = os.path.join(os.path.dirname(__file__), "..", "tools", "check_tutorial.py")
    done = subprocess.run([sys.executable, tool], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-1000:]


def test_hat_rack_goes_inside_the_bath_area():
    """ハットかけは、浴場の中（更衣室より奥）にだけ置ける飾り。ほかの飾りは、ロビーにも置ける。"""
    g = Game(1, "city")
    g.funds = 10_000_000
    right = g.gate[1]
    lobby = next(x for x in range(right) if g.can_decorate(0, x, "down"))
    bath = next(x for x in range(right, g.width) if g.can_decorate(0, x, "down"))
    assert g.can_decorate(0, lobby, "down", "fan") and not g.can_decorate(0, lobby, "down", "hats")
    assert not g.add_decor("hats", 0, lobby, "down")
    assert g.add_decor("hats", 0, bath, "down") and Game.from_dict(json.loads(json.dumps(g.to_dict()))).decor == g.decor
    assert const.DECOR_ORDER[0] == "milk"   # 最初にすすめるのは牛乳の自販機


def test_sign_boards_come_from_guests_and_judges():
    """サイン色紙は買えない。インフルエンサーを招く・取材を受ける・審査員にハットをすすめられる、でもらえる。"""
    g = G(1)
    g.incident = "influencer"
    g.resolve_incident(1)                       # ふつうに料金をもらう: もらえない
    assert g.shikishi == []
    g.incident = "influencer"
    g.resolve_incident(0)                       # 招待する
    g.incident = "influencer"
    g.resolve_incident(0)                       # 2 回めは増えない
    g.incident = "tv_crew"
    g.resolve_incident(0)
    assert g.shikishi == ["influencer", "tv"]
    before = Game(1, "lab").look_points()
    assert g.look_points() == pytest.approx(before + 2 * const.SHIKISHI_PLACE)
    data = json.loads(json.dumps(g.to_dict()))
    assert Game.from_dict(data).shikishi == ["influencer", "tv"]
    old = dict(data)
    del old["shikishi"]
    assert Game.from_dict(old).shikishi == []                       # 古いセーブ: なし
    assert Game.from_dict(dict(data, shikishi=["nobody"])) is None  # 知らないキーは読まない
    assert Game.from_dict(dict(data, shikishi=["tv", "tv"])) is None
    assert set(const.SHIKISHI_GUESTS.values()) | {j["key"] for j in judging.JUDGES} <= set(text_ja.SHIKISHI_FROM) | set(text_ja.JUDGES)


def test_lobby_fits_a_shop_and_a_restaurant():
    """どのステージも、開業時のロビー（5 列）に、自販機を置いたうえで売店と食事処が両方おさまる（更衣室を動かさずに）。"""
    for stage in loc.ORDER:
        g = Game(1, stage)
        g.funds = 500_000_000
        g.unlocked = list(set(g.unlocked) | {"shop", "restaurant"}) if hasattr(g, "unlocked") else g.unlocked
        gate = g.gate
        assert gate[0] == 5, stage
        assert g.add_decor("milk", 0, 4, "up"), stage                  # 目標ですすめる自販機は、受付のとなり（奥の壁ぞい）に置く
        assert g.build("restaurant", 0, 0, "down", 3, const.ROOM_D), stage
        assert g.build("shop", 0, 3, "down", 2, const.ROOM_D), stage
        assert g.gate == gate, stage                                   # 更衣室は動いていない


def test_preopen_moves_are_free_and_time_stops():
    """開店前（2 つめからの店）: 時間は進まず、部屋の移動はタダ。開店すると工事費がかかる。古いセーブは開店後として読む。"""
    game = Game(1, "mountain")
    game.preopen = True
    rest = next(r for r in game.rooms if r["kind"] == "rest")
    assert game.move_cost(rest["id"]) == 0
    for _ in range(50):
        game.step()
    assert (game.month, game.tick) == (0, 0)
    assert Game.from_dict(game.to_dict()).preopen is True
    game.open_shop()
    assert game.move_cost(rest["id"]) >= const.MOVE_COST_MIN
    game.step()
    assert game.tick == 1
    data = game.to_dict()
    del data["preopen"]
    assert Game.from_dict(data).preopen is False
    city = Game(1, "city")  # 地方都市の継いだ内湯は、開店前でも工事費がかかる
    city.preopen = True
    bath = next(r for r in city.rooms if r["kind"] == "bath")
    assert city.move_cost(bath["id"]) >= const.MOVE_COST_MIN


def test_landmark_hall_is_built_next_to_the_fully_extended_building(monkeypatch):
    """名物設備（7-187）: ★4.0 で解放。大浴場とシアターは、増築を最後まで済ませた建物の右どなりに 1 つだけ建つ。"""
    monkeypatch.setattr(const, "UNLOCK_RATING", {"single": 3.6, "grand_bath": 4.0, "theater": 4.0, "pier": 4.0})
    game = Game(1, "city")
    game.funds = 10 ** 9
    assert set(game.unlock_rating) & {"grand_bath", "theater", "pier"} == {"grand_bath"}  # そのステージの名物だけ
    assert not game.buildable("grand_bath") and not game.buildable("theater")
    game.reviews = [4] * const.REVIEW_WINDOW  # ★4.0
    game.review_keys = ["so_so"] * const.REVIEW_WINDOW
    game._check_unlocks()
    assert game.buildable("grand_bath") and not game.buildable("theater")
    w, d = fa.default_size("grand_bath")
    assert (w, d) == (7, const.GRID_H) and fa.build_cost("grand_bath", w, d) == 100_000_000
    assert not game.can_build_at("grand_bath", 0, game.width, "hall", w, d)  # 増築が残っている
    while game.extend():
        pass
    width = game.width
    assert not game.can_build_at("grand_bath", 0, width - w, "hall", w, d)  # 建物の中には置けない
    assert not game.can_build_at("grand_bath", 1, width, "hall", w, d)
    funds = game.funds
    rid = game.build("grand_bath", 0, width, "hall")
    assert rid is not None and funds - game.funds == 100_000_000
    assert (game.width, game.full_width) == (width, width + w) and game.hall["id"] == rid
    assert game.build("grand_bath", 0, width, "hall") is None  # 1 店に 1 つ
    assert game.upgrade_cost(rid) is None and not game.can_move(rid, width - w, "hall")
    fac = game.world.by_id[rid]
    assert (fac.side, fac.capacity) == ("hall", 20) and fac.door_x < width * const.CELL  # 入口は廊下の突き当たり
    assert judging.character(game) >= const.LANDMARK_CHARACTER
    lobby = next(r for r in game.rooms if r["kind"] == "locker")
    assert game._can_shift(lobby["x"], 1) == (max(r["x"] + r["w"] for r in game.rooms if r is not game.hall) < width)
    again = Game.from_dict(game.to_dict())
    assert again is not None and again.full_width == width + w
    assert game.demolish(rid) and game.full_width == width


def test_grand_bath_counts_as_three_kinds_of_bath():
    game = Game(1, "city")
    game.funds = 10 ** 9
    while game.extend():
        pass
    rid = game.build("grand_bath", 0, game.width, "hall")
    bathed = set()
    for _ in range(6000):
        game.step()
        for cu in game.customers:
            if "grand_bath" in cu.bathed:
                bathed = set(cu.bathed)
    assert {"grand_bath", "grand_bath:1", "grand_bath:2"} <= bathed
    for x, y in game.world.by_id[rid].spots:  # 湯ぶねは部屋の中
        assert game.width * const.CELL <= x <= game.full_width * const.CELL - const.SPRITE
        assert 0 <= y <= const.GRID_H * const.CELL - const.SPRITE


def test_theater_runs_auto_loyly_without_a_master():
    game = Game(1, "tokyo")
    game.funds = 10 ** 9
    while game.extend():
        pass
    rid = game.build("theater", 0, game.width, "hall")
    room, fac = game.room(rid), game.world.by_id[rid]
    assert fac.capacity == 30 and room["stove"] == "stone" and game.next_stove(rid) is None
    assert game.staff["aufguss"] is None
    plain = fac.quality + const.STOVE["stone"]["quality"]
    assert abs(game.warm_quality(fac) - plain * (1 + const.THEATER_LOYLY)) < 1e-9  # 熱波師がいなくても上乗せ
    fun = 0.0
    for _ in range(6000):
        game.step()
        fun = max([fun] + [cu.fun for cu in game.customers if cu.came is fac])
    assert fun >= const.FUN_THEATER
    assert Game.from_dict(game.to_dict()) is not None


def test_pier_swims_in_the_lake_without_a_chiller():
    game = Game(1, "mountain")
    game.funds = 10 ** 9
    assert not Game(1, "tokyo").buildable("pier") and not Game(1, "tokyo").floor_allows("theater", 1)
    x, side = game.find_space("pier")
    assert side == "down"  # 庭（屋外の列）だけ
    before = eco.energy(game)
    rid = game.build("pier", 0, x, side)
    fac = game.world.by_id[rid]
    assert fac.capacity == 8 and fac.outdoor and game.water_temp_of(rid) == const.PIER_TEMP
    assert all(y > const.GRID_H * const.CELL - const.SPRITE for _, y in fac.spots)  # 泳ぐのは庭のふちの外（湖）
    kw = eco.energy(game)[0] - before[0]
    assert abs(kw - const.LIGHT_KW_PER_CELL * 9) < 1e-9  # 冷やす電気はいらない
    assert game.upgrade_cost(rid) is None and game.find_space("pier") is None  # グレードなし、1 店に 1 つ
    assert Game.from_dict(game.to_dict()) is not None
