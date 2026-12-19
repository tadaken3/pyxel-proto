"""ステージ（地域）: 建物の広さ・家賃・客層・季節の波・集客の経路・人の集まりやすさがちがう。

東京 → 地方都市 → 山あい の順に解放する。前のステージでムシュランのハットか部門賞を 1 つ取ると次が開く。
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
# yard: 屋内のものだが、このステージでは屋外の列にも置ける種類（山あいの水風呂。川の上に置けば、川の水風呂）
# rooftop: ビルの中の店（都心）。1 階は手前の列も屋内で、屋外は屋上（2 階）だけ。屋上は奥も手前も屋外
# spots: 1 階の地形 (種類, 列, 左, 右)。左右は更衣室の右はしから数えた列（右が None なら建物のはしまで）。
#        ロビーを広げて浴場が右へずれると、地形もいっしょにずれる。
#        boiler（ボイラー室）と forest（森）には何も置けない。river（川）には水風呂だけ置けて、川の水の上乗せがつく
# ロビー（受付のある、更衣室より左）は 5 列。受付（4 列）の手前に、売店（2 列～）と食事処（3 列～）が両方おさまり、
# 受付のとなりに飾りを 1 つ置ける列が残る。前は 4 列で、売店と食事処のどちらかしか 1 階に建てられなかった
STAGES = {
    # 都心: 狭いビルの 1 フロア。開業時は 18 列。テラスはなく、外気浴は屋上（2 階）に作る。開業時は内気浴
    "tokyo": dict(rooms=(("reception", 0, 0, "up", 4, 3), ("locker", 0, 5, "full", 2, 8),
                         ("sauna", 0, 7, "up", 4, 3), ("water", 0, 11, "up", 2, 3), ("indoor_rest", 0, 7, "down", 3, 3, {"level": 2})),
                  rooftop=True, start=18, rent=300_000, rent_cell=25_000, wage=1_300, price=1.3, width=24, extend=5_000_000, brand=dict(name_a=4, name_b=0, mark=5), mix=(1.2, 0.9, 0.5, 3.0), season=(1.0, 1.0, 1.0, 1.05),
                  channels=dict(walk=0.5, word=0.35, sns=0.1, regular=0.15),
                  staff=(3, 4, 2), applicant=1.0, water=0.0, snow=0.0),
    # 地方都市: 街の銭湯を継ぐ。更衣室の先に洗い場・大きな内湯・小さめのサウナ・水風呂、坪庭に外気浴。更衣室のすぐ先の手前はボイラー室で、坪庭はその右
    "city": dict(rooms=(("reception", 0, 0, "up", 4, 3), ("locker", 0, 5, "full", 3, 8),
                        ("wash", 0, 8, "up", 3, 3), ("bath", 0, 11, "up", 5, 3), ("sauna", 0, 16, "up", 3, 3),
                        ("water", 0, 19, "up", 2, 3), ("rest", 0, 16, "down", 2, 3)),
                 spots=(("boiler", "down", 0, 6),), start=24, rent=100_000, rent_cell=7_500, wage=1_100, price=1.15, width=30, extend=2_500_000, brand=dict(name_a=1, name_b=2, mark=4, frame=2), mix=(0.9, 1.4, 1.6, 0.9), season=(1.0, 0.9, 1.0, 1.1),
                 channels=dict(walk=0.3, word=0.1, sns=0.05, regular=0.55), regulars=1.0, regular_rate=1.3,
                 staff=(5, 3, 1), applicant=0.9, water=0.0, snow=0.0),
    # 山あい: 丸太小屋のサウナ。更衣室を出てすぐの庭を川が横切り、そこに水風呂、その右に森の外気浴（薪ストーブは自分で入れる）。小屋の奥の右のほうは森で、増築しても屋内は増えない
    "mountain": dict(rooms=(("reception", 0, 0, "up", 4, 3), ("locker", 0, 5, "full", 2, 8),
                            ("sauna", 0, 7, "up", 3, 3), ("water", 0, 7, "down", 2, 3), ("rest", 0, 10, "down", 2, 3)),
                     spots=(("river", "down", 0, 3), ("forest", "up", 13, None)), start=16, yard=("water",), theme="cabin", rent=50_000, rent_cell=4_000, wage=1_050, price=1.0, width=26, extend=2_000_000, mix=(1.4, 1.0, 0.6, 0.2), season=(0.75, 1.2, 1.3, 0.9),
                     channels=dict(walk=0.0, word=0.5, sns=0.45, regular=0.05),
                     staff=(6, 2, 1), applicant=0.45, water=0.1, snow=0.25, outdoor=True),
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
    本編は 東京 → 地方都市 → 山あい の順。最初のステージはいつでもえらべる。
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
