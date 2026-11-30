import const
from sim.game import Game

MONTH = const.TICKS_PER_MONTH


def run(game, ticks):
    for _ in range(ticks):
        game.step()


def test_starts_in_year1_spring_with_movie_values():
    g = Game(1)
    assert (g.year, g.season, g.funds, g.rating) == (1, 0, 50_000, 2.5)
    assert g.lots[:8] == ["sauna", None, "water", "rest", "reception", None, None, None]
    assert g.lots[8:] == [None] * 8 and not g.has_2f and g.rank == 100


def test_month_and_season_advance():
    g = Game(1)
    changed = [g.step() for _ in range(MONTH)]
    assert changed.count(True) == 1 and changed[-1]
    assert (g.month, g.season) == (1, 0)
    run(g, MONTH * 2)
    assert (g.month, g.season) == (3, 1)  # 3 か月で夏
    run(g, MONTH * 9)
    assert (g.year, g.season) == (2, 0)


def test_customers_pay_and_funds_grow():
    g = Game(1)
    run(g, MONTH * 3)
    sales = sum(m["sales_total"] for m in g.history) + sum(g.sales.values())
    costs = sum(sum(m["costs"].values()) for m in g.history)
    assert sales > 0 and sales % const.START_PRICE == 0  # 開業時の収入は入浴料だけ
    assert g.funds == const.START_FUNDS + sales - costs
    assert g.funds > const.START_FUNDS                    # 何もしなくても最初は黒字
    assert g.stats["served"] > 0 and len(g.reviews) > 0
    assert 1 <= g.rating <= 5


def test_capacity_is_never_exceeded_and_spots_match_customers():
    g = Game(2)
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
    g = Game(3)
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
    a, b = Game(42), Game(42)
    run(a, MONTH * 2)
    run(b, MONTH * 2)
    assert a.to_dict() == b.to_dict() and a.stats == b.stats


def test_higher_price_brings_fewer_customers():
    cheap, dear = Game(5), Game(5)
    dear.price = 1600
    assert dear.arrival_rate() < cheap.arrival_rate()


def test_save_roundtrip_and_rejects_bad_data():
    g = Game(1)
    run(g, MONTH + 7)
    g2 = Game.from_dict(g.to_dict())
    assert g2.to_dict() == g.to_dict()
    assert g2.guests == 0  # 店内の客は保存しない
    assert Game.from_dict(None) is None
    assert Game.from_dict({"version": 999}) is None
    for lot, kind, level in ((1, "no_such_facility", 1), (1, "bath", 9), (4, "sauna", 1)):
        bad = g.to_dict()
        bad["lots"] = list(bad["lots"])
        bad["levels"] = list(bad["levels"])
        bad["lots"][lot], bad["levels"][lot] = kind, level
        assert Game.from_dict(bad) is None


# --- M3: 建設・増設・とりこわし・客層・業態 ----------------------------
from sim import business as biz  # noqa: E402
from sim import facilities as fa  # noqa: E402


def rich(seed=1):
    g = Game(seed)
    g.funds = 10_000_000
    return g


def test_build_costs_money_and_needs_funds_and_empty_lot():
    g = Game(1)
    assert not g.build(1, "loyly")            # 資金不足
    g.funds = 100_000
    assert not g.build(0, "loyly")            # 空きではない
    assert not g.build(1, "reception")        # 建設メニューにないもの
    assert g.build(1, "loyly")
    assert (g.funds, g.lots[1], g.levels[1]) == (10_000, "loyly", 1)
    assert g.world.by_lot[1].kind == "loyly"


def test_upgrade_adds_capacity_up_to_max_level():
    g = rich()
    assert g.world.by_lot[3].capacity == 3
    assert g.upgrade_cost(3) == 20_000
    assert g.upgrade(3) and g.world.by_lot[3].capacity == 6
    assert g.upgrade_cost(3) == 40_000
    assert g.upgrade(3) and g.world.by_lot[3].capacity == 9
    assert g.upgrade_cost(3) is None and not g.upgrade(3)
    assert not g.upgrade(1)                   # 空き区画


