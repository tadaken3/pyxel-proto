import const
from sim.game import Game


def test_starts_in_year1_spring_with_movie_values():
    g = Game()
    assert (g.year, g.season, g.funds, g.rating) == (1, 0, 50_000, 2.5)
    assert g.lots == ["sauna", None, "water", "rest", "reception", None, None, None]


def test_month_and_season_advance():
    g = Game()
    changed = [g.step() for _ in range(const.TICKS_PER_MONTH)]
    assert changed.count(True) == 1 and changed[-1]
    assert (g.month, g.season) == (1, 0)
    for _ in range(const.TICKS_PER_MONTH * 2):
        g.step()
    assert (g.month, g.season) == (3, 1)  # 3 か月で夏
    for _ in range(const.TICKS_PER_MONTH * 9):
        g.step()
    assert (g.year, g.season) == (2, 0)


def test_save_roundtrip_and_rejects_bad_data():
    g = Game()
    for _ in range(const.TICKS_PER_MONTH + 7):
        g.step()
    g.funds = 123_456
    g2 = Game.from_dict(g.to_dict())
    assert g2.to_dict() == g.to_dict()
    assert Game.from_dict(None) is None
    assert Game.from_dict({"version": 999}) is None
    assert Game.from_dict({"version": const.SAVE_VERSION, "tick": "x"}) is None
