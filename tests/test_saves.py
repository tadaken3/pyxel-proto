"""プレイヤーの手元にある古いセーブが、いまのコードでも読めるか。

tests/saves/ のファイルは、その時点のセーブを固定したもの（tools/make_save_fixtures.py で作る）。
ここが落ちたら、コードの側を直す（セーブのファイルやこのテストを書き換えて通さない）。
SAVE_VERSION を上げると、ここのファイルがすべて読めなくなって落ちる。上げるのは、人が互換を切ると決めたときだけ。
"""

import json
from pathlib import Path

import pytest

import const
from sim.game import Game

SAVES = sorted((Path(__file__).parent / "saves").glob("*.json"))


# conftest.py はテストのために評判での解放を外す（UNLOCK_RATING を空にする）。
# 本物のセーブには解放した施設が入っているので、ここでは読み込む前の本物の一覧に戻す
REAL_UNLOCK = dict(const.UNLOCK_RATING)


@pytest.fixture(autouse=True)
def real_unlocks(monkeypatch):
    monkeypatch.setattr(const, "UNLOCK_RATING", REAL_UNLOCK)


def test_there_are_saves_to_check():
    assert len(SAVES) >= 3, "tests/saves/ の固定セーブがありません"


@pytest.mark.parametrize("path", SAVES, ids=lambda p: p.stem)
def test_old_save_still_loads_and_keeps_its_state(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    game = Game.from_dict(json.loads(json.dumps(data)))
    assert game is not None, f"{path.name} が読めません（SAVE_VERSION か、読むときの確かめが変わった）"
    for key in ("location", "funds", "month", "lot_width", "shop_name", "judgments"):
        if key in data:
            assert getattr(game, key) == data[key], key
    assert len(game.rooms) == len(data["rooms"])
    saved = game.to_dict()
    assert Game.from_dict(saved) is not None  # 読んだあと、もう一度セーブして読める


@pytest.mark.parametrize("path", SAVES, ids=lambda p: p.stem)
def test_old_save_keeps_running(path):
    game = Game.from_dict(json.loads(path.read_text(encoding="utf-8")))
    assert game is not None
    for _ in range(200):  # 読んだ店がそのまま営業を続けられる
        game.step()
