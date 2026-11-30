"""画面の寸法・色・バランス値。数字はここに集める。"""

# --- 画面 -------------------------------------------------------------
CORE_W, CORE_H = 256, 144  # 画面の部品の座標の単位。操作できるものは必ずこの範囲に置く
MAX_W = 320                # 横長の端末ではここまで幅を広げ、余りは背景で埋める
UI_SCALE = 2               # 実際の画面は CORE の 2 倍（512×288）。メイン画面の絵はこの解像度で描く
SCREEN_H = CORE_H * UI_SCALE
FPS = 30

HUD_H = 14
BAR_H = 16
BAR_Y = CORE_H - BAR_H
MIN_TAP = 16               # 指で押せる最小寸法（設計書 3-3）

# --- 床のマス目（部屋を好きな大きさで置く）-------------------------------
# 1 フロアは GRID_W × GRID_H マス。真ん中の 2 行が廊下で、その上下に部屋を置く。どの部屋も廊下に面する。
# 客の座標（平面図）は 1 マス = CELL px。
GRID_W, GRID_H = 24, 12
CELL = 10
ZONES = {"up": (0, 5), "down": (7, 12)}  # 部屋を置ける行の範囲 [始め, 終わり)。上の部屋は廊下側（下）に、下の部屋は上に出入口
CORRIDOR_Y, CORRIDOR_H = 5 * CELL, 2 * CELL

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
FLOORS = 2
START_ROOMS = (  # (種類, 階, 左端の列, 上か下か, 幅, 奥行き)。受付はとりこわせない
    ("sauna", 0, 2, "up", 4, 2), ("water", 0, 7, "up", 3, 2), ("rest", 0, 11, "up", 3, 2),
    ("reception", 0, 2, "down", 4, 2),
)

SAVE_VERSION = 7

# --- 客の動き（座標は基準 256 幅、客スプライト 8×8 の左上）---------------
SPRITE = 8
ENTRANCE_X = -48            # 画面の左外。ここから入ってここへ帰る
WALK_SPEED = 1.5            # 1 ティックに進む px
LANE_Y = (CORRIDOR_Y + 2, CORRIDOR_Y + CORRIDOR_H - SPRITE - 2)  # 廊下で歩く高さの範囲
MAX_GUESTS = 80

PATIENCE_TICKS = 300        # 満員のとき廊下で待てる長さ

# --- 来店 -------------------------------------------------------------
ARRIVAL_PER_TICK = 0.012    # 来店の強さ 1.0・★2.5・春 のときの来店確率
SETS_WEIGHTS = (30, 50, 20)   # 希望セット数 1 / 2 / 3 の割合
SKILL_WEIGHTS = (30, 50, 20)  # ビギナー / ふつう / ガチ勢 の割合

# --- 設定の初期値と客の好み --------------------------------------------
START_PRICE = 800
START_SAUNA_TEMP = 90
START_WATER_TEMP = 16
BASE_FAIR_PRICE = 400       # 何もない店でも払える額。施設がこれを押し上げる（sim/business.py）
PREF_SAUNA = (84, 90, 96)   # 慣れごとの好みの温度
PREF_WATER = (19, 16, 13)
TEMP_SPAN_SAUNA = 25        # 好みからこれだけ外れると質が 0 になる幅
TEMP_SPAN_WATER = 12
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
UNPAID_STARS = 2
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

# --- 経営メニューで変えられる設定: (最小, 最大, きざみ) -------------------
PRICE_RANGE = (500, 2500, 100)
SAUNA_RANGE = (70, 110, 2)  # サウナ室ごとの温度（経営メニューの「サウナ」は全室まとめて）
WATER_RANGE = (12, 20, 1)
BATH_RANGE = (38, 44, 1)
START_BATH_TEMP = 41
PREF_BATH = (40, 41, 43)    # 慣れごとの好みの湯温
TEMP_SPAN_BATH = 6
LOYLY_MINUTES = (0, 60, 30, 15)       # ロウリュの間隔（0 = なし）
START_LOYLY = 2                       # 30 分ごと
LOYLY_BONUS = (0.0, 0.10, 0.20, 0.30)  # 熱波師 Lv3 以上のときのサウナの質の上乗せ
LOYLY_COST = (0, 500, 1_000, 2_000)    # 月あたりのアロマ水・タオル代
LOYLY_NO_STAFF = 0.9        # 熱波師がいないロウリュサウナの質の倍率

