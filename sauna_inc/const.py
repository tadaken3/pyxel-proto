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
# 1 階は入口から ロビー → 更衣室 → 浴場 の順。更衣室だけは奥から手前まで横切り（"full"）、通り抜ける。
# 浴場の奥の列（up）は屋内、手前の列（down）は屋外（庭・テラス）。2 階はぜんぶ浴場の続きで、手前はベランダ。
# 部屋の奥行きは ROOM_D マスで決まっていて（廊下から壁まで）、幅だけ選ぶ。だからスキマができない。
# 客の座標（平面図）は 1 マス = CELL px。
ROOM_D = 3
GRID_W, GRID_H = 24, 2 * ROOM_D + 2
CELL = 10
ZONES = {"up": (0, ROOM_D), "down": (ROOM_D + 2, GRID_H)}  # 部屋を置ける行 [始め, 終わり)。上の部屋は下に、下の部屋は上に出入口
CORRIDOR_Y, CORRIDOR_H = ROOM_D * CELL, 2 * CELL

# --- Pyxel の 16 色 ----------------------------------------------------
BLACK, NAVY, PURPLE, TEAL, BROWN, DBLUE, LBLUE, WHITE = range(8)
RED, ORANGE, YELLOW, LIME, CYAN, GRAY, PINK, PEACH = range(8, 16)

# --- 時間 -------------------------------------------------------------
TICKS_PER_MONTH = 30 * FPS  # ×1 で 1 か月 30 秒
MONTHS_PER_SEASON = 3
DRAG_START = 8  # 指がこれだけ（実際の px）動いたら、タップではなく、なぞる
LONG_PRESS = 15  # 部屋をこのフレーム数（0.5 秒）おさえていたら、持ち上げて移動する
MOVE_COST_RATE = 0.1  # 部屋を動かす工事費: いまの大きさで建てたときの費用のこの割合（最低 10 万円）
MOVE_COST_MIN = 100_000
PREOPEN_PAID = ("bath",)    # 開店前でも移動に工事費がかかる部屋（地方都市の、継いだ内湯）
VIEW_COLS = 8  # はじめに画面に収める列数（入口の側から）。広い建物は指でなぞって横に動かす
ZOOMS = (1.0, 1.1, 1.2, 1.35, 1.5, 1.75, 2.0, 2.5, 3.0)  # お店の絵の拡大の段階（はじめは建物が画面に収まる最大の段階）
SPEEDS = (1, 2, 4, 0)       # 操作バーのボタンで順に切り替え。0 は停止

# --- 開業時 -----------------------------------------------------------
# --- お金の桁（実物に合わせる）-------------------------------------------
# 店の絵に出る客 1 人は、実際の客 GROUP 人のグループ。入浴料・サ飯・グッズは 1 人あたりの値段で、
# グループの人数ぶんまとめて払う（浮かぶ金額もグループの合計）。
GROUP = 200  # 参考: ある銭湯で 1 日 230〜440 人（月 8,000〜9,000 人）

START_FUNDS = 12_500_000    # 開業したときの手元の資金
START_RATING = 2.5
FLOORS = 2
START_ROOMS = (  # (種類, 階, 左端の列, 上か下か, 幅, 奥行き)。受付と更衣室はとりこわせない
    ("reception", 0, 0, "up", 4, 3), ("locker", 0, 4, "full", 2, 8),  # 入口 → 受付 → 更衣室（通り抜け）→ 浴場
    ("sauna", 0, 6, "up", 4, 3), ("water", 0, 10, "up", 2, 3), ("rest", 0, 6, "down", 3, 3),
)
START_WIDTH = 15   # 開業時の建物の幅（マス）。増築で右へ EXTEND_STEP マスずつ、ステージの幅まで広げられる
EXTEND_STEP = 2

SAVE_VERSION = 9  # 9: ステージごとの形（都心は屋上、地方都市はボイラー室、山あいは川と森。前の版のセーブは読まない）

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
START_PRICE = 1_500         # 入浴料（1 人）の仮の値。開業時はステージの相場に合わせ直す（sim/game）
START_SAUNA_TEMP = 90
START_WATER_TEMP = 16
BASE_FAIR_PRICE = 800       # 何もない店でも払える額。施設がこれを押し上げる（sim/business.py）
PREF_SAUNA = (84, 90, 96)   # 慣れごとの好みの温度
PREF_WATER = (19, 16, 11)
COLD_OK_SKILL = 2             # この慣れ（ガチ勢）からは、好みより冷たい水風呂でも質が下がらない（1 けたにも入る）
WASH_DIRT = 0.6              # 洗い場で体を洗ったお客さんが店を汚す割合
SINGLE_TEMP = 9               # シングル水風呂の温度（いつもこれ）
PREF_SINGLE = (20, 14, 9)     # シングル水風呂を好む温度（ガチ勢はこれが目当て）
# 評判（★）で解放される施設: これまでの最高の★がここまで上がると建てられる（下がっても解放のまま）
UNLOCK_RATING = {"open_bath": 3.0, "jet": 3.0, "soda": 3.3, "single": 3.6, "grand_bath": 4.0, "theater": 4.0, "pier": 4.0}  # 名物設備は、そのステージだけ
TEMP_SPAN_SAUNA = 25        # 好みからこれだけ外れると質が 0 になる幅
TEMP_SPAN_WATER = 12
MIN_QUALITY = 0.3