def test_every_facility_fits_in_its_lot_at_every_level():
    for kind in fa.FACILITIES:
        for level in range(1, fa.MAX_LEVEL + 1):
            spots = fa.spots(kind, level)
            assert len(spots) == len(set(spots)) >= len(fa.spots(kind, max(1, level - 1)))
            for x, y in spots:
                assert 1 <= x <= const.LOT_W - const.SPRITE - 1, (kind, level, x)
                assert 1 <= y <= const.LOT_H - const.SPRITE - 1, (kind, level, y)


def test_demolish_moves_customers_on_and_reception_stays():
    g = rich(4)
    run(g, MONTH * 2)
    sauna = g.world.by_lot[0]
    assert sauna.used > 0
    assert not g.demolish(const.RECEPTION_LOT)
    assert g.demolish(0) and g.lots[0] is None
    assert all(cu.facility is not sauna for cu in g.customers)
    run(g, MONTH * 2)                         # 行き先を失っても止まらずに回る
    for fac in g.world.facilities:
        assert all(o is None or o in g.customers for o in fac.occupants)


def test_business_type_follows_what_is_built():
    g = rich()
    assert g.business == "hut"
    g.build(1, "loyly")
    assert g.business == "sauna_spec"
    g.build(5, "bath")
    assert g.business == "onyoku"
    g.demolish(0), g.demolish(1)
    assert g.business == "sento"
    for lot, kind in ((0, "open_bath"), (1, "soda"), (6, "restaurant"), (7, "lounge")):
        assert g.build(lot, kind)
    assert g.business == "sento"             # 2 階がないうちはスーパー銭湯にならない
    assert g.buy_second_floor()
    assert g.business == "super"
    assert ("business", 0, 0, "super") in g.action_events


def test_baths_bring_bathers_and_families():
    g = rich(6)
    run(g, MONTH * 3)
    assert g.stats["bather"] == g.stats["family"] == 0
    assert g.stats["sauner"] > 0
    for lot, kind in ((1, "bath"), (5, "open_bath"), (6, "restaurant"), (7, "lounge")):
        g.build(lot, kind)
    before = g.arrival_rate()
    run(g, MONTH * 3)
    assert g.stats["bather"] > 0 and g.stats["family"] > 0
    assert before > Game(6).arrival_rate()    # お風呂のある店のほうが客が来る


def test_bather_enjoys_variety():
    one, three = rich(8), rich(8)
    one.demolish(0), three.demolish(0)
    one.build(0, "bath")
    for lot, kind in ((0, "bath"), (1, "open_bath"), (5, "soda")):
        three.build(lot, kind)
    run(one, MONTH * 6), run(three, MONTH * 6)
    assert three.rating > one.rating


def test_full_shop_still_empties_out():
    g = rich(9)
    for lot, kind in ((1, "loyly"), (5, "restaurant"), (6, "lounge"), (7, "shop")):
        g.build(lot, kind)
    run(g, MONTH * 4)
    g.inspections, g.inspector_tick = [], -1  # 覆面調査員も止める
    saved, const.ARRIVAL_PER_TICK = const.ARRIVAL_PER_TICK, 0
    try:
        run(g, MONTH * 5)
    finally:
        const.ARRIVAL_PER_TICK = saved
    assert g.guests == 0 and g.stats["served"] == g.stats["arrived"]


def test_fair_price_rises_with_facilities():
    g = rich()
    assert biz.fair_price(g.lots, g.levels, "sauner") == 800
    g.build(1, "loyly")
    assert biz.fair_price(g.lots, g.levels, "sauner") > 1100


# --- M4: 設定・支出・スタッフ・借入・口コミ ----------------------------
from sim import economy as eco  # noqa: E402
from sim import review  # noqa: E402
import text_ja  # noqa: E402


def test_settings_stay_in_range():
    g = Game(1)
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
    g = Game(1)
    base = eco.monthly_costs(g)["utility"]
    g.sauna_temp = 100
    hot = eco.monthly_costs(g)["utility"]
    g.water_temp = 12
    assert base < hot < eco.monthly_costs(g)["utility"]


