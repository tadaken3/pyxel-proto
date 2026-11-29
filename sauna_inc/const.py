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

SAVE_VERSION = 1
