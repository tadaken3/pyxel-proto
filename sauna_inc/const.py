"""画面の寸法・色・バランス値。数字はここに集める。"""

# --- 画面 -------------------------------------------------------------
CORE_W, CORE_H = 256, 144  # 操作できるものは必ずこの範囲に置く
MAX_W = 320                # 横長の端末ではここまで幅を広げ、余りは背景で埋める
FPS = 30

HUD_H = 14
BAR_H = 16
BAR_Y = CORE_H - BAR_H
MIN_TAP = 16               # 指で押せる最小寸法（設計書 3-3）

# --- 区画（基準 256 幅の中での座標）------------------------------------
LOT_COLS, LOT_ROWS = 4, 2
LOT_W, LOT_H = 58, 40
LOT_X0, LOT_GAP = 4, 4
LOT_Y = (18, 86)           # 上段・下段
CORRIDOR_Y, CORRIDOR_H = 61, 22
DOOR_W = 10

# --- Pyxel の 16 色 ----------------------------------------------------
BLACK, NAVY, PURPLE, TEAL, BROWN, DBLUE, LBLUE, WHITE = range(8)
RED, ORANGE, YELLOW, LIME, CYAN, GRAY, PINK, PEACH = range(8, 16)

# --- 時間 -------------------------------------------------------------
TICKS_PER_MONTH = 30 * FPS  # ×1 で 1 か月 30 秒
MONTHS_PER_SEASON = 3
SPEEDS = (1, 2, 4, 0)       # 操作バーのボタンで順に切り替え。0 は停止

# --- 開業時 -----------------------------------------------------------
START_FUNDS = 50_000
START_RATING = 2.5
START_LOTS = ("sauna", None, "water", "rest", "reception", None, None, None)
RECEPTION_LOT = 4           # 受付はとりこわせない

SAVE_VERSION = 3

# --- 客の動き（座標は基準 256 幅、客スプライト 8×8 の左上）---------------
SPRITE = 8
ENTRANCE_X = -48            # 画面の左外。ここから入ってここへ帰る
WALK_SPEED = 1.5            # 1 ティックに進む px
LANE_Y = (CORRIDOR_Y + 2, CORRIDOR_Y + CORRIDOR_H - SPRITE - 2)  # 廊下で歩く高さの範囲
MAX_GUESTS = 80

PATIENCE_TICKS = 300        # 満員のとき廊下で待てる長さ

# --- 来店 -------------------------------------------------------------
ARRIVAL_PER_TICK = 0.0096   # 来店の強さ 1.0・★2.5・春 のときの来店確率
SEASON_FACTOR = (1.0, 0.85, 1.0, 1.2)
SETS_WEIGHTS = (30, 50, 20)   # 希望セット数 1 / 2 / 3 の割合
SKILL_WEIGHTS = (30, 50, 20)  # ビギナー / ふつう / ガチ勢 の割合

# --- 設定の初期値と客の好み --------------------------------------------
START_PRICE = 800
START_SAUNA_TEMP = 90
START_WATER_TEMP = 16
BASE_FAIR_PRICE = 400       # 何もない店でも払える額。施設がこれを押し上げる（sim/business.py）
PREF_SAUNA = (84, 90, 96)   # 慣れごとの好みの温度
PREF_WATER = (19, 16, 13)
TEMP_SPAN_SAUNA = 15        # 好みからこれだけ外れると質が 0 になる幅
TEMP_SPAN_WATER = 8
MIN_QUALITY = 0.3

# --- ととのい度と口コミ ------------------------------------------------
TOTONOI_PER_SET = 50        # 質がすべて 1.0 のとき 1 セットで増える量
SKIP_QUALITY = 0.4          # 水風呂・外気浴に入れなかったときの質
UNHAPPY_PER_WAIT_TICK = 0.1
UNHAPPY_PER_SKIP = 15
UNHAPPY_PER_SKIP_EXTRA = 5  # 食事・売店・ラウンジに入れなかったとき
LOUNGE_RELIEF = 20          # ラウンジで減る不満
UNHAPPY_LIMIT = 60          # 不満がここまで溜まると満足度の不満ぶんが 0 になる
REVIEW_TOTONOI_WEIGHT = 0.75
REVIEW_PRICE_PENALTY = 0.4
REVIEW_WINDOW = 50
REVIEW_PRIOR = 10           # 開業時に ★2.5 の口コミがこの件数あるものとして扱う
RATING_ARRIVAL = (0.4, 0.24)  # 来店係数 = a + b × ★評価
PRICE_ELASTICITY = 1.5
PRICE_FACTOR_MAX = 1.3      # 安くしても来店が増える上限
SALES_HISTORY = 8           # 売上グラフに残す月数

# --- 客層（sim/business.TYPES の順: サウナー / 風呂好き / ファミリー / 仕事帰り）---
BATH_WARM_QUALITY = 0.6     # お風呂をサウナ代わりにしたときの「あたため」の質
BATH_REPEAT = 0.3           # 同じ種類のお風呂に 2 回目に入ったときの満足の割合
MAX_BATHS = {"bather": 4, "family": 2, "worker": 1}
CUSTOMER = {
    #          お風呂 1 種  セットの倍率  ラウンジ  食事   食事/売店/ラウンジに寄る確率
    "sauner": dict(bath=0, set=1.0, lounge=12, meal=10, p_meal=0.35, p_shop=0.25, p_lounge=0.2),
    "bather": dict(bath=30, set=1.0, lounge=12, meal=10, p_meal=0.4, p_shop=0.25, p_lounge=0.4),
    "family": dict(bath=22, set=1.0, lounge=25, meal=25, p_meal=0.85, p_shop=0.3, p_lounge=0.8),
    "worker": dict(bath=65, set=2.2, lounge=12, meal=10, p_meal=0.15, p_shop=0.1, p_lounge=0.05),
}
SHOP_GAIN = 5
BUSINESS_BONUS = {           # 業態が客層の来店を押し上げる倍率
    "sauna_spec": {"sauner": 1.3},
    "sento": {"bather": 1.2, "worker": 1.2},
    "super": {"family": 1.5},
}