# --- ととのい度と口コミ ------------------------------------------------
TOTONOI_PER_SET = 50        # 質がすべて 1.0 のとき 1 セットで増える量
TOTONOU_AT = 60             # ととのい度がここまで来たら「ととのった」（数と吹き出し。口コミの「ととのった～！」は 100 から）
SKIP_QUALITY = 0.4          # 水風呂・外気浴に入れなかったときの質
# 動線: サウナ → 水風呂、水風呂 → 外気浴 の歩く距離（出入口から出入口まで。マス）が長いと、その水風呂・外気浴の質が下がる。
# FLOW_FREE マスまでは下がらず、FLOW_FAR マスで FLOW_MIN 倍（その先は同じ）。階をまたぐと階段まで歩くうえに FLOW_STAIRS マスぶん足す
FLOW_FREE, FLOW_FAR, FLOW_MIN = 4, 16, 0.7
FLOW_STAIRS = 3
# お風呂 → 水風呂 には効かせない（お風呂中心の店は、湯めぐりの順路が長くなるのがふつう）
FLOW_COMPLAINT = 0.85       # 質がこの倍率より下がった客は、口コミで「遠い」と言うことがある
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
    "sauner": dict(bath=0, set=1.0, lounge=12, meal=10, p_meal=0.35, p_shop=0.4, p_lounge=0.2),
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
PRICE_RANGE = (500, 5_000, 100)
SAUNA_RANGE = (70, 110, 2)  # サウナ室ごとの温度（経営メニューの「サウナ」は全室まとめて）
WATER_RANGE = (7, 20, 1)    # ふつうの人に合うのは 15～17℃。1 けたはガチ勢向け
BATH_RANGE = (38, 44, 1)
START_BATH_TEMP = 41
PREF_BATH = (40, 41, 43)    # 慣れごとの好みの湯温
TEMP_SPAN_BATH = 6
LOYLY_MINUTES = (0, 60, 30, 15)       # ロウリュの間隔（0 = なし）
START_LOYLY = 2                       # 30 分ごと
LOYLY_BONUS = (0.0, 0.10, 0.20, 0.30)  # 熱波師 Lv3 以上のときのサウナの質の上乗せ
LOYLY_COST = (0, 50_000, 100_000, 200_000)  # 月あたりのアロマ水・タオル代
LOYLY_NO_STAFF = 0.9        # 熱波師がいないロウリュサウナの質の倍率

# --- 毎月の支出 --------------------------------------------------------
MAINTENANCE_PER_LEVEL = 25_000  # 部屋 1 つ・グレード 1 つあたりの月の維持費
DEBT_MONTHS_LIMIT = 3       # 資金マイナスがこの月数つづくと倒産

# --- スタッフ ----------------------------------------------------------
STAFF_ROLES = ("aufguss", "front", "clean", "cook")  # 熱波師 / 受付 / 清掃 / 調理
STAFF_MAX_LEVEL = 5
# 応募者の特徴（人がら）。役職ごとの得意が 1〜2 つと、どの役職にもいる「まじめ」「のびしろ」
STAFF_TRAITS = {"aufguss": ("power", "show", "steady", "learner"), "front": ("quick", "smile", "steady", "learner"),
                "clean": ("thorough", "handy", "steady", "learner"), "cook": ("chef", "steady", "learner")}
TRAIT = dict(
    power=1.2,      # 熱波師・豪快: ロウリュによるサウナの質の上乗せの倍率
    show=1.5,       # 熱波師・華がある: ファンの増え方の倍率
    quick=0.9,      # 受付・てきぱき: 受付にかかる時間の倍率
    smile=0.75,     # 受付・笑顔: 接客の採点で、実力にこれだけ上乗せ（Lv ぶん）
    thorough=1.25,  # 清掃・きれい好き: 掃除の速さの倍率
    handy=0.85,     # 清掃・器用: 設備の保守費の倍率
    chef=0.1,       # 調理・料理上手: 食事の満足の上乗せ
    steady=0.5,     # まじめ: やる気の下がり方の倍率
    learner=0.5,    # のびしろ: 研修費の倍率
)
# 熱波師の応募者は名前のある人（text_ja.MASTER_NAMES と同じ順）。人ごとに特徴が決まっている
MASTER_TRAITS = ("power", "show", "show", "learner", "steady", "power", "show", "steady", "learner")
ROLE_NEEDS = {"cook": "restaurant"}  # その施設が建ってから募集できる役職（調理は食事処）
STAFF_FACES = 8             # 受付・清掃・調理の応募者の名前と顔の数（text_ja.STAFF_NAMES と同じ数）
CANDIDATES_MAX = 2          # 1 つの役職に同時に来る応募者の数
CANDIDATE_SECOND = 0.6      # 応募が来た月に、2 人目も来る確率
WAGE_LEVEL_STEP = 200       # レベルが 1 つ上がると、希望の時給がこれだけ上がる（Lv1 はステージの時給）
WAGE_STEP = 50              # 時給を変えるきざみ
TRAIN_COST_PER_LEVEL = 100_000
DAYS_PER_MONTH = 30
NIGHT_PREMIUM = 0.25        # 深夜（22〜5 時）の割増
ROLE_CREW = 1               # 1 つの役職で、営業中に交代で入っている人数（スタッフのレベル・時給はその班の代表）
ATTENDANTS_PER_ROOM = 0.5   # 役職とは別に、部屋 1 つにつき営業中に入っている係（見回り・清掃・補充）の人数
SUPPLIES_PER_GUEST = 80     # 消耗品（タオル・アメニティ・水）の 1 人あたりの費用
MISC_RATE = 0.08            # 雑費（カード手数料・広告・保険・修繕の積み立て）は売上のこの割合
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
LOAN_UNIT = 10_000_000
LOAN_LIMIT = (20_000_000, 500_000_000)  # 借りられる上限の幅
LOAN_SALES_MONTHS = 6       # 上限 = 直近の月平均売上 × これ × ★評価/3
LOAN_INTEREST = 0.01        # 月利
LOAN_REPAY = (0.05, 1_000_000)  # 毎月の返済 = 残高 × a（最低 b）
# まちかど金融（高利）: 銀行がもう貸さないときだけ借りられる。審査なし・すぐ・上限あり、利息が重い
SHARK = dict(unit=1_000_000, limit=10_000_000, interest=0.02, repay=0.10)

COMMENTS_KEPT = 6

