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

SAVE_VERSION = 2

# --- 客の動き（座標は基準 256 幅、客スプライト 8×8 の左上）---------------
SPRITE = 8
ENTRANCE_X = -48            # 画面の左外。ここから入ってここへ帰る
WALK_SPEED = 1.5            # 1 ティックに進む px
LANE_Y = (CORRIDOR_Y + 2, CORRIDOR_Y + CORRIDOR_H - SPRITE - 2)  # 廊下で歩く高さの範囲
MAX_GUESTS = 80

# 施設の中で客が居る位置（区画の左上からのずれ）。数が定員になる
SPOTS = {
    "reception": [(LOT_W // 2 - 4, 12)],
    "sauna": [(5, 3), (19, 3), (33, 3), (5, 15), (19, 15), (33, 15)],
    "water": [(10, 10), (26, 18), (40, 11)],
    "rest": [(9, 4), (25, 4), (41, 4)],
}
USE_TICKS = {"reception": 20, "sauna": 150, "water": 40, "rest": 90}
PATIENCE_TICKS = 300        # 満員のとき廊下で待てる長さ

# --- 来店 -------------------------------------------------------------
ARRIVAL_PER_TICK = 0.011    # ★2.5・入浴料 ¥800・春 のときの来店確率
SEASON_FACTOR = (1.0, 0.85, 1.0, 1.2)
SETS_WEIGHTS = (30, 50, 20)   # 希望セット数 1 / 2 / 3 の割合
SKILL_WEIGHTS = (30, 50, 20)  # ビギナー / ふつう / ガチ勢 の割合

# --- 設定の初期値と客の好み --------------------------------------------
START_PRICE = 800
START_SAUNA_TEMP = 90
START_WATER_TEMP = 16
FAIR_PRICE = 800
PREF_SAUNA = (84, 90, 96)   # 慣れごとの好みの温度
PREF_WATER = (19, 16, 13)
TEMP_SPAN_SAUNA = 15        # 好みからこれだけ外れると質が 0 になる幅
TEMP_SPAN_WATER = 8
MIN_QUALITY = 0.3

# --- ととのい度と口コミ ------------------------------------------------
TOTONOI_PER_SET = 50        # 質がすべて 1.0 のとき 1 セットで増える量
BASE_QUALITY = {"sauna": 0.85, "rest": 0.8}  # 増設前の施設の質
SKIP_QUALITY = 0.4          # 水風呂・外気浴に入れなかったときの質
UNHAPPY_PER_WAIT_TICK = 0.1
UNHAPPY_PER_SKIP = 15
UNHAPPY_LIMIT = 60          # 不満がここまで溜まると満足度の不満ぶんが 0 になる
REVIEW_TOTONOI_WEIGHT = 0.75
REVIEW_PRICE_PENALTY = 0.6
REVIEW_WINDOW = 50
REVIEW_PRIOR = 10           # 開業時に ★2.5 の口コミがこの件数あるものとして扱う
RATING_ARRIVAL = (0.4, 0.24)  # 来店係数 = a + b × ★評価
PRICE_ELASTICITY = 1.5
SALES_HISTORY = 8           # 売上グラフに残す月数
