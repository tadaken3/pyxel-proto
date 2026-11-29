"""表示文言。あとで英語を足せるよう 1 か所に集める。"""

SEASONS = ("春", "夏", "秋", "冬")

# 施設: (名前, 操作バーに出す一言)
FACILITIES = {
    "reception": ("受付", "入浴料をうけとる"),
    "sauna": ("サウナ室", "あたためる"),
    "water": ("水風呂", "ひやす"),
    "rest": ("外気浴", "やすませる"),
}
EMPTY_LOT = ("空き区画", "あとで建てられます")

HUD_YEAR = "{year}年目 {season}"
HUD_FUNDS = "資金 ¥{funds:,}"
HUD_GUESTS = "客{guests}"
HUD_RATING = "★{rating:.1f}"

BTN_MANAGE = "経営"
BTN_EVENT = "イベント"
BTN_PAUSED = "停止"

POP_PAY = "+¥{amount:,}"
POP_TOTONOU = "ととのった！"

MSG_HINT = "区画をタップ"
MSG_NOT_YET = "まだ使えません"