# --- 2 階 -------------------------------------------------------------
SECOND_FLOOR_COST = 50_000_000

# --- ランキング（季節末に更新）------------------------------------------
START_RANK = 100
RIVAL_TOP, RIVAL_BOTTOM = 87.0, 20.0  # 1 位と 99 位のライバルの点
RANK_WEIGHTS = (50, 30, 20)   # ★評価 / 来店数 / ★4 以上の割合
RANK_VOLUME = 130             # 1 季節にこれだけ客をさばくと来店数が満点

# --- イベント ----------------------------------------------------------
EVENT_TICKS = TICKS_PER_MONTH
# 部屋のこだわり（部屋ごと）: 選び方 → 選べるもの（最初が標準）
#   cost: 変える費用（wood・depth・chair は広さに比例）/ quality: 部屋の質 / character: 革新の点 / fun: 楽しさ（0〜1）
#   like / dislike: 喜ぶ・嫌がる客（"skill0" ビギナー・"skill2" ガチ勢・客層名）と、満足・不満の量
#   stages: そのステージでだけ選べる
STYLES = {
    "wood": {"sugi": dict(cost=0),
             "hinoki": dict(cost=2_500_000, quality=0.04),
             "kelo": dict(cost=6_000_000, quality=0.08, character=2)},
    "sound": {"silent": dict(cost=0, like=("skill2",), gain=4),
              "tv": dict(cost=300_000, fun=0.3, like=("skill0", "family", "worker"), gain=5,
                         dislike=("skill2",), pain=6),
              "bgm": dict(cost=100_000, fun=0.2, like=("bather", "family"), gain=2)},
    "light": {"normal": dict(cost=0),
              "dim": dict(cost=200_000, like=("skill1", "skill2"), gain=3, character=1),
              "window": dict(cost=800_000, like=("family", "bather"), gain=3, fun=0.2)},
    "aroma": {"none": dict(cost=0),
              "birch": dict(cost=200_000, fun=0.4, like=("sauner",), gain=2, character=1),
              "mint": dict(cost=200_000, fun=0.3, like=("skill0", "family"), gain=2)},
    # ロウリュの流儀（熱波師がいるときだけ。level: 熱波師のレベルがこれ以上で選べる）
    "ladle": {"normal": dict(cost=0),
              "light": dict(cost=0, level=1, like=("skill0", "family"), gain=3),
              "heavy": dict(cost=100_000, level=1, quality=0.06, like=("skill2",), gain=4,
                            dislike=("skill0",), pain=4)},
    "move": {"towel": dict(cost=0, fun=0.2),
             "calm": dict(cost=0, level=1, like=("skill2", "skill1"), gain=3),
             "fan": dict(cost=300_000, level=2, fun=0.5, like=("sauner",), gain=3, character=1),
             "show": dict(cost=800_000, level=3, fun=0.8, like=("skill0", "family", "bather"), gain=4,
                          dislike=("skill2",), pain=3, character=2)},
    # 水風呂
    "depth": {"normal": dict(cost=0),
              "deep": dict(cost=2_500_000, quality=0.05, like=("skill2",), gain=3),
              "shallow": dict(cost=500_000, like=("skill0", "family"), gain=3)},
    "source": {"tap": dict(cost=0),
               "well": dict(cost=3_000_000, quality=0.05, character=1)},
    "flow": {"still": dict(cost=0),
             "kakenagashi": dict(cost=2_000_000, quality=0.04, character=1, like=("sauner",), gain=2)},
    # 外気浴
    "chair": {"totonoi": dict(cost=0),
              "infinity": dict(cost=2_500_000, quality=0.06, like=("sauner",), gain=3),
              "lounger": dict(cost=600_000, like=("family", "bather"), gain=3)},
    "view": {"none": dict(cost=0),
             "garden": dict(cost=2_000_000, quality=0.03, character=1),
             "night": dict(cost=800_000, fun=0.3, like=("worker", "skill1"), gain=3, character=1, stages=("tokyo",)),
             "forest": dict(cost=800_000, quality=0.05, character=1, stages=("mountain",))},
}
STYLE_SETS = {  # 部屋の種類 → こだわれる選び方
    "sauna": ("wood", "sound", "light", "aroma"), "loyly": ("wood", "sound", "light", "aroma", "ladle", "move"),
    "water": ("depth", "source", "flow"), "single": ("depth", "source", "flow"),
    "rest": ("chair", "view"), "indoor_rest": ("chair",),
}
STYLE_PARTS = tuple(STYLES)
STYLE_ROOMS = tuple(STYLE_SETS)
STYLE_AREA = ("wood", "depth", "chair")  # 広さに比例する費用
STYLE_CHARACTER_MAX = 4  # こだわりで上がる「革新」の上限（革新は合計にそのまま足されるので、全部のせで強くなりすぎない）
# 見た目のこだわり ----------------------------------------------------------
# 内装のテーマ: 壁・廊下・床・のれんの色。cost は工事費の基本 + 列あたり。合う店（match）だと場 +3・革新 +1、合わなくても場 +1
THEMES = {
    "standard": dict(cost=0, per_col=0),
    "wa": dict(cost=2_000_000, per_col=150_000),          # 和モダン: 墨色の壁とヒノキ。ヒノキ・坪庭の店に合う
    "nordic": dict(cost=2_000_000, per_col=150_000),      # 北欧: 白い壁と白木。ケロ材・白樺の香りの店に合う
    "retro": dict(cost=1_500_000, per_col=100_000),       # 昭和レトロ: 緑のタイルと赤いのれん。内湯のある店に合う
    "industrial": dict(cost=2_500_000, per_col=150_000),  # インダストリアル: コンクリートと鉄。東京・BGM の店に合う
    "cabin": dict(cost=1_500_000, per_col=100_000),       # 森の小屋: 丸太の壁。山あい・テントサウナの店に合う
}
THEME_POINTS = dict(match=3.0, plain=1.0, character=1)
# 外観（入口の壁）: match のステージだと 場 +2・来店 ×arrival。ほかのステージでも場 +1
FACADES = {
    "standard": dict(cost=0, stages=()),
    "sento": dict(cost=3_000_000, stages=("city",)),            # 銭湯の破風
    "glass": dict(cost=4_000_000, stages=("tokyo",)),           # ガラス張り
    "lattice": dict(cost=2_500_000, stages=("mountain", "city")),  # 木の格子
    "neon": dict(cost=2_000_000, stages=("tokyo",)),            # ネオン看板
}
FACADE_POINTS = dict(match=2.0, plain=1.0, arrival=1.04)
# 飾り: 1 列（奥行きいっぱい）に置く。1 つ place 点、合わせて DECOR_MAX まで
DECOR = {
    "milk": dict(cost=180_000, place=0.6),  # 先頭が、目標「飾りを置こう」ですすめるもの（牛乳の自販機）
    "fan": dict(cost=70_000, place=0.4),
    "bench": dict(cost=100_000, place=0.5), "plant": dict(cost=80_000, place=0.5),
    "scale": dict(cost=90_000, place=0.5),
    "massage": dict(cost=250_000, place=0.6), "vihta": dict(cost=80_000, place=0.5),
    "hats": dict(cost=100_000, place=0.5, zone="bath"),  # ハットかけ: 浴場の中（更衣室より奥）にだけ置ける
    "lantern": dict(cost=120_000, place=0.6), "jar": dict(cost=150_000, place=0.6),
    "nobori": dict(cost=60_000, place=0.4),
}
DECOR_ORDER = tuple(DECOR)
# サイン色紙: 買えない。インフルエンサーを招く・テレビの取材を受ける・審査員にハットをすすめられる、でもらえて受付にならぶ
SHIKISHI_GUESTS = {"influencer": "influencer", "tv_crew": "tv"}  # 出来事（受ける・招くを選んだとき）→ 色紙のキー
SHIKISHI_PLACE = 0.1  # 1 枚ごとの雰囲気
DECOR_MAX = 4.0

