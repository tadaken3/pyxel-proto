"""受け入れテスト: 形のちがうステージ「柱のビル」（pillar）と「浜小屋」（beach）。

このファイルと baseline.json は、作業の前に持ち主が読んで決めたもの。作業の中で書き換えない。
通らないときはコードの側を直す。テストのほうがまちがっていると思ったら、書き換えずにそう言って止まる。

完了の条件（持ち主と決めたもの）:
  1. 新しいステージで 5 年回しても、balance.py のどの遊び方でも破産しない        → test_new_stage_never_goes_bankrupt*
  2. 既存の 3 ステージの数字が変わらない                                        → test_existing_stages_unchanged*
  3. 置けないマス・屋外の行には、部屋を置けない・動かせない・広げられない        → test_pillar_* / test_beach_*
  4. 固定したセーブが読める（SAVE_VERSION を上げない）                            → tests/test_saves.py と test_save_version_kept
  5. 新しい文は text_ja.py にあり、フォントにある字だけ                          → test_new_stages_have_names（字は既存のテストが見る）
  6. 新しいステージの画面のスクリーンショットが PR にある                        → テストではなく、PR で人が見る

決めごと（テストが頼る形）:
  - ステージの id は "pillar" と "beach"。sim/location.py の STAGES と ORDER に入る（本編。追加パックではない）
  - 柱のビル: STAGES["pillar"]["blocked"] に、部屋が決してかからないマス (階, 列, 行) を並べる
  - 浜小屋: 1 階の浴場の側は、奥の列（"up"）も手前の列（"down"）も屋外。屋内の浴場のもの（facilities の zone が "bath"）は、
    ステージの "yard" に入れたものを除いて 1 階の浴場に置けない。屋外のもの（zone が "open"）は奥の列にも置ける
  - 遅いテスト（@pytest.mark.slow）は Stop フックでは回さず、CI の balance ジョブで回す
"""

import json
import sys
from pathlib import Path

import pytest

import const
import text_ja
from sim import facilities as fa
from sim import location
from sim.game import Game

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import balance  # noqa: E402

BASELINE = json.loads((Path(__file__).parent / "baseline.json").read_text(encoding="utf-8"))
EXISTING = ("tokyo", "city", "mountain")
NEW = ("pillar", "beach")
KEYS = ("total", "hats", "first", "ending", "funds", "profit", "guests_total")


def rich(stage):
    """お金に困らず、ステージの幅いっぱいまで広げた店（置けるかどうかだけを確かめるため）。"""
    game = Game(1, stage)
    game.lot_width = game.stage["width"]
    game.funds = 10_000_000_000
    return game


def shake(game, limit=300):
    """置けると言われる所に建て、全部の部屋を何度か広げ、動かせる所へ全部動かしてみる（決まりが破れないかを見るため）。"""
    for kind, floor, x, side, w, d in list(all_placements(game))[:limit]:
        game.funds = 10_000_000_000
        game.build(kind, floor, x, side, w, d)
    for _ in range(3):
        for room in list(game.rooms):
            game.funds = 10_000_000_000
            game.expand(room["id"], "w")
    for room in list(game.rooms):
        for x in range(game.width):
            for side in ("up", "down", "full"):
                game.funds = 10_000_000_000
                if game.can_move(room["id"], x, side):
                    game.move_room(room["id"], x, side)
                    yield room


def cells(game, room):
    return {(room["floor"], x, y) for x in range(room["x"], room["x"] + room["w"])
            for y in range(room["y"], room["y"] + room["d"])}


def all_placements(game, floors=(0,)):
    """置けると言われる (種類, 階, 列, 側, 幅, 奥行き) をすべて。"""
    for kind in sorted(fa.BUILDABLE):
        (min_w, min_d), (max_w, max_d), _ = fa.size_limits(kind)
        for floor in floors:
            for side in ("up", "down", "full"):
                for w in range(min_w, max_w + 1):
                    for d in range(min_d, max_d + 1):
                        for x in range(0, game.width):
                            if game.can_place(kind, floor, x, side, w, d):
                                yield kind, floor, x, side, w, d


def run_and_watch(years, seed, style, stage):
    """balance.py と同じように回し、途中で一度でも破産したかと、まとめを返す。"""
    seen = {"bankrupt": False}

    class Watched(balance.Game):
        def step(self):
            super().step()
            if self.bankrupt:
                seen["bankrupt"] = True

    keep = balance.Game
    balance.Game = Watched
    try:
        row = balance.simulate(years, seed, style, stage, out=lambda *a, **k: None)
    finally:
        balance.Game = keep
    return seen["bankrupt"], row


# --- 登録と文 -------------------------------------------------------------------

def test_new_stages_are_registered_in_order():
    for stage in NEW:
        assert stage in location.STAGES and stage in location.ORDER
        assert location.pack_of(stage) is None
    assert location.ORDER[:3] == EXISTING  # 既存の 3 つの順番（と解放の順）は変えない


def test_new_stages_have_names():
    for stage in NEW:
        assert stage in text_ja.LOCATIONS


def test_save_version_kept():
    assert const.SAVE_VERSION == 8


