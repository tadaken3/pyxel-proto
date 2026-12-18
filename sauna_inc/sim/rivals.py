"""ライバル店（ステージごとに 2〜3 店。名前は架空、特徴はサウナー なら分かるオマージュ）。Pyxel には依存しない。

ライバルは毎年ムシュランで採点され、発表のあとに観点ごとの勝ち負けを見せる。
年に 1〜2 回ほど動く: 設備を新しくする / イベントを開く / 近くに 2 号店を出す / スタッフを引き抜く。
"""

import const as c
from sim import judging

# scores: 1 年目の点（熱 / 冷 / 休 / 湯 / 食 / 物 / 接客 / 楽しさ / 場 / 革新）。grow: 毎年いちばん伸びる観点（＋1）
RIVALS = {
    "tokyo": (
        # 都心（渋谷のイメージ）。名前は実在の店のもじり
        dict(key="saunaz", scores=(16, 13, 13, 5, 12, 12, 13, 17, 15, 12), grow="fun"),     # 個性のちがうサウナ室がずらり。音や光の演出
        dict(key="shuren", scores=(18, 15, 12, 6, 8, 9, 12, 16, 13, 12), grow="heat"),      # 熱さと熱波で鍛える道場。ストイック
        dict(key="kaishin", scores=(11, 15, 12, 15, 8, 6, 15, 8, 18, 8), grow="place"),     # 壁画のあるデザイナーズ銭湯。軟水の水風呂、常連
    ),
    "city": (
        # 地方都市（川越のイメージ）。名前は実在の店のもじり
        dict(key="ozeki", scores=(17, 15, 14, 10, 13, 11, 14, 15, 14, 10), grow="heat"),    # 相撲がテーマの大きなサウナ。熱とにぎわい
        dict(key="kashiya", scores=(13, 13, 15, 6, 10, 11, 14, 11, 16, 12), grow="place"),  # 菓子屋の横丁のそばの、小さなデザインサウナ
    ),
    "mountain": (
        # 山あい（長野のイメージ）。名前は実在の店のもじり
        dict(key="hotaru", scores=(11, 13, 16, 18, 13, 11, 15, 9, 17, 9), grow="bath"),     # 森の中のかけ流しの温泉。露天と食事
        dict(key="yujiba", scores=(15, 14, 15, 13, 12, 10, 14, 11, 15, 13), grow="rest"),   # 古い旅館を直した湯治場。泊まってととのう
        dict(key="tabijitaku", scores=(15, 17, 13, 5, 9, 10, 15, 12, 13, 12), grow="cold"), # 宿の小さなサウナ。湧き水の水風呂
    ),
    "pillar": (
        # 柱のビル（駅裏の雑居ビル）。名前は架空で、実在の店のもじりではない
        dict(key="chika", scores=(17, 14, 11, 4, 11, 8, 12, 12, 11, 11), grow="heat"),      # 地下の熱いサウナ。深夜の常連
        dict(key="okujo", scores=(13, 12, 16, 5, 9, 10, 13, 14, 15, 12), grow="rest"),      # 屋上の外気浴。夜景
    ),
    "beach": (
        # 浜小屋（海辺）。名前は架空で、実在の店のもじりではない
        dict(key="namima", scores=(12, 16, 14, 6, 14, 10, 13, 15, 15, 10), grow="cold"),    # 夏だけの海の家。海の水風呂
        dict(key="hamakaze", scores=(15, 13, 15, 4, 9, 9, 12, 14, 14, 13), grow="heat"),    # 浜のテントサウナ。薪と海風
    ),
}
ACTIONS = ("renew", "event", "branch", "poach")
ACTION_CHANCE = 0.12        # 毎月、どれかのライバルが動く確率
RENEW_GAIN = 2              # 設備を新しくすると、その観点が上がる
RIVAL_EVENT = dict(arrival=0.85)   # ライバルのイベントの月、こちらの来店の倍率
BRANCH_PRESSURE = 0.95      # 近くに 2 号店ができると、こちらの来店がずっとこの倍率に（重なる）
PRESSURE_MIN = 0.8
POACH_MORALE = 50           # やる気がこれ未満のスタッフは引き抜かれる


def roster(stage):
    return RIVALS[stage]


def start_state(stage):
    """ライバルごとの、設備の更新で上がった点（観点ごと）。"""
    return [dict.fromkeys(judging.VISIT_ASPECTS, 0) for _ in RIVALS[stage]]


def scores(stage, index, year, bonus):
    """year 年目のライバルの点（各観点 0〜ASPECT_MAX）。"""
    spec = RIVALS[stage][index]
    out = {}
    for aspect, base in zip(judging.ASPECTS, spec["scores"]):
        value = base + bonus.get(aspect, 0) + (year - 1 if aspect == spec["grow"] else 0)
        out[aspect] = max(0, min(c.ASPECT_MAX, value))
    return out


def results(stage, year, state):
    """発表の年のライバルの結果: [{"key", "scores", "total", "hats"}]。審査員団の採点は店と同じ。"""
    out = []
    for i, spec in enumerate(RIVALS[stage]):
        s = scores(stage, i, year, state[i])
        points = [judging.judge_points(j, s) for j in judging.JUDGES]
        total = round(sum(points) / len(points) + s["character"])
        recommended = sorted(judging.hats(p + s["character"]) for p in points)  # ライバルは全設備あり
        out.append({"key": spec["key"], "scores": s, "total": total,
                    "hats": recommended[len(recommended) // 2]})
    return out