# 熱波師のファン（指名客）: 毎月 gain × 盛り上がり × (1 + 技の楽しさ) 人ふえ、decay の割合へる。
# 100 人で来店 +per、上限 max。star 人をこえると「名物熱波師」（審査の革新 +2）。熱波師がやめるとファンもいなくなる
FANS = dict(gain=60, decay=0.15, per=0.01, max=0.12, star=300, cap=2000)
FANS_MILESTONES = (100, 300, 1000)

# 小物（備品）: その部屋の種類を建てていると買える。1 つ買えば、同じ種類の部屋ぜんぶに効く
#   quality: その部屋の質 / hosp・fun・place: 審査の観点に点（20 点満点）/ meal: 料理の質
ITEMS = {
    "flowers": dict(rooms=("reception",), cost=80_000, place=1.0, color="plant1"),
    "dryer": dict(rooms=("locker",), cost=80_000, hosp=1.0, color="metal2"),
    "shampoo": dict(rooms=("wash",), cost=60_000, hosp=0.5, quality=0.03, color="towel3"),
    "amenity": dict(rooms=("locker",), cost=60_000, hosp=1.0, color="towel2"),
    "mat": dict(rooms=("sauna", "loyly", "tent", "steam", "salt"), cost=100_000, quality=0.03, color="towel1"),
    "timer": dict(rooms=("sauna", "loyly", "tent"), cost=50_000, fun=1.0, color="red"),
    "pail": dict(rooms=("water", "single"), cost=50_000, quality=0.03, color="cedar3"),
    "server": dict(rooms=("rest", "indoor_rest"), cost=120_000, quality=0.03, hosp=0.5, color="water2"),
    "awning": dict(rooms=("rest",), cost=200_000, quality=0.05, color="noren1"),
    "hinoki": dict(rooms=("bath", "open_bath", "soda", "jet"), cost=80_000, quality=0.03, color="cedar4"),
    "manga": dict(rooms=("lounge",), cost=150_000, fun=1.0, color="towel4"),
    "drink": dict(rooms=("restaurant",), cost=100_000, meal=0.05, color="bottle0"),
}
ITEMS_ORDER = tuple(ITEMS)

# --- サ飯（通常メニューとは別の、この店だけの名物。調理スタッフが育つと開発できる。sim/sameshi.py）---
SAMESHI_MAINS = ("curry", "ramen", "teishoku", "don")     # 主役: カレー / ラーメン / 定食 / 丼
SAMESHI_TASTES = ("spicy", "salty", "light", "rich")      # 味の方向: 辛い / しょっぱい / さっぱり / こってり
SAMESHI_EXTRAS = ("none", "large", "cold", "local")       # ひと工夫: なし / 大盛り / 冷やし / 地元の食材
SAMESHI = dict(
    level=2, extra_level=3, second_level=5,   # 調理のレベル: 1 品目を開発 / ひと工夫 / 2 品目
    cost=500_000,                             # 開発費（作り直しも同じ。売れた数は 0 からやり直し）
    order=(0.1, 0.8),                         # 食事に来た客がサ飯を頼む確率 = a + b × 相性
    draw=0.3,                                 # 相性のよい客層が食事処に寄る確率の上乗せ（× 相性 × 段階）
    weak=0.5,                                 # 調理スタッフがいない・レベルが足りないとき（味が落ちる）の倍率
    stages=(0, 8_000, 30_000, 80_000),        # 売れた数（人）: 新作 / 名物 / 看板 / 伝説
    premium=(300, 500, 700, 1_000),           # 通常メニューに上乗せする値段（段階ごと）
    gain=(0.3, 0.4, 0.5, 0.7),                # 満足の上乗せ（× 相性。段階ごと）
    seen_min=1_000,                           # 頼まれやすさを画面に出すのに要る、すすめた数（人）
    judge=0.25,                               # 審査の「サ飯」の質の上乗せ（伝説・相性 1 のとき）
)
# 客層ごとの好み（0〜1）。相性 = (主役 + 味) / 2 + ひと工夫
SAMESHI_LIKES = {
    "sauner": dict(curry=0.8, ramen=0.7, teishoku=0.5, don=0.6, spicy=0.7, salty=1.0, light=0.4, rich=0.5),
    "bather": dict(curry=0.4, ramen=0.5, teishoku=1.0, don=0.7, spicy=0.3, salty=0.6, light=1.0, rich=0.4),
    "family": dict(curry=1.0, ramen=0.6, teishoku=0.7, don=0.5, spicy=0.1, salty=0.5, light=0.7, rich=1.0),
    "worker": dict(curry=0.6, ramen=1.0, teishoku=0.5, don=0.9, spicy=1.0, salty=0.7, light=0.3, rich=0.8),
}
SAMESHI_EXTRA_LIKES = {  # ひと工夫が効く客層（相性に足す）
    "none": {}, "large": dict(worker=0.15, sauner=0.1), "cold": dict(sauner=0.15, bather=0.1),
    "local": dict(bather=0.15, family=0.1),
}
SAMESHI_NAME_MAX = 10

