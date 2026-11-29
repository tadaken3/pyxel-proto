import const
from sim.game import Game

MONTH = const.TICKS_PER_MONTH


def run(game, ticks):
    for _ in range(ticks):
        game.step()


def test_starts_in_year1_spring_with_movie_values():
    g = Game(1)
    assert (g.year, g.season, g.funds, g.rating) == (1, 0, 50_000, 2.5)
    assert g.lots == ["sauna", None, "water", "rest", "reception", None, None, None]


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
    paid = g.funds - const.START_FUNDS
    assert paid > 0 and paid % const.START_PRICE == 0  # 開業時の収入は入浴料だけ
    assert sum(g.sales_history) + g.month_sales == paid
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
    g.funds = 200_000
    assert not g.build(0, "loyly")            # 空きではない
    assert not g.build(1, "reception")        # 建設メニューにないもの
    assert g.build(1, "loyly")
    assert (g.funds, g.lots[1], g.levels[1]) == (50_000, "loyly", 1)
    assert g.world.by_lot[1].kind == "loyly"


def test_upgrade_adds_capacity_up_to_max_level():
    g = rich()
    assert g.world.by_lot[3].capacity == 3
    assert g.upgrade_cost(3) == 30_000
    assert g.upgrade(3) and g.world.by_lot[3].capacity == 6
    assert g.upgrade_cost(3) == 60_000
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
    assert g.business == "super"
    assert ("business", 0, 0, "super") in g.events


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