def test_month_end_charges_costs_and_records_history():
    g = Game(1)
    expected = eco.monthly_costs(g)
    run(g, MONTH)
    last = g.history[-1]
    assert {k: last["costs"][k] for k in expected} == expected
    assert last["profit"] == last["sales_total"] - sum(last["costs"].values())
    assert sum(g.sales.values()) == 0


def test_temperature_changes_reviews():
    good, bad = Game(11), Game(11)
    bad.sauna_temp, bad.water_temp = 80, 20   # ぬるいサウナとぬるい水風呂
    run(good, MONTH * 6), run(bad, MONTH * 6)
    assert good.rating > bad.rating
    assert bad.top_complaint() in ("sauna_cool", "water_warm")


def test_underpaid_staff_lose_morale_and_quit():
    g = Game(1)
    assert g.staff["front"]["morale"] == const.START_MORALE
    g.staff["front"]["wage"] = 100
    quit_seen = False
    for _ in range(12):
        run(g, MONTH - 1)
        g.step()
        quit_seen |= ("quit", 0, 0, "front") in g.events
    assert quit_seen and g.staff["front"] is None


def test_well_paid_staff_gain_morale():
    g = Game(1)
    g.staff["front"]["wage"] = g.staff["front"]["ask"] * 2
    run(g, MONTH * 2)
    assert g.staff["front"]["morale"] > const.START_MORALE


def test_hire_train_fire():
    g = rich()
    assert g.staff["clean"] is None and g.hire("clean") and not g.hire("clean")
    level, ask = g.staff["clean"]["level"], g.staff["clean"]["ask"]
    assert g.train_cost("clean") == const.TRAIN_COST_PER_LEVEL * level
    assert g.train("clean")
    assert g.staff["clean"]["level"] == level + 1 and g.staff["clean"]["ask"] > ask
    assert g.fire("clean") and g.staff["clean"] is None and g.train_cost("clean") is None


def test_reception_is_slower_without_staff():
    g = Game(1)
    fac = g.world.by_lot[const.RECEPTION_LOT]
    with_staff = g.use_ticks(fac)
    g.fire("front")
    assert g.use_ticks(fac) > with_staff


def test_cleaner_keeps_the_shop_clean():
    dirty, clean = Game(3), Game(3)
    clean.hire("clean")
    run(dirty, MONTH * 9), run(clean, MONTH * 9)
    assert clean.dirt < dirty.dirt


def test_loyly_needs_aufguss_master():
    g = rich()
    g.build(1, "loyly")
    fac = g.world.by_lot[1]
    without = g.warm_quality(fac)
    g.hire("aufguss")
    assert g.warm_quality(fac) > fac.quality > without
    g.loyly = 0                                # ロウリュなし
    assert g.warm_quality(fac) == fac.quality


def test_loan_borrow_repay_and_monthly_payment():
    g = Game(1)
    limit = g.loan_limit()
    assert limit == const.LOAN_LIMIT[0]
    assert g.borrow() and g.borrow() and not g.borrow()
    assert (g.loan, g.funds) == (100_000, 150_000)
    assert g.repay() and g.loan == 50_000
    run(g, MONTH)
    assert g.history[-1]["costs"]["repay"] == 5_000 + 500
    assert g.loan == 45_000


def test_debt_for_three_months_means_bankruptcy():
    g = Game(1)
    g.funds = -1_000_000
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
    g = Game(2)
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
    assert not g.build(8, "bath")
    assert g.buy_second_floor() and not g.buy_second_floor()
    assert g.funds == 10_000_000 - const.SECOND_FLOOR_COST
    assert g.build(8, "bath") and g.build(13, "lounge")
    assert g.world.by_lot[8].floor == 1


def test_customers_use_the_stairs_and_come_back_down():
    g = rich(3)
    g.buy_second_floor()
    g.demolish(3)                 # 外気浴を 2 階だけにする
    g.build(11, "rest")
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


def test_roadside_starts_with_two_floors_and_higher_rent():
    lake, road = Game(1), Game(1, "roadside")
    assert road.has_2f and not lake.has_2f
    assert road.rent > lake.rent
    assert eco.monthly_costs(road)["rent"] > eco.monthly_costs(lake)["rent"]