# 宣伝（宣伝メニュー）: 費用はステージの相場（STAGES の price）をかける。months: 効く月数（そのあいだは同じ宣伝を出せない）
ADS = {
    "flyer": dict(cost=300_000, months=1, boost={"walk": 1.6}),                    # チラシ配り: 通りすがり
    "magazine": dict(cost=800_000, months=2, boost={"word": 1.35, "regular": 1.2}),  # 地域情報誌: 口コミと常連
    "sns": dict(cost=500_000, months=1, buzz=0.8),                                  # SNS 広告: 話題がすぐ上がる
    "jobs": dict(cost=300_000, months=1, staff=(0, 3, 2)),                          # 求人広告: すぐ全役職に応募（腕の良い人が来やすい）
    # テレビ CM: 貯まったお金の使い道。全国に流れて、新規の経路がぜんぶ上がる。flat: 費用はステージの相場をかけない
    "tv_cm": dict(cost=100_000_000, months=3, boost={"walk": 1.5, "word": 1.5}, buzz=2.0, flat=True),
}
TV_CM_SEEN_BUZZ = 0.1   # テレビ CM が、サウナ室のテレビ（こだわりの「テレビ」）に映った月に増える SNS の話題
TV_CM_YEAR = 12  # テレビ CM をこの月数つづけて流すと、実績「国民的サウナ」（3 か月ごとに打ち直す）
ADS_ORDER = ("flyer", "magazine", "sns", "jobs", "tv_cm")
AUFGUSS_EVENT = dict(cost=1_000_000, arrival=1.5, quality=0.15, cooldown=3)  # 熱波師イベント
COLD_WAVE = dict(chance=0.3, arrival=1.3)          # 寒波（冬だけ）
TV_SHOW = dict(chance=0.15, arrival=1.6, rating=4.0)  # TV 取材（★4.0 以上）
BREAKDOWN = dict(chance=0.04, share=0.02, low=300_000, high=3_000_000)  # 設備故障の修理費

GOAL_CHECK_TICKS = 30
AUTOSAVE_FRAMES = 10 * FPS  # 月末のほかに、この間隔でもセーブする（アプリが急に閉じられても失うのは数秒）

# --- ムシュラン（M9: 5 年の期限と年 1 回の審査）---------------------------
ENDING_POPULAR_GUESTS = 410_000  # 5 年の来客がこれ以上なら、選出されなくても「街でいちばんの人気店」で終わる
DEADLINE_YEARS = 5              # この年数の審査が終わるとエンディング（そのあとも続けられる）
INSPECTOR_VISITS = 5            # 発表から次の発表までに覆面調査員が来る回数（審査員 5 人が 1 回ずつ）
INSPECTOR_MARGIN = 2            # 発表の前のこの月数は、調査員が来ない
JUDGING_MONTH = 7               # 発表の月（開業からの月 % 12。0 = 4 月なので 7 = 11 月「ととのいの日」）
NATION_FACILITIES = 12_000      # 全国のサウナ施設の数（全国順位の母数）
SELECT_COUNT = 11               # 毎年「今行くべき施設」に選ばれる数
NATION_RANK_LOW = 22            # 全国順位の曲線: 100 点で 1 位、80 点で約 11 位、この点以下で最下位（そのあいだは指数）
INSPECTOR_SETS = 2              # 調査員が回るセット数
JUDGE_PATIENCE = 10             # 審査員はふつうの客のこれだけ倍、行列に並ぶ（待たされた不満は「場」の点に出る）
ASPECT_MAX = 20                 # 熱 / 冷 / 休 / 場 / 個性 それぞれの満点（合計 100）
ASPECT_RANGE = dict(heat=(0.5, 1.2), cold=(0.4, 1.0), rest=(0.6, 0.9),   # (この質で 0 点, この質で満点)
                    bath=(0.5, 1.0), food=(0.4, 1.2))
