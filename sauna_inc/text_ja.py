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