def test_locations_change_customer_mix_and_unlock_by_rank():
    lake, station = Game(1), Game(1, "station")
    assert station.demand()["worker"] > lake.demand()["worker"]
    assert loc.unlocked("lake", 100) and not loc.unlocked("station", 100)
    assert loc.unlocked("station", 50) and not loc.unlocked("roadside", 11)
    assert loc.unlocked("roadside", 10)


def test_rank_updates_each_season_and_better_shops_rank_higher():
    idle, good = Game(7), rich(7)
    for lot, kind in ((1, "loyly"), (5, "restaurant"), (6, "lounge")):
        good.build(lot, kind)
    for lot in (0, 1, 2, 3, 4):
        good.upgrade(lot), good.upgrade(lot)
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
    g = Game(1)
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
    assert g.hold_event()
    assert g.funds == 10_000_000 - const.AUFGUSS_EVENT["cost"]
    assert g.arrival_rate() > base and g.boost_value("quality") > 0
    assert not g.hold_event()                  # 開催中
    run(g, MONTH + 1)
    assert g.boost is None or g.boost["name"] != "aufguss"
    assert not g.can_hold_event()              # しばらく開けない
    run(g, MONTH * 3)
    assert g.can_hold_event() or g.boost is not None


def test_breakdown_costs_money(monkeypatch):
    monkeypatch.setitem(const.BREAKDOWN, "chance", 1.0)
    g = Game(1)
    run(g, MONTH)
    costs = [e[3] for e in g.events if e[0] == "breakdown"]
    assert costs and const.BREAKDOWN["low"] <= costs[0] <= const.BREAKDOWN["high"]


def test_goals_complete_in_order_with_rewards():
    g = Game(1)
    assert goals.current(g)[0] == "chairs"
    g.funds = 100_000
    g.upgrade(3)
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
    for key in ("aufguss", "cold_wave", "tv"):
        assert key in text_ja.EVENTS
    for key in loc.LOCATIONS:
        assert key in text_ja.LOCATIONS


# --- レビュー指摘への対応 ----------------------------------------------
import json  # noqa: E402


def test_action_events_survive_until_the_view_reads_them():
    g = rich()
    g.build(1, "loyly")                        # 操作（step の外）で業態が変わる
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
    g = Game(1)
    data = g.to_dict()
    del data["boost"]
    assert Game.from_dict(data) is not None and Game.from_dict(data).boost is None
    for bad in ({"name": "x", "ticks": 5, "arrival": 1.5, "quality": 0.0},
                {"name": "tv", "ticks": -1, "arrival": 1.5, "quality": 0.0},
                {"name": "tv", "ticks": 5, "arrival": 99, "quality": 0.0}, "tv", 3):
        data["boost"] = bad
        assert Game.from_dict(data) is None


def test_customers_who_could_not_check_in_do_not_count_for_ranking():
    g = Game(1)
    g.fire("front")
    g.world.by_lot[const.RECEPTION_LOT].occupants[0] = object()  # 受付がふさがったまま
    run(g, MONTH * 2)
    assert g.stats["served"] > 0 and len(g.reviews) == g.stats["served"]  # 口コミは残る
    assert set(g.reviews) == {const.UNPAID_STARS}
    assert g.season_served == 0 and g.season_happy == 0


def test_chair_goal_needs_an_upgraded_rest_area_anywhere():
    g = Game(1)
    g.demolish(3)                              # こわしただけでは達成にならない
    run(g, const.GOAL_CHECK_TICKS + 1)
    assert g.goal == 0 and g.funds <= const.START_FUNDS
    g.funds = 200_000
    assert g.build(5, "rest") and g.upgrade(5)  # 別の区画に建て直して増設してもよい
    run(g, const.GOAL_CHECK_TICKS + 1)
    assert g.goal >= 1


def test_demolish_is_free_even_in_debt():
    g = Game(1)
    g.funds = -1
    assert g.demolish(3) and g.lots[3] is None and g.funds == -1