BATH_VARIETY_FULL = 3           # 湯の審査員: お風呂がこの種類あれば、種類の点は満点
HOSP_WAIT = 600                 # 接客: 行列でこれだけ待つと「待たされなさ」が 0
HOSP_STAFF, HOSP_CALM = 0.5, 0.5  # 接客の配分: スタッフ（受付の腕・みんなのやる気）/ 待たされなさ
FUN_LOUNGE = 0.4                # 楽しさ: 休憩処（マンガ・テレビ）でくつろいだ
FUN_EVENT = 1.0                 # 楽しさ: 熱波師イベントの日に来た（ロウリュの強さは LOYLY_BONUS の割合）
COMMENT_LOW, COMMENT_HIGH = 8, 15  # 講評: 観点がこれ未満なら注文、これ以上ならほめる
PLACE_DIRT, PLACE_UNHAPPY, PLACE_MANNERS = 0.35, 0.35, 0.3  # 「場」の配分: 清潔さ / 待たされなさ / マナー
HAT_SCORES = (70, 82, 92)       # 合計がこれ以上でハット 1 / 2 / 3 個
AWARD_ASPECT = 17               # 部門賞（熱・冷・場）に必要な観点の点
BIB_RATIO, BIB_TOTAL = 0.9, 50  # ビブ・ロウリュ: 入浴料が「サウナーが納得する額」のこの割合以下で、合計がこれ以上
ROOKIE_YEARS, ROOKIE_TOTAL = 1, 55  # 新人賞: 1 回目の発表（この回まで）で、合計がこれ以上
FAME_PER_HAT, FAME_PER_AWARD = 0.08, 0.03  # 受賞の翌年 1 年間の来店の上乗せ
FAME_SELECTED = 0.10                        # 「今行くべき 11 施設」に選ばれた翌年 1 年間の来店の上乗せ

# --- 集客の経路（ステージごとに重みがちがう: sim/location.STAGES の channels）------------
START_BUZZ = 1.0            # SNS の話題（0〜BUZZ_MAX）。何もしないと毎月冷める
BUZZ_MAX = 3.0
BUZZ_DECAY = 0.8            # 毎月、話題がこれだけ残る
BUZZ_PHOTO = {"open_bath": 0.06, "rest": 0.04, "soda": 0.03, "loyly": 0.03, "tent": 0.05, "single": 0.03, "salt": 0.03,
              "grand_bath": 0.10, "theater": 0.10, "pier": 0.10}  # 映える部屋 1 つで毎月増える量
BUZZ_EVENT = {"aufguss": 0.6, "tv": 1.0}  # イベントが始まると増える量
BUZZ_PER_HAT, BUZZ_PER_AWARD = 0.5, 0.2   # ムシュランの発表で増える量
VIRAL = dict(chance=0.06, gain=1.2)       # たまに SNS でバズる（SNS の重みが大きいステージほど効く）
START_REGULARS = 0.0        # 常連（0〜REGULARS_MAX）。はじめは 0（みんな新規）。また来たいと思った客（RETURN_STARS）の割合 × 上限に近づいていく
REGULARS_MAX = 1.5
REGULARS_RATE = 0.15        # 毎月、目標にこの割合だけ近づく
RETURN_STARS_BEGINNER = 3   # ビギナーの新規は、★3 でもまた来たいと思う（はじめてのサウナが悪くなければ通う）
RETURN_STARS = dict(new=4, repeat=3)  # また来たいと思う★の数。新規は★4 から、リピーターは★3 でも続けて来る（7-132）
SNOW = dict(arrival=0.15)   # 大雪の月の来店の倍率

# --- 客層の方針とマナー（M10）---------------------------------------------
# 客層のかたむき（7-131）: 店の中身で決まる。-1（ビギナー寄り）〜 0（ふつう）〜 +1（ガチ勢寄り）。
# 下の 3 つは (ビギナー寄り, ふつう, ガチ勢寄り) の値で、かたむきに合わせてあいだを取る
POLICY_SKILLS = ((55, 35, 10), (30, 50, 20), (10, 40, 50))  # 来る客の慣れ（ビギナー / ふつう / ガチ勢）の割合
POLICY_ARRIVAL = (1.2, 1.0, 0.8)                 # 来店の倍率
POLICY_FAIR = (0.95, 1.0, 1.15)                  # サウナーが納得する料金の倍率
POLICY_ADS = (1.3, 1.0, 1.0)                     # 宣伝の効き目の倍率（入りやすい店は、宣伝で来た人がそのまま入る）
# かたむきを作るもの。heat・cold は (基準の温度, この幅で満点, 重み)。ほかは重み（マイナスはビギナー寄り）
# mild: スチーム・塩サウナ 1 種類ごと（ビギナーが入りやすい）
LEAN = dict(heat=(90, 10, 0.35), cold=(16, 4, 0.30), icy=(12, 4, 0.15), stove=0.10, loyly=0.15, fans=0.10, silent=0.10,
            baths=-0.10, baths_max=3, restaurant=-0.10, lounge=-0.10, mild=-0.10)
LEAN_NAME = 0.10   # これをこえたら「ガチ勢寄り」「ビギナー寄り」と呼び、客層が変わりはじめる（ここまでは「ふつう」。ぬるめの店でも届く幅にしてある）
SKILL_MANNERS = (35, 70, 92)                     # 慣れごとのマナー（0〜100）
RULES = ("sign", "patrol", "silent", "self_loyly")  # マナー掲示 / 巡回 / 黙浴ルール / セルフロウリュ（できる）
START_RULES = {"sign": False, "patrol": False, "silent": False, "self_loyly": True}
RULE_MANNERS = {"sign": 8, "patrol": 12, "silent": 20}  # ルールで上がるマナー
START_MANNERS = 70.0
MANNERS_FOLLOW = 0.01         # 1 ティックに、店内の客のマナーの平均へ近づく割合
SIGN_PLACE = 2.0              # マナー掲示をしていると、審査の「場」がこれだけ下がる（貼り紙は雰囲気をこわす）
PATROL_CLEANING = 0.7         # 巡回すると、清掃の汚れ取りがこれだけになる
SILENT_UNHAPPY = 10           # 黙浴ルールで、ビギナーと家族連れが帰るときに足す不満
CHATTER_UNHAPPY = (60, 6)     # マナーが a 未満だと、ガチ勢がサウナを出るたびに (a − マナー) / b の不満
NO_SELF_LOYLY_UNHAPPY = 5     # セルフロウリュ禁止で、ガチ勢がロウリュサウナを出るたびに足す不満
DIRT_MANNERS = (60, 40)       # マナーが a 未満だと、汚れが (a − マナー) / b 倍ぶん多くたまる
STOVE_BREAK = (0.02, 0.2, 80)  # セルフロウリュのサウナ室 1 つが月に壊れる確率 = a + b × (c − マナー) / c
STOVE_REPAIR = dict(cost=2_000_000, ticks=300)  # 修理費（建てるときの大きさで）と、使えない長さ

