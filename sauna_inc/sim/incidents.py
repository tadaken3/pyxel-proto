"""珍客とハプニング: ときどき起きて、2 つの対応から選ぶ。Pyxel には依存しない。

選んだ結果で、資金・話題・マナー・汚れ・常連・ファン・来店（1 か月）が動く。
luck のある選択肢は、確率で「うまくいった」ほうの結果になる（実況で盛り上がる賭け）。
"""

import const as c

CHANCE = 0.3       # 毎月、何か起きる確率（前のできごとから WAIT か月は起きない）
WAIT = 2
FIRST_MONTH = 2    # 開業から この月までは起きない

# kind: guest（珍客）/ trouble（ハプニング）。needs: その種類の部屋が要る（なければ起きない）
# options: 2 つの対応。effects: funds / buzz / manners / dirt / regulars / fans / boost=(名前, 来店の倍率)
# luck: (確率, うまくいったときの effects)。当たると結果のキーが "a_lucky" / "b_lucky" になる
INCIDENTS = {
    # --- 珍客 ---
    "gaman": dict(kind="guest", needs=("sauna", "loyly", "tent"), options=(
        dict(manners=6),                                              # 止める
        dict(manners=-6, luck=(0.5, dict(buzz=0.8, fans=40))),        # 見守る: 名勝負になれば話題に
    )),
    "diver": dict(kind="guest", needs=("water", "single"), options=(
        dict(manners=6, regulars=-0.03),                              # 注意する
        dict(manners=-10, dirt=10, buzz=0.3),                         # 見逃す
    )),
    "nushi": dict(kind="guest", needs=("rest",), options=(
        dict(manners=5, regulars=-0.08),                              # どいてもらう
        dict(manners=-6, regulars=0.08),                              # そっとしておく
    )),
    "tv_crew": dict(kind="guest", needs=(), options=(
        dict(dirt=15, boost=("tv", 1.5)),                             # 受ける
        dict(manners=4, regulars=0.05),                               # 断る（常連が喜ぶ）
    )),
    "sleeper": dict(kind="guest", needs=("rest",), options=(
        dict(manners=3),                                              # 起こす
        dict(buzz=0.3, luck=(0.4, dict(buzz=0.9, regulars=0.05))),    # 寝かせておく: 「帰りたくない店」と話題に
    )),
    "influencer": dict(kind="guest", needs=(), options=(
        dict(funds=-50_000, buzz=0.4, luck=(0.5, dict(funds=-50_000, buzz=1.2))),  # 招待する
        dict(buzz=-0.2, regulars=0.03),                               # ふつうに料金をもらう
    )),
    # --- ハプニング ---
    "big_stove": dict(kind="trouble", needs=("sauna", "loyly"), options=(
        dict(funds=-1_500_000),                                       # すぐ直す
        dict(boost=("nuru", 0.8), luck=(0.3, dict(boost=("nuru", 1.25), buzz=0.8))),  # ぬるいまま営業: たまに逆にうける
    )),
    "chiller": dict(kind="trouble", needs=("water", "single"), options=(
        dict(funds=-400_000),                                         # 氷を買ってしのぐ
        dict(boost=("warm_water", 0.8), manners=-3),                  # ぬるい水風呂のまま
    )),
    "viral": dict(kind="trouble", needs=(), options=(
        dict(funds=-200_000, boost=("viral", 1.4), buzz=0.5),         # 整理券を配る
        dict(boost=("viral", 1.7), buzz=0.8, dirt=25, manners=-8),    # そのまま受け入れる
    )),
    "storm": dict(kind="trouble", needs=(), options=(
        dict(boost=("storm", 0.3), regulars=0.03),                    # 休業する（安全第一）
        dict(boost=("storm", 0.6), luck=(0.5, dict(boost=("storm", 0.6), regulars=0.1, buzz=0.4))),  # 開ける
    )),
}
BOOST_NAMES = ("nuru", "warm_water", "viral", "storm")


def eligible(game):
    kinds = set(game.kinds)
    return [k for k, spec in INCIDENTS.items() if not spec["needs"] or kinds & set(spec["needs"])]


def apply(game, effects):
    """effects を店に反映する。"""
    game.funds += effects.get("funds", 0)
    game.buzz = max(0.0, min(c.BUZZ_MAX, game.buzz + effects.get("buzz", 0.0)))
    game.manners = max(0.0, min(100.0, game.manners + effects.get("manners", 0)))
    game.dirt = max(0.0, min(100.0, game.dirt + effects.get("dirt", 0)))
    game.regulars = max(0.0, min(c.REGULARS_MAX, game.regulars + effects.get("regulars", 0.0)))
    if game.staff["aufguss"]:
        game.fans = max(0.0, min(c.FANS["cap"], game.fans + effects.get("fans", 0)))
    if "boost" in effects:
        name, arrival = effects["boost"]
        game.boost = None  # できごとの来店の変化は、開催中のものより優先する
        game._start_boost(name, arrival)
