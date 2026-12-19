"""小目標。上から順に 1 つずつ出す。チュートリアルを兼ねる。"""

import const as c
from sim import location as loc


def _built(game):
    return len(game.rooms)


REST = ("rest", "indoor_rest")  # やすむ部屋（外気浴・内気浴）


def rest_cells(game):
    """やすむ部屋の広さ（マス）。イスの数はこれで決まる。"""
    return sum(r["w"] * r["d"] for r in game.rooms if r["kind"] in REST)


def _more_chairs(game):
    """開業時より休憩所が広い（1 回広げる・もう 1 つ建てる）。開業時の広さはステージごとにちがうので、数では決めない。"""
    start = sum(r[4] * r[5] for r in game.stage.get("rooms", c.START_ROOMS) if r[0] in REST)
    return rest_cells(game) > start


# (キー, 達成の条件, ごほうび)。文言は text_ja.GOALS
GOALS = (
    ("chairs", _more_chairs, 1_250_000),
    ("cleaner", lambda g: g.staff["clean"] is not None, 1_250_000),
    # 安くできることを順に教える（建てる資金がたまるまでの間にやること）
    ("item", lambda g: len(g.items) >= 1, 300_000),
    ("style", lambda g: any(g.styles.values()), 500_000),
    ("decor", lambda g: len(g.decor) >= 1, 300_000),
    ("rating35", lambda g: g.rating >= 3.5, 2_500_000),
    ("build5", lambda g: _built(g) >= 5, 2_500_000),
    ("rank50", lambda g: g.rank <= 50, 5_000_000),
    ("build7", lambda g: _built(g) >= 7, 5_000_000),
    ("rating40", lambda g: g.rating >= 4.0, 7_500_000),
    ("rank20", lambda g: g.rank <= 20, 7_500_000),
    ("floor2", lambda g: g.has_2f, 7_500_000),
    ("rank10", lambda g: g.rank <= 10, 12_500_000),
    ("hat1", lambda g: g.best_hats >= 1, 12_500_000),
    ("rank1", lambda g: g.rank <= 1, 0),
)


SET = 2       # 目標の並びの版（セーブに書く。1: 「小物・こだわり・飾り」を足す前）
ADDED_AT = 2  # 版 2 で、この位置に 3 つ足した
ADDED = 3


def migrate(index, saved_set):
    """古い並びで保存した「何番目か」を、いまの並びに直す（足した目標は、済んだものとして飛ばす）。"""
    return index + ADDED if saved_set != SET and index >= ADDED_AT else index


def current(game):
    return GOALS[game.goal] if game.goal < len(GOALS) else None


# お金を使って達成する目標。月末に資金が足りない見こみのときは、すすめずに「まず黒字に」と出す
SPENDING = ("chairs", "cleaner", "item", "style", "decor", "build5", "build7", "floor2")


def tight(game):
    """いまの目標がお金を使うもので、月末に資金が足りない見こみか。足りない額（なければ 0）を返す。

    銀行で借りて足りるなら、すすめてよい。まちかど金融で借りたお金は足りている数に入れない（game.landing）。
    """
    goal = current(game)
    if goal is None or goal[0] not in SPENDING:
        return 0
    return max(0, -game.landing())

INDEX = {goal[0]: i for i, goal in enumerate(GOALS)}

# 目標を進めるごとに、できることが増える: (機能, 目標をいくつ達成したら開くか)。新しく足したものはなく、
# もとからある機能を出す順番を決めただけ。案内つき（game.guided）で始めた店でだけ効く。画面（view）が見て隠す
#   staff: 経営のスタッフ / items: 部屋の小物 / styles: 部屋のこだわり / decor: 飾りと内装・外観
#   ads: 宣伝 / policy: 経営の方針（客層・営業時間・ルール）/ brand: 経営のブランド（ロゴ・グッズ）
FEATURES = (("staff", 1), ("items", 2), ("policy", 2), ("styles", 3), ("decor", 4), ("ads", 5), ("brand", 7))


def met(game, key):
    """その目標の条件を、いま満たしているか（順番に関係なく見る。研修の章が、同じ条件で「できた」を決める）。"""
    return bool(GOALS[INDEX[key]][1](game))