# --- 営業時間（M11）--------------------------------------------------------
HOURS = ("22", "late", "24h")  # 〜22 時 / 〜深夜 2 時 / 24 時間
START_HOURS = 0
HOURS_WORKER = (1.0, 1.4, 1.7)      # 仕事帰りの来店の倍率
HOURS_OTHERS = (1.0, 1.05, 1.1)     # ほかの客層の来店の倍率
HOURS_PER_DAY = (12, 16, 24)        # 1 日に店を開けている時間（どの役職も、開いている間は交代で 1 人）
NIGHT_HOURS = (0, 4, 7)             # そのうち深夜（22〜5 時）の時間
HOURS_APPLICANT = (1.0, 0.8, 0.6)   # 応募者が来る確率の倍率
HOURS_MORALE = (0, 3, 6)            # 毎月、やる気が下がる量
HOURS_CLEANING = (1.0, 1.0, 0.6)    # 清掃の汚れ取りの倍率（24 時間は掃除の時間がない）
NIGHT_STAY = 1_500                  # 24 時間営業で、休憩ラウンジを使った客が払う仮眠代（1 人）
NOISE_COMPLAINT = dict(chance=0.2, cost=500_000, stages=("city",))  # 24 時間営業で近所から苦情（毎月）

# --- サウナ室のつくり込み（M12）: ストーブ ------------------------------------
# cost: 入れかえの費用（建てたときは電気が付いている）。quality: サウナの質の上乗せ
# loyly: ロウリュの効き（0 はロウリュできない）。電気・ガス・薪の使い方は sim/economy.energy
# breaks: セルフロウリュでの壊れやすさの倍率。beginner: ビギナーがこの部屋を出るときの不満
# character: 審査の「個性」の点。keeper: 世話をする人（熱波師か清掃）がいないと質が下がる
STOVES = ("electric", "gas", "wood", "stone")  # 入れかえられるストーブ（スチーム・塩の boiler は入れかえられない）
# 自然の庭（山あいの 1 階の屋外の列）: 森の外気浴は質が上がり、川の水の水風呂はよく冷える
OUTDOOR_QUALITY = {"rest": 0.2}
ROOFTOP_QUALITY = {"rest": 0.15}  # ビルの屋上（都心の 2 階）の外気浴: 夜景と風。階段を回る遠さと引きかえ
OUTDOOR_WATER = 0.1
STOVE = {
    "electric": dict(cost=500_000, quality=0.0, loyly=0.7, breaks=1.0, beginner=0,
                     character=0, keeper=False),
    "gas": dict(cost=2_000_000, quality=0.03, loyly=0.0, breaks=0.0, beginner=4,
                character=0, keeper=False),
    "wood": dict(cost=6_000_000, quality=0.08, loyly=1.2, breaks=1.0, beginner=0,
                 character=3, keeper=True),
    "stone": dict(cost=12_000_000, quality=0.05, loyly=1.5, breaks=2.0, beginner=0,
                  character=2, keeper=False),
    # スチーム・塩サウナの蒸気ボイラー（ガスで動く。ロウリュはできず、壊れない）
    "boiler": dict(cost=0, quality=0.0, loyly=0.0, breaks=0.0, beginner=0,
                   character=0, keeper=False),
}
WOOD_NO_KEEPER = 0.1  # 薪ストーブの世話をする人がいないときに下がる質
CONVERT_RATE = 1.2    # ドライサウナ → ロウリュサウナの改修は、建設費の差の 1.2 倍（建て直すより安い）
FUN_SALT = 0.3        # 楽しさ: 塩サウナで塩をぬった
SALT_COST = 50_000    # 塩サウナ 1 室の塩代（月）
PIER_TEMP = 12           # 湖の桟橋の水温（決まっている）
FUN_PIER = 0.5           # 楽しさ: 湖に飛びこんだ
THEATER_LOYLY = 0.10     # サウナシアターのオートロウリュ: 熱波師がいなくても付く、質の上乗せ
FUN_THEATER = 0.6        # 楽しさ: サウナシアターの音と光とオートロウリュ
LANDMARK_CHARACTER = 4  # 審査の「革新」: 名物設備がある（7-187）
MILD_CHARACTER = 2    # 審査の「革新」: スチームか塩サウナがある
WARM_PICKY = 0.75               # サウナ室えらび: いちばん合う部屋のこの割合に届かない部屋には、空いていても入らない（ガチ勢はスチームに流れず、並ぶ）

# --- ロゴとグッズ（M13）-----------------------------------------------------
LOGO_MARKS = ("flame", "hat", "snow", "tree", "wave", "moon")
LOGO_COLORS = (("gold", "ui0"), ("text", "accent0"), ("water3", "noren0"), ("lime", "tree0"),
               ("pink", "night1"), ("fire1", "line"))  # (マークの色, 地の色)。view/palette の名前
