"""ステージ（地域）: 建物の広さ・家賃・客層・季節の波・集客の経路・人の集まりやすさがちがう。

東京 → 地方都市 → 山あい の順に解放する。前のステージでムシュランのハットか部門賞を 1 つ取ると次が開く。
"""

import const as c
from sim.business import TYPES

# extra_rooms: 開業時から建っている部屋（地方都市は銭湯を継ぐので内湯がある）。rent: 月の家賃の基本（ロビー・廊下）、rent_cell: 部屋 1 マスあたりの家賃（借りている広さに比例）。wage: Lv1 のスタッフの時給の目安。price: 客が納得する入浴料の倍率（都心は相場が高い）。width: 建物を広げられる最大の幅（マス。開業時は const.START_WIDTH）。extend: 増築 1 マス（列）あたりの工事費。mix: 客層ごとの来店の倍率（TYPES の順）。season: 春夏秋冬の来店の倍率
# channels: 集客の経路の重み（通りすがり / 口コミ / SNS / 常連）。合計 1
# regulars: 開業時の常連（なければ const.START_REGULARS）。regular_rate: 常連が満足度に近づく速さの倍率（地元の人は評判がすぐ伝わる）
# staff: 応募者のレベル 1 / 2 / 3 の出やすさ。applicant: 毎月、役職ごとに応募者が来る確率
# water: 水風呂の質の上乗せ（天然水）。snow: 冬の各月に大雪で客足が止まる確率
# brand: 開業時の店名とロゴ（const.START_BRAND に上書き。東京は「真夜中のサウナ」、地方都市は「街の湯」）
# outdoor: 1 階の手前（ZONES の down）が屋外。森の外気浴・川の水風呂・テントサウナ（アウトドアサウナ）
STAGES = {
    "tokyo": dict(rent=300_000, rent_cell=25_000, wage=1_300, price=1.3, width=16, extend=5_000_000, brand=dict(name_a=4, name_b=0, mark=5), mix=(1.2, 0.9, 0.5, 3.0), season=(1.0, 1.0, 1.0, 1.05),
                  channels=dict(walk=0.5, word=0.35, sns=0.1, regular=0.05),
                  staff=(3, 4, 2), applicant=1.0, water=0.0, snow=0.0),
    "city": dict(extra_rooms=(("bath", 0, 4, "down", 5, 3),), rent=100_000, rent_cell=9_000, wage=1_100, price=1.0, width=24, extend=2_500_000, brand=dict(name_a=1, name_b=2, mark=4, frame=2), mix=(0.9, 1.4, 1.6, 0.9), season=(1.0, 0.9, 1.0, 1.2),
                 channels=dict(walk=0.3, word=0.1, sns=0.05, regular=0.55), regulars=1.0, regular_rate=1.3,
                 staff=(5, 3, 1), applicant=0.9, water=0.0, snow=0.0),
    "mountain": dict(rent=50_000, rent_cell=4_000, wage=1_050, price=1.0, width=22, extend=2_000_000, mix=(1.4, 1.0, 0.6, 0.2), season=(0.75, 1.2, 1.3, 1.15),
                     channels=dict(walk=0.0, word=0.5, sns=0.45, regular=0.05),
                     staff=(6, 2, 1), applicant=0.55, water=0.1, snow=0.25, outdoor=True),
}
ORDER = tuple(STAGES)
OLD_NAMES = {"lake": "mountain", "station": "tokyo", "town": "city", "roadside": "city"}  # 版 7 より前の立地


def mix(stage):
    return dict(zip(TYPES, STAGES[stage]["mix"]))


def unlocked(stage, cleared):
    """cleared: 受賞したことのあるステージ。最初のステージはいつでもえらべる。"""
    i = ORDER.index(stage)
    return i == 0 or ORDER[i - 1] in cleared


def outdoor(stage, floor, side):
    """そのステージ・階・側が屋外か。"""
    return bool(STAGES[stage].get("outdoor")) and floor == 0 and side == "down"


def stairs_x(width):
    """廊下の右端の階段の x（平面図。客の絵の左上）。width は建物のいまの幅（マス）。"""
    return (width - 1) * c.CELL - c.SPRITE