# --- 毎月の支出 --------------------------------------------------------
MAINTENANCE_PER_LEVEL = 100
UTILITY_OTHER = 100         # 温度に関係しない施設 1 つあたり
UTILITY_WARM = (300, 30, 80)   # (基本, 1℃ あたり, 基準の温度): サウナは熱いほど高い
UTILITY_WATER = (200, 40, 20)  # 水風呂は冷たいほど高い
UTILITY_BATH = (500, 80, 38)   # お風呂は熱いほど高い
DEBT_MONTHS_LIMIT = 3       # 資金マイナスがこの月数つづくと倒産

# --- スタッフ ----------------------------------------------------------
STAFF_ROLES = ("aufguss", "front", "clean", "cook")  # 熱波師 / 受付 / 清掃 / 調理
STAFF_MAX_LEVEL = 5
WAGE_PER_LEVEL = 800        # 希望給料の目安（月）
WAGE_STEP = 100
TRAIN_COST_PER_LEVEL = 5_000
START_MORALE = 70
MORALE_CHANGE = (-10, 10)   # 1 か月でやる気が動く幅
MORALE_PERFORMANCE = (0.8, 0.4)  # 働き = a + b × やる気/100
RECEPTION_NO_STAFF = 1.5    # 受付スタッフがいないときの処理時間の倍率
RECEPTION_STAFF = (1.15, 0.1, 0.6)  # 倍率 = a − b × 実力（下限 c）
DIRT_PER_CUSTOMER = 0.5
DIRT_DECAY = (0.002, 0.012)  # 1 ティックに減る汚れ = a + b × 清掃の実力
DIRT_UNHAPPY = 0.25          # 汚れ 1 あたり、帰る客の不満に足す量
COOK_GAIN = (0.6, 0.7, 0.15, 1.5)  # 食事の満足の倍率: なし / a + b × 実力（上限）

# --- 銀行 -------------------------------------------------------------
LOAN_UNIT = 50_000
LOAN_LIMIT = (100_000, 2_000_000)  # 借りられる上限の幅
LOAN_SALES_MONTHS = 6       # 上限 = 直近の月平均売上 × これ × ★評価/3
LOAN_INTEREST = 0.01        # 月利
LOAN_REPAY = (0.05, 5_000)  # 毎月の返済 = 残高 × a（最低 b）

COMMENTS_KEPT = 6

# --- 2 階 -------------------------------------------------------------
SECOND_FLOOR_COST = 200_000

# --- ランキング（季節末に更新）------------------------------------------
START_RANK = 100
RIVAL_TOP, RIVAL_BOTTOM = 87.0, 20.0  # 1 位と 99 位のライバルの点
RANK_WEIGHTS = (50, 30, 20)   # ★評価 / 来店数 / ★4 以上の割合
RANK_VOLUME = 130             # 1 季節にこれだけ客をさばくと来店数が満点

# --- イベント ----------------------------------------------------------
EVENT_TICKS = TICKS_PER_MONTH
AUFGUSS_EVENT = dict(cost=20_000, arrival=1.5, quality=0.15, cooldown=3)  # 熱波師イベント
COLD_WAVE = dict(chance=0.3, arrival=1.3)          # 寒波（冬だけ）
TV_SHOW = dict(chance=0.15, arrival=1.6, rating=4.0)  # TV 取材（★4.0 以上）
BREAKDOWN = dict(chance=0.06, share=0.05, low=3_000, high=30_000)  # 設備故障の修理費

GOAL_CHECK_TICKS = 30
AUTOSAVE_FRAMES = 10 * FPS  # 月末のほかに、この間隔でもセーブする（アプリが急に閉じられても失うのは数秒）