LOGO_FRAMES = ("circle", "square", "noren")
START_BRAND = {"mark": 0, "color": 0, "frame": 0, "name_a": 0, "name_b": 0}
NAME_MAX = 10   # 自分で入力するお店の名前の長さ（字）。入口の看板に収まるように
# グッズ（7-128）: cost 仕入れ値（1 個）、price 売値（相場で決まっていて、変えられない）、lot ふつうの量の個数、
# storage 在庫 1 個の保管代（月。書かなければ STORAGE_PER_ITEM）
GOODS = {
    "hat": dict(cost=1_200, price=3_000, lot=500),
    "tshirt": dict(cost=1_000, price=2_500, lot=500),
    "towel": dict(cost=400, price=1_200, lot=1_000),
    # ステッカー（前はドリンク。セーブの "drink" は読むときに直す）: とても安くて、もうけはほとんど出ない。
    # たくさん出て、貼られて歩く広告になるのが役目（GOODS_BUZZ）。かさばらないので保管代も安い
    "sticker": dict(cost=150, price=200, lot=3_000, storage=2),
}
GOODS_ORDER = ("hat", "tshirt", "towel", "sticker")
GOODS_RENAMED = {"drink": "sticker"}  # 前のセーブの品の名前 → いまの名前
STOCK_MAX = 20_000        # 1 品の在庫の上限
STORAGE_PER_ITEM = 30     # 在庫 1 個の保管代（月）。品ごとに GOODS の storage で変えられる
# 仕入れる量: (名前, ふつうの量の何倍, 1 個の値段の倍率)。まとめて買うほど安いが、余れば保管代と処分で損をする
GOODS_LOTS = (("small", 0.4, 1.25), ("normal", 1.0, 1.0), ("large", 3.0, 0.8))
# 毎月の発注（7-129）: (名前, 先月売れた数の何倍をとどけるか)。在庫があっても、月のはじめにとどく
GOODS_AUTO = (("low", 0.8), ("same", 1.0), ("high", 1.2))
GOODS_SEASONAL = ("hat", "tshirt")  # 4 月に型落ちする品
GOODS_FILL_MIN = 10   # 審査の「物」: 今年度にこれだけの組が品をほしがっていれば、1 年の品切れの少なさで見る
GOODS_CLEARANCE = 0.5               # 型落ちの処分で戻る割合（仕入れ値の）
GOODS_NEW_MONTHS = 2                # 年度替わりの前のこの月数に仕入れたぶんは、来年度の新作（型落ちしない）
GOODS_SPOIL = {}                    # 月末に期限が切れる割合（ドリンクがあったころは 1 割。ステッカーは切れない）
# 品ごとに喜ぶ客（えらぶときの重み）。gachi・beginner は、慣れた人・はじめての人にかける倍率
GOODS_LIKES = {
    "hat": dict(sauner=1.5, other=0.2, gachi=2.0),
    "tshirt": dict(family=2.0, other=0.8, beginner=1.5),
    "towel": dict(bather=2.5, other=1.0),
    "sticker": dict(other=2.0),  # だれでも気軽に買う
}
# グッズの売れ行き（売店に寄った客が買う確率）: 基本 ＋ ★ ＋ SNS の話題 ＋ 熱波師のファン。人気が出るほどよく売れる
# サウナーは売店にもよく寄る（CUSTOMER の p_shop）
GOODS_APPEAL = dict(base=0.35, rating=0.25, buzz=0.2, fans=0.2, rating_from=2.5, rating_span=2.0, fans_full=300,
                    sauner=0.2, gachi=0.35)  # サウナーはよく買う（ガチ勢はさらに）
GOODS_HISTORY = 12  # グッズの売れた数を残す月数（売れ行きのグラフ）
GOODS_OWNERS = dict(full=4_000, max=0.4)  # 売れた数がたまると、店のグッズを身につけて来る客がふえる（見た目だけ）
GOODS_BUZZ = 0.0001                 # 売れたグッズ 1 個で、月末に SNS の話題が増える量（ステッカーも、貼られて歩く広告になる）
GOODS_CHARACTER = (2, 2)            # 棚にならべたグッズが a 種類以上で、審査の個性 ＋b

# --- 電気・ガス・水道（光熱費を使用量 × 単価で出す）------------------------------
# 電気は「契約 kW × 基本料金」＋「使った kWh × 単価」。設備を大きくすると、使わなくても基本料金が上がる。
ELECTRIC = dict(base_per_kw=1_800, per_kwh=31)   # 円（業務用の目安）
GAS = dict(base=25_000, per_m3=180, kwh_per_m3=11)  # 都市ガス 1 ㎥ ≒ 11 kWh
WATER_PER_GUEST = 120 * 0.5   # 水道: 客 1 人 120 L（シャワーなど）× 上下水道 0.5 円/L
SAUNA_KW_PER_CELL = 1.5       # サウナのヒーター（1 マスあたり）。温度が高いほど長く動く
CHILLER_KW_PER_CELL = 0.6     # 水風呂のチラー（1 マスあたり）。冷たいほど長く動く
LIGHT_KW_PER_CELL = 0.15      # 照明・空調（温めも冷やしもしない部屋の 1 マスあたり）
BASE_KW = 5.0                 # 建物の共用部（廊下・受付まわり・ポンプ）
BATH_M3_PER_CELL = 0.2        # お風呂の湯を沸かすガス（1 マス・1 時間あたり、41℃のとき 1.3 倍）
WOOD_FUEL_PER_CELL = 25_000   # 薪ストーブの薪代（サウナ室 1 マスあたり、月）
MAINTENANCE_PER_CELL = 3_000  # 設備の保守（部屋の 1 マスあたり、月）

# --- 修繕（部屋は使うほど、年月がたつほど傷む）------------------------------------
WEAR_PER_MONTH = 1.0          # 毎月の傷み（%）
WEAR_PER_USE = 0.04           # 客（の絵）1 組が使うごとの傷み（%）
WEAR_QUALITY = 0.002          # 傷み 1% あたりに下がる質（100% で −0.2）
WEAR_BREAK = (60, 400)        # 傷みが a% を超えると、月に (傷み − a) / b の確率で故障する
WEAR_REPAIR_COST = 0.05       # 故障の修理代（建てたときの費用に対する割合）
REPAIR_RATE = 0.12            # 修繕（傷みを 0 に戻す）の費用（建てたときの費用に対する割合）
REPAIR_TICKS = 300            # 故障して使えない長さ

# お問い合わせ（経営 → その他）: LINE 公式アカウントの友だち追加のアドレス（https://lin.ee/… の形）。
# 空のあいだは、ボタンを出さない
CONTACT_LINE_URL = "https://lin.ee/5MsSO1C"   # the-sauna.app の Contact と同じ
