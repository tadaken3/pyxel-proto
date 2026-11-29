"""表示文言。あとで英語を足せるよう 1 か所に集める。"""

SEASONS = ("春", "夏", "秋", "冬")

# 施設: (名前, 操作バーに出す一言, 増設の名前)
FACILITIES = {
    "reception": ("受付", "入浴料をうけとる", "券売機"),
    "sauna": ("サウナ室", "あたためる", "ベンチ追加"),
    "loyly": ("ロウリュサウナ", "熱波でととのう", "ベンチ追加"),
    "water": ("水風呂", "ひやす", "水風呂拡張"),
    "rest": ("外気浴", "やすませる", "イス ×3"),
    "bath": ("内湯", "お風呂の基本", "湯船拡張"),
    "open_bath": ("露天風呂", "風呂好きに人気", "湯船拡張"),
    "soda": ("炭酸泉", "ぬるめで長湯", "湯船拡張"),
    "jet": ("ジェットバス", "家族に人気", "湯船拡張"),
    "lounge": ("休憩ラウンジ", "不満をいやす", "ソファ追加"),
    "restaurant": ("サ飯レストラン", "食事でかせぐ", "席を追加"),
    "shop": ("売店", "おみやげでかせぐ", "品ぞろえ"),
}
EMPTY_LOT = ("空き区画", "建てるものをえらぶ")

BUSINESS = {
    "hut": "サウナ小屋",
    "sauna_spec": "サウナ専門施設",
    "sento": "銭湯",
    "onyoku": "温浴施設",
    "super": "スーパー銭湯",
}

HUD_YEAR = "{year}年目 {season}"
HUD_FUNDS = "資金 ¥{funds:,}"
HUD_GUESTS = "客{guests}"
HUD_RATING = "★{rating:.1f}"

BTN_MANAGE = "経営"
BTN_EVENT = "イベント"
BTN_PAUSED = "停止"

POP_PAY = "+¥{amount:,}"
POP_TOTONOU = "ととのった！"

MSG_NOT_YET = "まだ使えません"
MSG_NO_FUNDS = "資金がたりません"
MSG_BUILT = "{name}を建てた！"
MSG_UPGRADED = "{name}を増設した！"
MSG_DEMOLISHED = "とりこわした"
MSG_BUSINESS = "業態が{name}に！"
MSG_CANNOT_DEMOLISH = "受付はこわせません"

CARD_PRICE = "¥{cost:,}"
CARD_CAPACITY = "定員{n}"
CARD_LEVEL = "Lv{level} 定員{n}"
CARD_CONFIRM = "もう一度タップ"
CARD_MAX = "これ以上なし"
CARD_DEMOLISH = "とりこわす"
CARD_NO_REFUND = "返金なし"

# --- 経営メニュー -------------------------------------------------------
MENU_TITLE = "経営メニュー"
TABS = ("せってい", "損益", "スタッフ", "銀行")
TAB_CLOSE = "とじる"

SETTINGS = (  # (設定の名前, 表示名)
    ("price", "入浴料"),
    ("sauna_temp", "サウナ"),
    ("water_temp", "水風呂"),
    ("bath_temp", "お風呂"),
    ("loyly", "ロウリュ"),
)
FMT_PRICE = "¥{v:,}"
FMT_TEMP = "{v}℃"
FMT_LOYLY = "{v}分ごと"
LOYLY_OFF = "なし"
FAIR_HINT = "目安{v:,}"
REVIEW_LABEL = "口コミ"
REVIEW_NONE = "まだ口コミがありません"
COMPLAINT_LABEL = "多い不満: {text}"
COMPLAINT_NONE = "多い不満: とくになし"

COMMENTS = {
    "totonou": "ととのった〜！", "loyly": "熱波がすごい！", "water_cold": "水風呂がキンキン！",
    "sauna_hot": "サウナがちょうどいい", "baths": "湯めぐりが楽しい", "meal": "サ飯がうまい…",
    "lounge": "ラウンジでのんびり", "good": "いい店だった",
    "crowded": "混みすぎ…", "pricey": "ちょっと高い", "dirty": "そうじが気になる",
    "sauna_cool": "サウナがぬるい", "sauna_too_hot": "サウナが熱すぎる",
    "water_warm": "水風呂がぬるい", "water_too_cold": "水風呂がつめたすぎ",
    "few_baths": "お風呂が少ない", "nothing_to_do": "食事や休憩がほしい", "so_so": "ふつうかな",
}

PL_TITLE = "先月の損益"
PL_NONE = "月末に最初の決算が出ます"
PL_SALES = (("bath", "入浴料"), ("meal", "食事"), ("shop", "売店"))
PL_COSTS = (("wages", "人件費"), ("utility", "光熱費"), ("rent", "家賃・維持"), ("repay", "返済"))
PL_PROFIT = "利益"
PL_THIS_MONTH = "今月 ¥{v:,}"

ROLES = {"aufguss": "熱波師", "front": "受付", "clean": "清掃", "cook": "調理"}
STAFF_LEVEL = "Lv{level}"
STAFF_MORALE = "やる気"
STAFF_ASK = "希望{v}"
STAFF_VACANT = "（空き）"
STAFF_CANDIDATE = "応募 Lv{level} 希望¥{ask:,}"
BTN_HIRE = "やとう"
BTN_TRAIN = "研修"
BTN_TRAIN_MAX = "最高"
BTN_FIRE = "解雇"
BTN_AGAIN = "もう一度"
MSG_QUIT = "{role}がやめてしまった…"
MSG_LOW_MORALE = "{role}のやる気が低い"

BANK_LOAN = "借入残高"
BANK_LIMIT = "借りられる上限"
BANK_MONTHLY = "毎月の返済"
BANK_NOTE_1 = "利息は月1%。残高の5%ずつ返します。"
BANK_NOTE_2 = "資金マイナスが3か月つづくと倒産。"
BANK_DEBT = "いま{n}か月め！"
BTN_BORROW = "かりる +¥50,000"
BTN_REPAY = "かえす -¥50,000"
MSG_LOAN_LIMIT = "上限までかりています"
MSG_NO_LOAN = "かえせません"

# --- 客フォーカス -------------------------------------------------------
CUSTOMER_TYPES = {"sauner": "サウナー", "bather": "風呂好き", "family": "ファミリー", "worker": "仕事帰り"}
SKILLS = ("ビギナー", "ふつう", "ガチ勢")
STEP_NAMES = {"warm": "サウナ"}  # ほかは施設の名前をそのまま使う
FOCUS_NOW = "いま: {now}"
FOCUS_NEXT = "つぎ: {next}"
FOCUS_LEAVING = "帰るところ"
FOCUS_END = "帰る"
FOCUS_TOTONOI = "ととのい度"
FOCUS_SATISFACTION = "満足度"
FOCUS_UNHAPPY = "不満"