# --- ムシュラン（M9: 5 年の期限と年 1 回の審査）---------------------------
DEADLINE_YEARS = 5              # この年数の審査が終わるとエンディング（そのあとも続けられる）
INSPECTOR_VISITS = 3            # 1 年に覆面調査員が来る回数（春〜秋の月から選ぶ）
INSPECTOR_MONTHS = 9            # 調査員が来るのは各年の最初のこの月数のうち（冬の発表までに帰れるように）
INSPECTOR_SETS = 2              # 調査員が回るセット数
ASPECT_MAX = 20                 # 熱 / 冷 / 休 / 場 / 個性 それぞれの満点（合計 100）
ASPECT_RANGE = dict(heat=(0.5, 1.25), cold=(0.4, 1.0), rest=(0.6, 0.9))  # (この質で 0 点, この質で満点)
PLACE_DIRT, PLACE_UNHAPPY, PLACE_MANNERS = 0.35, 0.35, 0.3  # 「場」の配分: 清潔さ / 待たされなさ / マナー
HAT_SCORES = (70, 82, 92)       # 合計がこれ以上でハット 1 / 2 / 3 個
AWARD_ASPECT = 17               # 部門賞（熱・冷・場）に必要な観点の点
BIB_PRICE, BIB_TOTAL = 900, 50  # ビブ・ロウリュ: 入浴料がこれ以下で、合計がこれ以上
ROOKIE_YEARS, ROOKIE_TOTAL = 2, 45  # 新人賞: この年までで、合計がこれ以上
FAME_PER_HAT, FAME_PER_AWARD = 0.08, 0.03  # 受賞の翌年 1 年間の来店の上乗せ

# --- 集客の経路（ステージごとに重みがちがう: sim/location.STAGES の channels）------------
START_BUZZ = 0.5            # SNS の話題（0〜BUZZ_MAX）。何もしないと毎月冷める
BUZZ_MAX = 3.0
BUZZ_DECAY = 0.8            # 毎月、話題がこれだけ残る
BUZZ_PHOTO = {"open_bath": 0.06, "rest": 0.04, "soda": 0.03, "loyly": 0.03}  # 映える部屋 1 つで毎月増える量
BUZZ_EVENT = {"aufguss": 0.6, "tv": 1.0}  # イベントが始まると増える量
BUZZ_PER_HAT, BUZZ_PER_AWARD = 0.5, 0.2   # ムシュランの発表で増える量
VIRAL = dict(chance=0.06, gain=1.2)       # たまに SNS でバズる（SNS の重みが大きいステージほど効く）
START_REGULARS = 0.3        # 常連（0〜REGULARS_MAX）。満足した客の割合に近づいていく
REGULARS_MAX = 1.5
REGULARS_RATE = 0.15        # 毎月、目標にこの割合だけ近づく
SNOW = dict(arrival=0.15)   # 大雪の月の来店の倍率

# --- 客層の方針とマナー（M10）---------------------------------------------
POLICIES = ("beginner", "normal", "hardcore")   # ビギナー歓迎 / ふつう / ガチ勢向け
START_POLICY = 1
POLICY_SKILLS = ((55, 35, 10), (30, 50, 20), (10, 40, 50))  # 来る客の慣れ（ビギナー / ふつう / ガチ勢）の割合
POLICY_ARRIVAL = (1.2, 1.0, 0.8)                 # 来店の倍率
POLICY_FAIR = (0.95, 1.0, 1.15)                  # サウナーが納得する料金の倍率
SKILL_MANNERS = (35, 70, 92)                     # 慣れごとのマナー（0〜100）
RULES = ("sign", "patrol", "silent", "self_loyly")  # マナー掲示 / 巡回 / 黙浴ルール / セルフロウリュ（できる）
START_RULES = {"sign": False, "patrol": False, "silent": False, "self_loyly": True}
RULE_MANNERS = {"sign": 8, "patrol": 12, "silent": 20}  # ルールで上がるマナー
START_MANNERS = 70.0
MANNERS_FOLLOW = 0.01         # 1 ティックに、店内の客のマナーの平均へ近づく割合
PATROL_CLEANING = 0.7         # 巡回すると、清掃の汚れ取りがこれだけになる
SILENT_UNHAPPY = 10           # 黙浴ルールで、ビギナーと家族連れが帰るときに足す不満
CHATTER_UNHAPPY = (60, 6)     # マナーが a 未満だと、ガチ勢がサウナを出るたびに (a − マナー) / b の不満
NO_SELF_LOYLY_UNHAPPY = 5     # セルフロウリュ禁止で、ガチ勢がロウリュサウナを出るたびに足す不満
DIRT_MANNERS = (60, 40)       # マナーが a 未満だと、汚れが (a − マナー) / b 倍ぶん多くたまる
STOVE_BREAK = (0.02, 0.2, 80)  # セルフロウリュのサウナ室 1 つが月に壊れる確率 = a + b × (c − マナー) / c
STOVE_REPAIR = dict(cost=8_000, ticks=300)  # 修理費（建てるときの大きさで）と、使えない長さ