def first_shop(location, cleared, graduated=False):
    """はじめての店か: 最初から選べるステージ（都心）で、まだどこでも受賞していなくて、案内を終えたこともない。
    研修と案内つき（機能を少しずつ開く）は、はじめての店だけのもの。2 つ目からのステージや、
    一度ぜんぶの機能を開いた人のやり直しは、ぜんぶ開いた店で始まる。"""
    return location == loc.ORDER[0] and not cleared and not graduated


def graduated(game):
    """案内つきの店で、ぜんぶの機能を開いた（次の店からは案内をつけない）。"""
    return game.guided and game.goal >= max(need for _, need in FEATURES)


def is_open(game, feature):
    need = dict(FEATURES).get(feature, 0)
    return not game.guided or game.goal >= need


def opened_by(index):
    """目標を index 個達成したときに開く機能。"""
    return [f for f, need in FEATURES if need == index]


def needs(feature):
    """その機能を開くために達成する目標のキー。"""
    return GOALS[dict(FEATURES)[feature] - 1][0]


def steps(game):
    """「できること」の一覧: [(種類, キー, 状態, 条件)]。

    種類 "feature"（機能。条件は目標のキー）/ "facility"（★で解放する施設。条件は★）。
    状態 "open"（できる）/ "next"（次に開く。条件を見せる）/ "later"（その先。名前はまだ見せない）。
    """
    rows, nxt = [], None
    for feature, need in FEATURES:
        if is_open(game, feature):
            state = "open"
        else:
            nxt = need if nxt is None else nxt   # 次に開くもの（同じ目標で一緒に開くものも「次」）
            state = "next" if need == nxt else "later"
        rows.append(("feature", feature, state, needs(feature)))
    for kind, rating in sorted(game.unlock_rating.items(), key=lambda kv: kv[1]):
        rows.append(("facility", kind, "open" if game.is_unlocked(kind) else "next", rating))
    return rows


def reward(game):
    goal = current(game)
    return goal[2] if goal else 0


def guide(game):
    """いまの目標を進めるには、どこを開けばいいか。画面はこれを見て、そこへ連れていく。

    ("card", 部屋の id, カード) / ("staff",) / ("build", カード or None) / ("score",) / ("floor",)。目標がなければ None。
    """
    goal = current(game)
    if goal is None:
        return None
    key = goal[0]
    if key == "chairs":
        room = next((r for r in game.rooms if r["kind"] in ("rest", "indoor_rest")), None)
        return ("card", room["id"], ("expand_w", room["kind"])) if room else ("build", ("build", "rest"))
    if key == "cleaner":
        return ("staff",)
    if key == "item":  # まだ置いていない、いちばん安い小物（その部屋があるもの）
        best = None
        for item in c.ITEMS_ORDER:
            cost = game.item_cost(item)
            room = next((r for r in game.rooms if r["kind"] in c.ITEMS[item]["rooms"]), None)
            if cost is not None and room and (best is None or cost < best[0]):
                best = (cost, room, item)
        return ("card", best[1]["id"], ("item:" + best[2], best[1]["kind"])) if best else ("score",)
    if key == "style":  # いちばん安く変えられる、こだわり
        best = None
        for room in game.rooms:
            for part in game.style_parts(room["id"]):
                if len(game.style_choices(room["id"], part)) < 2:
                    continue
                cost = game.style_cost(room["id"], part, game.next_style(room["id"], part))
                if best is None or cost < best[0]:
                    best = (cost, room, part)
        return ("card", best[1]["id"], ("style:" + best[2], best[1]["kind"])) if best else ("score",)
    if key == "decor":
        return ("build", ("decor", c.DECOR_ORDER[0]))  # 目標の文と同じ、一覧の先頭の飾り（牛乳の自販機）。いちばん安いのぼりではなく
    if key in ("build5", "build7"):
        return ("build", None)
    if key == "floor2":
        return ("floor",)
    return ("score",)  # ★・順位・ムシュラン: 店の評価の「やること」に、足を引っぱっているものが出る