def test_pc_save_files_roundtrip(tmp_path, monkeypatch):
    import device
    monkeypatch.setattr(device, "js", None)
    monkeypatch.setattr(device, "_data_dir", lambda: str(tmp_path))
    assert device.load() is None
    assert device.load_meta() == {"best_rank": const.START_RANK, "bgm": True, "se": True}
    g = rich(2)
    run(g, MONTH + 3)
    device.save(g.to_dict())
    device.save_meta({"best_rank": 12, "bgm": False, "se": True})
    assert Game.from_dict(device.load()).to_dict() == g.to_dict()
    assert device.load_meta() == {"best_rank": 12, "bgm": False, "se": True}
    device.clear_save()
    assert device.load() is None and device.load_meta()["best_rank"] == 12
    (tmp_path / (device.SAVE_KEY + ".json")).write_text("こわれたデータ", encoding="utf-8")
    assert device.load() is None


# --- M9: ムシュラン -------------------------------------------------------
from sim import judging  # noqa: E402


def test_inspector_visits_three_times_and_judging_comes_at_year_end():
    g = Game(11)
    seen = []
    for _ in range(MONTH * 12):
        g.step()
        seen += [e for e in g.events if e[0] in ("inspector", "judging")]
    kinds = [e[0] for e in seen]
    assert kinds.count("inspector") == const.INSPECTOR_VISITS
    assert kinds[-1] == "judging" and kinds.count("judging") == 1
    r = g.judgments[0]
    assert r["year"] == 1 and r["visits"] == const.INSPECTOR_VISITS
    assert set(r["scores"]) == set(judging.ASPECTS)
    assert r["total"] == sum(r["scores"].values()) and 0 <= r["hats"] <= 3
    assert g.visits == [] and len(g.inspections) == const.INSPECTOR_VISITS
    assert g.years_left == const.DEADLINE_YEARS - 1


def test_inspector_is_a_hardcore_sauner_doing_fixed_sets():
    from sim.customer import Customer
    import random
    cu = Customer(random.Random(1), "sauner", {"sauna", "water", "rest"}, inspector=True)
    assert cu.skill == 2 and cu.steps == ["reception"] + ["warm", "water", "rest"] * const.INSPECTOR_SETS


def test_hats_and_awards_follow_scores():
    assert [judging.hats(s) for s in (0, 69, 70, 82, 92, 100)] == [0, 0, 1, 2, 3, 3]
    g = Game(1)
    g.month = 12  # 1 年目の発表
    top = {"heat": 20, "cold": 20, "rest": 20, "place": 20}
    r = judging.judge(g, [top, top])
    assert {"stove", "cold", "towel", "rookie", "bib"} <= set(r["awards"])
    assert r["scores"]["character"] == judging.character(g)
    assert judging.judge(g, [])["hats"] == 0  # 調査員が来なかった年は 0 点


def test_character_rewards_signature_facilities_and_bold_settings():
    g = rich()
    base = judging.character(g)
    g.build(1, "loyly")
    g.sauna_temp, g.water_temp = 96, 14
    assert judging.character(g) == base + 5 + 2 + 2 + 1  # 施設の種類が 5 つになった 1 点も


def test_ending_after_five_judgments_and_play_continues():
    g = Game(3)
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
    def res(h):
        return {"hats": h}
    assert judging.ending([res(0), res(3)], 0) == "legend"
    assert judging.ending([res(1)], 0) == "listed"
    assert judging.ending([res(0)], 10) == "local"
    assert judging.ending([res(0)], -10) == "struggle"


def test_awards_bring_more_customers_next_year():
    g = Game(1)
    plain = g.arrival_rate()
    g.fame = judging.fame({"hats": 2, "awards": ["stove"]})
    assert g.arrival_rate() > plain


def test_judging_survives_save_and_old_saves_still_load():
    import json
    g = Game(4)
    run(g, MONTH * 12 + 10)
    assert g.judgments
    g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
    assert g2 is not None and g2.to_dict() == g.to_dict()

    old = g.to_dict()
    old["version"] = 5
    for name in Game._SAVED_V6:
        del old[name]
    g3 = Game.from_dict(old)
    assert g3 is not None and g3.judgments == [] and g3.month == g.month
    assert len(g3.inspections) == const.INSPECTOR_VISITS

    bad = g.to_dict()
    bad["judgments"][0]["hats"] = 9
    assert Game.from_dict(bad) is None
