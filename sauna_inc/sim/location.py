"""ステージ（地域）: 建物の広さ・家賃・客層・季節の波・集客の経路・人の集まりやすさがちがう。

東京 → 地方都市 → 山あい → 柱のビル → 浜小屋 の順に解放する。前のステージでムシュランのハットか部門賞を 1 つ取ると次が開く。
追加ステージ（有料の追加パック）は、ステージに "pack" を書き、PACKS に商品を登録する。
パックのステージは、受賞の順番に関係なく、そのパックを買っていれば遊べる。
"""

import const as c
from sim.business import TYPES

# rooms: 開業時の間取り（なければ const.START_ROOMS。7 つ目は部屋の設定の上書き）。start: 開業時の建物の幅（マス。なければ const.START_WIDTH）。rent: 月の家賃の基本（ロビー・廊下）、rent_cell: 部屋 1 マスあたりの家賃（借りている広さに比例）。wage: Lv1 のスタッフの時給の目安。price: 客が納得する入浴料の倍率（都心は相場が高い）。width: 建物を広げられる最大の幅（マス。開業時は const.START_WIDTH）。extend: 増築 1 マス（列）あたりの工事費。mix: 客層ごとの来店の倍率（TYPES の順）。season: 春夏秋冬の来店の倍率
# channels: 集客の経路の重み（通りすがり / 口コミ / SNS / 常連）。合計はおよそ 1（都心は、常連が育つとそのぶん上に乗る。7-134）
# regulars: 開業時の常連（なければ const.START_REGULARS = 0。地方都市は銭湯を継ぐので、先代からの常連がいる）。regular_rate: 常連が満足度に近づく速さの倍率（地元の人は評判がすぐ伝わる）
# staff: 応募者のレベル 1 / 2 / 3 の出やすさ。applicant: 毎月、役職ごとに応募者が来る確率
# water: 水風呂の質の上乗せ（天然水）。snow: 冬の各月に大雪で客足が止まる確率
# brand: 開業時の店名とロゴ（const.START_BRAND に上書き。東京は「真夜中のサウナ」、地方都市は「街の湯」）
# outdoor: 1 階の屋外の列（浴場の手前）が自然の庭。森の外気浴・川の水風呂・テントサウナ（アウトドアサウナ）
# yard: 屋内のものだが、このステージでは屋外の列にも置ける種類（山あいの川の水風呂・浜小屋の海）
# blocked: 部屋を決して置けないマス (階, 列, 行)。柱のビルの柱と壁。廊下の行（const.ZONES の外）には置かない（客が通れなくなる）
# open_back: 1 階の浴場の側は、奥の列も屋外（浜小屋）。屋内の浴場のもの（facilities の zone が "bath"）は yard に入れたものだけ置ける
# snow_event: 冬の荒天のイベントの名前（なければ "snow" の大雪。浜小屋は冬の荒れた海）
# scene: 景色の描き方（view/iso.background）。なければステージの id
STAGES = {
    # 都心: 狭いビルの 1 フロア。開業時は 17 列（浴場の手前の列はビルのテラス）
    "tokyo": dict(start=17, rent=300_000, rent_cell=25_000, wage=1_300, price=1.3, width=23, extend=5_000_000, brand=dict(name_a=4, name_b=0, mark=5), mix=(1.2, 0.9, 0.5, 3.0), season=(1.0, 1.0, 1.0, 1.05),
                  channels=dict(walk=0.5, word=0.35, sns=0.1, regular=0.15),
                  staff=(3, 4, 2), applicant=1.0, water=0.0, snow=0.0),
    # 地方都市: 街の銭湯を継ぐ。更衣室の先に洗い場・大きな内湯・小さめのサウナ・水風呂、坪庭に外気浴
    "city": dict(rooms=(("reception", 0, 0, "up", 4, 3), ("locker", 0, 4, "full", 3, 8),
                        ("wash", 0, 7, "up", 3, 3), ("bath", 0, 10, "up", 5, 3), ("sauna", 0, 15, "up", 3, 3),
                        ("water", 0, 18, "up", 2, 3), ("rest", 0, 15, "down", 2, 3)), start=23, rent=100_000, rent_cell=7_500, wage=1_100, price=1.15, width=29, extend=2_500_000, brand=dict(name_a=1, name_b=2, mark=4, frame=2), mix=(0.9, 1.4, 1.6, 0.9), season=(1.0, 0.9, 1.0, 1.1),
                 channels=dict(walk=0.3, word=0.1, sns=0.05, regular=0.55), regulars=1.0, regular_rate=1.3,
                 staff=(5, 3, 1), applicant=0.9, water=0.0, snow=0.0),
    # 山あい: 丸太小屋のサウナ。更衣室の先の庭（手前）に川の水風呂と森の外気浴（薪ストーブは自分で入れる）
    "mountain": dict(rooms=(("reception", 0, 0, "up", 4, 3), ("locker", 0, 4, "full", 2, 8),
                            ("sauna", 0, 6, "up", 3, 3), ("water", 0, 6, "down", 2, 3), ("rest", 0, 8, "down", 2, 3)),
                     start=15, yard=("water",), theme="cabin", rent=50_000, rent_cell=4_000, wage=1_050, price=1.0, width=25, extend=2_000_000, mix=(1.4, 1.0, 0.6, 0.2), season=(0.75, 1.2, 1.3, 0.9),
                     channels=dict(walk=0.0, word=0.5, sns=0.45, regular=0.05),
                     staff=(6, 2, 1), applicant=0.45, water=0.1, snow=0.25, outdoor=True),
    # 柱のビル: 駅裏の古い雑居ビル。帯の途中に動かせない柱（廊下ぞいの行）と、奥の壁の出っぱり（奥の行）がある。
    # 部屋の幅を柱と柱のあいだに合わせて決めるパズル。家賃は安いが、置ける場所が少ない。
    # 柱は 9・15・21 列の廊下ぞい（その列には上下とも部屋を置けない）。奥の壁は 12・18 列の奥（奥行き 3 の部屋だけ置けない）
    "pillar": dict(rooms=(("reception", 0, 0, "up", 4, 3), ("locker", 0, 4, "full", 2, 8),
                          ("sauna", 0, 6, "up", 3, 3), ("water", 0, 10, "up", 2, 3), ("rest", 0, 6, "down", 3, 3)),
                   blocked=((0, 9, 2), (0, 9, 5), (0, 12, 0), (0, 15, 2), (0, 15, 5), (0, 18, 0), (0, 21, 2), (0, 21, 5),
                            (1, 9, 2), (1, 9, 5), (1, 15, 2), (1, 15, 5), (1, 21, 2), (1, 21, 5)),
                   start=17, scene="tokyo", rent=100_000, rent_cell=9_000, wage=1_100, price=1.1, width=25, extend=2_500_000,
                   brand=dict(name_a=4, name_b=3, mark=0), mix=(1.3, 1.0, 0.5, 2.6), season=(1.0, 0.95, 1.0, 1.1),
                   channels=dict(walk=0.45, word=0.3, sns=0.1, regular=0.15),
                   staff=(4, 3, 2), applicant=0.9, water=0.0, snow=0.0),
    # 浜小屋: 海辺の小屋。1 階の浴場の側は奥も手前も屋外（砂浜）。屋内のサウナや水風呂は 2 階に。
    # 1 階には、テントサウナ・外気浴・露天風呂と、海（yard の水風呂）だけ。夏に強く、冬は客が遠のき、海が荒れる
    "beach": dict(rooms=(("reception", 0, 0, "up", 4, 3), ("locker", 0, 4, "full", 2, 8),
                         ("tent", 0, 6, "up", 4, 3), ("water", 0, 10, "up", 3, 3), ("rest", 0, 6, "down", 4, 3)),
                  start=15, yard=("water",), open_back=True, outdoor=True, scene="beach", snow_event="rough_sea",
                  rent=60_000, rent_cell=4_500, wage=1_100, price=1.15, width=25, extend=2_000_000,
                  brand=dict(name_a=5, name_b=1, mark=4), mix=(1.4, 1.2, 1.2, 0.5), season=(1.05, 1.5, 1.05, 0.8),
                  channels=dict(walk=0.3, word=0.25, sns=0.45, regular=0.05),
                  staff=(5, 3, 1), applicant=0.7, water=0.05, snow=0.35),
}
# 追加パック: パックの id → 商品 id（App Store Connect の非消耗型の課金アイテム）。
# ステージのデータはアプリの中に入れて配り、買った人だけ解放する（遊びの中身をあとからダウンロードしない）
# 例: PACKS = {"onsen": dict(product="jp.tadaken3.thesauna.pack.onsen")}、STAGES["onsen"] = dict(..., pack="onsen")
# 追加ステージの景色は、専用の描き方ができるまで scene で既存のステージの描き方を借りられる（scene="mountain" など）
PACKS = {}

ORDER = tuple(STAGES)


def mix(stage):
    return dict(zip(TYPES, STAGES[stage]["mix"]))


def pack_of(stage):
    """そのステージが入っている追加パックの id。本編なら None。"""
    return STAGES[stage].get("pack")


def lock_reason(stage, cleared, owned=()):
    """遊べない理由: None（遊べる）/ "clear"（前のステージで受賞していない）/ "purchase"（パックを買っていない）。

    cleared: 受賞したことのあるステージ。owned: 買ったパックの id。
    本編は 東京 → 地方都市 → 山あい → 柱のビル → 浜小屋 の順。最初のステージはいつでもえらべる。
    """
    pack = pack_of(stage)
    if pack is not None:
        return None if pack in owned else "purchase"
    base = [s for s in ORDER if pack_of(s) is None]
    i = base.index(stage)
    return None if i == 0 or base[i - 1] in cleared else "clear"


def unlocked(stage, cleared, owned=()):
    return lock_reason(stage, cleared, owned) is None


def stairs_x(width):
    """廊下の右端の階段の x（平面図。客の絵の左上）。width は建物のいまの幅（マス）。"""
    return (width - 1) * c.CELL - c.SPRITE
