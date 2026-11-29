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
    assert paid > 0 and paid % const.START_PRICE == 0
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
    bad = g.to_dict()
    bad["lots"][1] = "no_such_facility"
    assert Game.from_dict(bad) is None