def test_new_stages_save_and_load():
    for stage in NEW:
        game = Game(2, stage)
        for _ in range(const.TICKS_PER_MONTH * 3):
            game.step()
        data = json.loads(json.dumps(game.to_dict()))
        again = Game.from_dict(data)
        assert again is not None and again.to_dict() == game.to_dict()


# --- 柱のビル -------------------------------------------------------------------

def blocked(game):
    return {tuple(c) for c in game.stage["blocked"]}


def test_pillar_has_blocked_cells_inside_the_shop():
    game = Game(1, "pillar")
    cells_ = blocked(game)
    assert len(cells_) >= 3
    inside = [c for c in cells_ if c[0] == 0 and c[1] < game.width]
    assert len(inside) >= 2, "開業時の建物の中に、置けないマスが 2 つ以上ある（形が変わったと分かるように）"
    for floor, x, y in cells_:
        assert 0 <= x < game.stage["width"] and 0 <= y < const.GRID_H and floor in (0, 1)


def test_pillar_start_rooms_avoid_blocked_cells():
    game = Game(1, "pillar")
    for room in game.rooms:
        assert not cells(game, room) & blocked(game), room


def test_pillar_never_places_on_blocked_cells():
    game = rich("pillar")
    bad = blocked(game)
    for kind, floor, x, side, w, d in all_placements(game, floors=(0, 1) if game.has_2f else (0,)):
        y = game.place_y(side, d)
        covered = {(floor, cx, cy) for cx in range(x, x + w) for cy in range(y, y + d)}
        assert not covered & bad, (kind, floor, x, side, w, d)


def test_pillar_build_move_and_expand_never_cover_blocked_cells():
    game = rich("pillar")
    bad = blocked(game)
    for moved in shake(game):
        for r in game.rooms:
            assert not cells(game, r) & bad, ("建てる・広げる・動かすのあと", moved["kind"], r)
    for r in game.rooms:
        assert not cells(game, r) & bad, r


# --- 浜小屋 ---------------------------------------------------------------------

def test_beach_outdoor_things_fit_in_the_back_row():
    game = rich("beach")
    left, right = game.gate
    ok = [(k, x) for k, floor, x, side, w, d in all_placements(game)
          if side == "up" and fa.zone(k) == "open" and x >= right]
    assert ok, "1 階の奥の列（up）に、屋外のもの（露天風呂・外気浴など）を置ける"


def test_beach_indoor_bath_things_stay_off_the_ground_floor():
    game = rich("beach")
    yard = set(game.stage.get("yard", ()))
    left, right = game.gate
    for kind, floor, x, side, w, d in all_placements(game):
        if floor == 0 and x >= right and fa.zone(kind) == "bath":
            assert kind in yard, (kind, x, side)


def test_beach_build_move_and_expand_keep_indoor_things_off_the_beach():
    game = rich("beach")
    yard = set(game.stage.get("yard", ()))

    def check(why):
        left, right = game.gate
        for r in game.rooms:
            if r["floor"] == 0 and r["x"] >= right and fa.zone(r["kind"]) == "bath":
                assert r["kind"] in yard, (why, r)

    check("開業時")
    for moved in shake(game):
        check(("動かしたあと", moved["kind"]))
    check("最後")


def test_beach_is_playable():
    """屋外だけの 1 階でも、サウナと水風呂の役をするものが建てられる（遊べるステージ）。"""
    game = rich("beach")
    kinds = {k for k, *_ in all_placements(game, floors=(0, 1) if game.has_2f else (0,))} | {r["kind"] for r in game.rooms}
    assert kinds & {"tent", "sauna", "steam", "salt", "loyly"}, "温まる部屋が作れない"
    assert kinds & {"water", "single"}, "冷える部屋が作れない"


# --- 数字（速い版: Stop フックでも回る）------------------------------------------

@pytest.mark.parametrize("stage", EXISTING)
def test_existing_stages_unchanged_first_year(stage):
    _, row = run_and_watch(1, 1, "play", stage)
    want = BASELINE["fast"][stage]
    assert {k: row[k] for k in KEYS} == want, "既存のステージの 1 年目の数字が変わった"


@pytest.mark.parametrize("stage", NEW)
def test_new_stage_survives_first_years(stage):
    went_bankrupt, row = run_and_watch(2, 1, "play", stage)
    assert not went_bankrupt, f"{stage} が play で 2 年のうちに破産した"


# --- 数字（遅い版: CI の balance ジョブで回る）-----------------------------------

@pytest.mark.slow
@pytest.mark.parametrize("style", balance.STYLES)
@pytest.mark.parametrize("stage", NEW)
def test_new_stage_never_goes_bankrupt(stage, style):
    went_bankrupt, _ = run_and_watch(5, 1, style, stage)
    assert not went_bankrupt, f"{stage} が {style} で 5 年のうちに破産した"


@pytest.mark.slow
@pytest.mark.parametrize("style", balance.STYLES)
@pytest.mark.parametrize("stage", EXISTING)
def test_existing_stages_unchanged(stage, style):
    _, row = run_and_watch(5, 1, style, stage)
    want = BASELINE["slow"][f"{stage}/{style}"]
    assert {k: row[k] for k in KEYS} == want, "既存のステージの 5 年の数字が変わった"