# --- 営業時間（M11）--------------------------------------------------------
HOURS = ("22", "late", "24h")  # 〜22 時 / 〜深夜 2 時 / 24 時間
START_HOURS = 0
HOURS_WORKER = (1.0, 1.4, 1.7)      # 仕事帰りの来店の倍率
HOURS_OTHERS = (1.0, 1.05, 1.1)     # ほかの客層の来店の倍率
HOURS_WAGE = (1.0, 1.15, 1.3)       # 人件費の倍率（深夜の割増）
HOURS_APPLICANT = (1.0, 0.8, 0.6)   # 応募者が来る確率の倍率
HOURS_MORALE = (0, 3, 6)            # 毎月、やる気が下がる量
HOURS_CLEANING = (1.0, 1.0, 0.6)    # 清掃の汚れ取りの倍率（24 時間は掃除の時間がない）
NIGHT_STAY = 600                    # 24 時間営業で、休憩ラウンジを使った客が払う仮眠代
NOISE_COMPLAINT = dict(chance=0.2, cost=10_000, stages=("city",))  # 24 時間営業で近所から苦情（毎月）

# --- サウナ室のつくり込み（M12）: ストーブ ------------------------------------
# cost: 入れかえの費用（建てたときは電気が付いている）。quality: サウナの質の上乗せ
# loyly: ロウリュの効き（0 はロウリュできない）。utility: 光熱費の倍率。fuel: 毎月の燃料代（薪）
# breaks: セルフロウリュでの壊れやすさの倍率。beginner: ビギナーがこの部屋を出るときの不満
# character: 審査の「個性」の点。keeper: 世話をする人（熱波師か清掃）がいないと質が下がる
STOVES = ("electric", "gas", "wood", "stone")
STOVE = {
    "electric": dict(cost=5_000, quality=0.0, loyly=0.7, utility=1.0, fuel=0, breaks=1.0, beginner=0,
                     character=0, keeper=False),
    "gas": dict(cost=20_000, quality=0.03, loyly=0.0, utility=0.7, fuel=0, breaks=0.0, beginner=4,
                character=0, keeper=False),
    "wood": dict(cost=60_000, quality=0.08, loyly=1.2, utility=0.4, fuel=1_500, breaks=1.0, beginner=0,
                 character=3, keeper=True),
    "stone": dict(cost=120_000, quality=0.05, loyly=1.5, utility=1.3, fuel=0, breaks=2.0, beginner=0,
                  character=2, keeper=False),
}
WOOD_NO_KEEPER = 0.1  # 薪ストーブの世話をする人がいないときに下がる質

# --- ロゴとグッズ（M13）-----------------------------------------------------
LOGO_MARKS = ("flame", "hat", "snow", "tree", "wave", "moon")
LOGO_COLORS = (("gold", "ui0"), ("text", "accent0"), ("water3", "noren0"), ("lime", "tree0"),
               ("pink", "night1"), ("fire1", "line"))  # (マークの色, 地の色)。view/palette の名前
LOGO_FRAMES = ("circle", "square", "noren")
START_BRAND = {"mark": 0, "color": 0, "frame": 0, "name_a": 0, "name_b": 0}
# グッズ: cost 仕入れ値（1 個）、price 売値、lot 1 回の発注の個数
GOODS = {
    "hat": dict(cost=1_200, price=3_000, lot=20),
    "tshirt": dict(cost=1_000, price=2_500, lot=20),
    "towel": dict(cost=400, price=1_200, lot=30),
    "drink": dict(cost=100, price=400, lot=50),
}
GOODS_ORDER = ("hat", "tshirt", "towel", "drink")
STOCK_MAX = 200                     # 1 種類あたりの在庫の上限
STORAGE_PER_ITEM = 5                # 在庫 1 個あたり、毎月の保管代
GOODS_BUZZ = 0.01                   # 売れたグッズ 1 個（ドリンクを除く）で、月末に SNS の話題が増える量
GOODS_CHARACTER = (2, 2)            # 在庫のあるグッズが a 種類以上で、審査の個性 ＋b
