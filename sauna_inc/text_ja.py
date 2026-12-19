"""表示文言。あとで英語を足せるよう 1 か所に集める。"""

SEASONS = ("春", "夏", "秋", "冬")


def yen_short(v):
    """カードに入る短い金額: 「1250万」「1.2億」。"""
    return yen(v).replace("万円", "万").replace("億円", "億")


def yen(v):
    """金額を読みやすく: 1 万円未満は「¥8,000」、1 億円未満は「1,250万円」「3.5万円」、それ以上は「1.2億円」。"""
    sign, a = ("-" if v < 0 else ""), abs(int(v))
    if a >= 100_000_000:
        return f"{sign}{a / 100_000_000:.1f}".rstrip("0").rstrip(".") + "億円"
    if a >= 10_000:
        man = a / 10_000
        text = f"{man:,.0f}" if man >= 100 else f"{man:.1f}".rstrip("0").rstrip(".")
        return f"{sign}{text}万円"
    return f"{sign}¥{a:,}"

def signed_short(v):
    """増減の短い金額: 「+2.5万」「-7.9万」「±0」。"""
    if not v:
        return "±0"
    return ("+" if v > 0 else "-") + yen_short(abs(v))


def running_delta(v):
    """毎月の費用の増減（カード用）: 「月+2.5万」「月-7.9万」「月±0」。"""
    return "月" + signed_short(v)


# 施設: (名前, 操作バーに出す一言, 増設の名前)
FACILITIES = {  # (名前, 操作バーに出す一言, グレードを上げるときの名前)
    "reception": ("受付", "入浴料をうけとる", "券売機"),
    "locker": ("更衣室", "着替えて浴場へ", "ロッカー新調"),
    "wash": ("洗い場", "体を洗ってから入る", "カラン増設"),
    "sauna": ("ドライサウナ", "横に広げると席がふえる", "ストーブ強化"),
    "loyly": ("ロウリュサウナ", "熱波でととのう", "ストーブ強化"),
    "tent": ("テントサウナ", "屋外だけ・薪", "テント新調"),
    "steam": ("スチームサウナ", "55℃。ビギナー向け・低温多湿", "ボイラー強化"),
    "salt": ("塩サウナ", "50℃。ビギナー向け・塩をぬる", "塩釜新調"),
    "water": ("水風呂", "ひやす", "チラー強化"),
    "single": ("シングル水風呂", "9℃。ガチ勢が来る", "チラー強化"),
    "rest": ("外気浴", "屋外でやすませる", "イス新調"),
    "indoor_rest": ("内気浴", "屋内でやすませる", "イス新調"),
    "bath": ("内湯", "お風呂の基本", "湯質改善"),
    "open_bath": ("露天風呂", "風呂好きに人気", "湯質改善"),
    "soda": ("炭酸泉", "ぬるめで長湯", "湯質改善"),
    "jet": ("ジェットバス", "家族に人気", "湯質改善"),
    "lounge": ("休憩ラウンジ", "不満をいやす", "ソファ新調"),
    "restaurant": ("食事処", "食事と名物のサ飯でかせぐ", "メニュー拡充"),
    "shop": ("売店", "おみやげでかせぐ", "品ぞろえ"),
    "grand_bath": ("ペンキ絵の大浴場", "名物設備。湯ぶねが 3 つ", ""),
    "theater": ("サウナシアター", "名物設備。オートロウリュ", ""),
    "pier": ("湖の桟橋", "名物設備。湖に飛びこむ", ""),
}
EMPTY_LOT = ("空きスペース", "建てるものをえらぶ")
CARD_EXPAND_W = "横に広げる"
CARD_EXPAND_D = "奥へ広げる"
CARD_SHRINK_W = "横をせまく"
CARD_SHRINK_MIN = "これが最小"
MSG_SHRUNK = "{name}をせまくした"
CARD_NO_ROOM = "広げられない"
CARD_BLOCK = {"max": "いちばん広い", "blocked": "となりが空いていない"}  # 広げられないわけ
CARD_CAPACITY_TO = "定員{a}→{b}"
CARD_MOVE = "場所を動かす"
CARD_MOVE_HOW = "長押しでもできる"
PLACE_W = "幅"
PLACE_SIZE = "幅{w}マス 定員{n}"
BTN_BUILD = "建てる"
BTN_BACK = "もどる"
BTN_FIT = "ぴったり"
BTN_PUT = "おく"
# 見た目のこだわり（テーマ・外観・飾り）: (名前, 説明)
THEME_NAMES = {
    "standard": ("ふつう", "いちばんシンプル"),
    "wa": ("和モダン", "ヒノキ・坪庭の店に合う"),
    "nordic": ("北欧", "ケロ材・白樺の店に合う"),
    "retro": ("昭和レトロ", "内湯のある店に合う"),
    "industrial": ("インダストリアル", "都心・BGMの店に合う"),
    "cabin": ("森の小屋", "山あい・テントに合う"),
}
FACADE_NAMES = {
    "standard": ("ふつう", "シンプルな入口"),
    "sento": ("銭湯の破風", "地方都市に合う"),
    "glass": ("ガラス張り", "都心に合う"),
    "lattice": ("木の格子", "山あい・地方都市に合う"),
    "neon": ("ネオン看板", "都心に合う"),
}
DECOR_NAMES = {
    "fan": ("扇風機", "雰囲気 +0.4"), "scale": ("体重計", "雰囲気 +0.5"),
    "milk": ("牛乳の自販機", "雰囲気 +0.6"), "massage": ("マッサージ機", "雰囲気 +0.6"),
    "vihta": ("ヴィヒタ", "雰囲気 +0.5。白樺の枝の束"),
    "plant": ("観葉植物", "雰囲気 +0.5"), "bench": ("ベンチ", "雰囲気 +0.5"),
    "lantern": ("ちょうちん", "雰囲気 +0.6。夜に灯る"), "jar": ("水がめ", "雰囲気 +0.6"),
    "hats": ("ハットかけ", "雰囲気 +0.5。浴場に置く"), "nobori": ("のぼり", "雰囲気 +0.4"),
}
LOOK_LABEL = {"theme": "内装", "facade": "外観"}
LOOK_CHANGE = "かえる"
LOOK_NOW = "いまの"
LOOK_MATCH = "店に合う！ 雰囲気+"
LOOK_PLAIN = "雰囲気 +1"
DECOR_PLACE = "1列に置く飾り"
DECOR_REMOVE = "片づける"
MSG_LOOK_SET = "「{name}」にした！"
MSG_DECOR_REMOVED = "飾りを片づけた"
MSG_DECOR_HINT = "空いた列に動かして『おく』"
BTN_BUILD_MODE = "建てる"
MSG_NO_SPACE = "空きがない。建物の右を増築しよう"
MSG_CANT_PLACE = "ここには置けない"
# 置ける場所のちがう種類を、ちがう場所に置こうとしたとき（sim/facilities の zone）
ZONE_HINT = {"front": "ロビーに置ける", "bath": "浴場の奥（屋内）へ", "open": "浴場の手前（屋外）へ",
             "gate": "ロビーと浴場のあいだへ", "hall": "増築を最後まで済ませると建てられる"}
MSG_LANDMARK_BUILT = "名物『{name}』が完成！"
MSG_LANDMARK_FIXED = "名物設備は動かせない"
PLACE_LANDMARK = "建物の右どなりに建て増す"
MSG_PUSH_HINT = "更衣室と浴場が右へずれる"  # ロビーに足すとき
MSG_EXPANDED = "{name}を広げた！"
MSG_PLACE_HINT = "枠を動かして『建てる』"

BUSINESS = {
    "hut": "サウナ小屋",
    "sauna_spec": "サウナ専門施設",
    "sento": "銭湯",
    "onyoku": "温浴施設",
    "super": "スーパー銭湯",
}

HUD_YEAR = "{year}年目 {season}"
HUD_DATE = "{year}年目 {month}月 {week}週"
WEEKS_PER_MONTH = 4


def date(game):
    """上の帯の日付: 「1年目 4月 2週」。開業は 4 月（春）。1 か月は 4 週。"""
    import const
    month = (game.month % 12 + 3) % 12 + 1
    week = min(WEEKS_PER_MONTH, game.tick * WEEKS_PER_MONTH // const.TICKS_PER_MONTH + 1)
    return HUD_DATE.format(year=game.year, month=month, week=week)
HUD_FUNDS = "資金 {funds}"
HUD_GUESTS = "客{guests}"
HUD_RATING = "★{rating:.1f}"

BTN_MANAGE = "経営"
BTN_EVENT = "宣伝"
BTN_PAUSED = "停止"
BTN_OPEN = "開店"

POP_PAY = "+{amount}"
POP_TOTONOU = "ととのった！"
QUEUE_BADGE = "待ち{n}"

MSG_NOT_YET = "まだ使えない"
MSG_NO_FUNDS = "資金がたりない"
MSG_BUILT = "{name}が完成！"
MSG_UPGRADED = "{name}が完了！"
MSG_DEMOLISHED = "とりこわした"
MSG_BUSINESS = "業態が{name}に！"
MSG_CANNOT_DEMOLISH = "受付と更衣室はこわせない"

CARD_PRICE = "{cost}"
CARD_CAPACITY = "定員{n}"
CARD_LEVEL = "Lv{level} 定員{n}"
CARD_CONFIRM = "もう一度タップ"
CARD_MAX = "最高グレード"
CARD_NO_WEAR = "傷みなし"
CARD_DEMOLISH = "とりこわす"
CARD_NO_REFUND = "返金なし"

# --- 経営メニュー -------------------------------------------------------
MENU_TITLE = "経営メニュー"
TAB_CLOSE = "とじる"

SETTINGS = (  # (設定の名前, 表示名)
    ("price", "入浴料"),
    ("sauna_temp", "サウナ全室"),
    ("water_temp", "水風呂"),
    ("bath_temp", "お風呂"),
    ("loyly", "ロウリュ"),
)
FMT_PRICE = "¥{v:,}"  # 入浴料（1 人）
FMT_TEMP = "{v}℃"
FMT_LOYLY = "{v}分ごと"
LOYLY_OFF = "なし"
FAIR_HINT = "目安¥{v:,}"
REVIEW_LABEL = "口コミ"
REVIEW_NONE = "まだ口コミがない"
REVIEW_LATEST = "最新の口コミ「{text}」"
COMPLAINT_LABEL = "多い不満: {text}"
COMPLAINT_NONE = "多い不満: とくになし"

COMMENTS = {
    "totonou": "ととのった～！", "loyly": "熱波がすごい！", "water_cold": "水風呂がキンキン！",
    "sauna_hot": "サウナがちょうどいい", "baths": "湯めぐりが楽しい", "meal": "ごはんがうまい…", "sameshi": "名物のサ飯が最高！",
    "lounge": "ラウンジでのんびり", "goods": "グッズを買っちゃった", "good": "いい店だった",
    "crowded": "混みすぎ…", "pricey": "ちょっと高い", "dirty": "そうじが気になる",
    "sauna_cool": "サウナがぬるい", "sauna_too_hot": "サウナが熱すぎる",
    "water_warm": "水風呂がぬるい", "water_too_cold": "水風呂がつめたすぎ", "far": "水風呂や休憩所が遠い",
    "few_baths": "お風呂が少ない", "nothing_to_do": "食事や休憩がほしい", "so_so": "ふつうかな",
}

PL_TITLE = "先月の損益"
PL_NONE = "月末に最初の決算が出る"
PL_BILL_TITLE = "今月末の支払い（見こみ）"
PL_BILL_TOTAL = "支払いの合計"
PL_BILL_AFTER = "払ったあとの資金"
PL_BILL_NOTE = "見こみは、いまのペースが続いたら"
PL_FORECAST_SALES = "月末までの売上"
PL_FORECAST_AFTER = "月末の資金（見こみ）"
MSG_SHORT_AFTER = "月末に{v}不足の見こみ"  # 買う前の知らせ（操作バー）
CHANGE_RUNNING = "毎月の費用 {v}"            # グレード・広げる・ストーブをえらんだとき（操作バー）
REPAY_NOTE = "返済 月{v}"                   # 借りているとき、買う前の一言に添える
LANDING_NOTE = "月末の資金{v}"
BANK_LANDING = "月末の資金の見こみ {v}"
BTN_PL_BILL = "月末の支払い"
BTN_PL_LAST = "先月の損益"
PLACE_RUNNING = "月+{cost}"  # 建てると毎月ふえる費用
PL_SALES = (("bath", "入浴料"), ("meal", "食事"), ("sameshi", "サ飯"), ("shop", "売店"))
PL_COSTS = (("wages", "人件費"), ("electric", "電気代"), ("gas", "ガス・薪代"), ("water", "水道代"),
            ("rent", "家賃"), ("repair", "修繕費"), ("supplies", "消耗品・雑費"), ("ads", "広告費"), ("goods", "グッズ仕入れ"),
            ("repay", "返済"))
CARD_REPAIR = "修繕する"
CARD_WEAR = "傷み {v}%"
MSG_REPAIRED = "{name}を修繕した！"
MSG_WORN = "{name}が故障 -{cost}"
PL_GUESTS = "来店 {n:,}人（1日{d:,}人）"
PL_PROFIT = "利益"
PL_THIS_MONTH = "今月 {v}"

ROLES = {"aufguss": "熱波師", "front": "受付", "clean": "清掃", "cook": "調理"}
STAFF_LEVEL = "Lv{level}"
STAFF_MORALE = "やる気"
STAFF_ASK = "希望¥{v:,}"
STAFF_VACANT = "（空き）"
STAFF_CANDIDATE = "Lv{level} 時給¥{ask:,}"
STAFF_APPLICANTS = "応募 {n}人"
STAFF_PICK_TITLE = "{role}の応募者（毎月かわる）"
STAFF_MONTHLY = "月の人件費 {v}"
BTN_JOBS_AD = "求人広告で入れかえ {cost}"   # 応募者が気に入らないとき
BTN_JOBS_AD_RUNNING = "求人広告は来月また出せる"
MSG_JOBS_AD = "求人広告を出した！ 応募者が入れかわった"
STAFF_NO_TRAIT = "ふつう"
BTN_CHOOSE = "えらぶ"
# 応募者の特徴: 名前 / 効き目（const.STAFF_TRAITS・TRAIT）
TRAITS = {
    "power": ("豪快", "ロウリュの効き目が20%増し"),
    "show": ("華がある", "ファンが1.5倍つきやすい"),
    "quick": ("てきぱき", "受付が10%はやい"),
    "smile": ("笑顔", "接客の評価が上がる"),
    "thorough": ("きれい好き", "清掃が25%はやい"),
    "handy": ("器用", "設備の保守費が15%安い"),
    "chef": ("料理上手", "食事の満足が上がる"),
    "steady": ("まじめ", "やる気が下がりにくい"),
    "learner": ("のびしろ", "研修費が半額"),
}
BTN_HIRE = "やとう"
BTN_TRAIN = "研修"
BTN_TRAIN_MAX = "最高"
BTN_FIRE = "解雇"
BTN_AGAIN = "もう一度"
# スタッフがやめたときの知らせ（止めて見せる）
QUIT_TITLE = "{role}がやめてしまった…"
QUIT_SUB = "やる気が 0 になった"
QUIT_SUB_POACH = "やる気の低い人は、引き抜かれる"
QUIT_ADVICE = ("時給が希望より低い・深夜営業で下がる", "スタッフの画面で、新しい人をやとえる")
QUIT_STAFF = "スタッフへ"
MSG_LOW_MORALE = "{role}のやる気が低い"

BANK_LOAN = "借入残高"
BANK_LIMIT = "借りられる上限"
BANK_MONTHLY = "毎月の返済"
BANK_NOTE_1 = "銀行の利息は月1%。残高の5%ずつ返す。"
BANK_NOTE_2 = "資金マイナスが3か月つづくと倒産。"
BANK_DEBT = "資金マイナス {n}か月め！"
BTN_BORROW = "借りる +1,000万円"
BTN_REPAY = "返す -1,000万円"
MSG_LOAN_LIMIT = "上限まで借りている"
BANK_REFUSE = "「これ以上は、ちょっと…」 地元の銀行 融資担当"
SHARK_NAME = "まちかど金融"
SHARK_NOTE = "審査なし・すぐ。利息は月2%、毎月 残高の10%を返す"
SHARK_DEBT = "借金 {v}"
BTN_SHARK_BORROW = "+100万円"
BTN_SHARK_REPAY = "-100万円"
MSG_SHARK = "まちかど金融から100万円借りた…"
MSG_SHARK_LIMIT = "まちかど金融も、もう貸してくれない"
MSG_NO_LOAN = "借りているお金がない"

# --- 客フォーカス -------------------------------------------------------
CUSTOMER_TYPES = {"sauner": "サウナー", "bather": "風呂好き", "family": "家族", "worker": "仕事帰り"}
SKILLS = ("ビギナー", "ふつう", "ガチ勢")
STEP_NAMES = {"warm": "サウナ"}  # ほかは施設の名前をそのまま使う
FOCUS_NOW = "いま: {now}"
FOCUS_NEXT = "つぎ: {next}"
FOCUS_LEAVING = "帰るところ"
FOCUS_END = "帰る"
FOCUS_GOING = "いま: {now}へ"      # 向かっている途中
FOCUS_WAITING = "いま: {now}待ち"  # 列で待っている
FOCUS_GOOD = "いやし"      # 良かったことがたまる（サウナーは、線をこえると「ととのった」）
FOCUS_UNHAPPY = "イライラ"  # 待ち・汚れ・熱すぎなど、嫌だったことがたまる
FOCUS_THOUGHT = "「{text}」"
# 人物像（見た目の種から決まる。ならびと数は sim/persona.py の JOB_AGES と合わせる）
PERSONA_JOBS = {
    "sauner": ("会社員", "エンジニア", "美容師", "大学生", "料理人", "デザイナー", "熱波師見習い", "自称ととのい名人"),
    "bather": ("ご隠居", "農家", "商店主", "タクシー運転手", "大工", "看護師", "この湯の主", "温泉ソムリエ"),
    "family": ("会社員", "公務員", "保育士", "パート", "休日のパパ"),
    "worker": ("営業", "工場勤め", "配達員", "事務員", "店長", "現場監督", "終電をあきらめた人", "直帰と言って来た人"),
}
PERSONA_CHILD = ("小学生", "園児", "小学生")
PERSONA_VISITS = ("はじめて", "月に1回", "週に1回", "ほぼ毎日")
PERSONA = "{job}・{age}さい・{visits}"
PERSONA_LIKES = {2: "好み: サウナ{0}℃ 水{1}℃", 1: "好み: お湯{0}℃"}
THOUGHTS = dict(COMMENTS, **{  # いま思っていること（帰り道は、このあと書く口コミと同じ）
    "no_entry": "入れなかった…", "wait": "まだかな…", "wait_long": "もう待てない…",
    "warm_good": "いい熱さだ…", "water_good": "水風呂が気持ちいい", "rest": "風が気持ちいい…",
    "rest_totonou": "ととのう～…", "bath_good": "いい湯だな～", "bath_hot": "お湯がちょっと熱い",
    "bath_cool": "お湯がぬるいな", "lounge_use": "ごろごろ…", "eating": "いただきます！",
    "eating_sameshi": "これが名物のサ飯か！", "shopping": "どれにしようかな", "changing": "着替え中…",
    "washing": "まずは体を洗おう", "arrive": "今日は楽しむぞ", "grumpy": "なんだかなあ…",
    "totonotta": "ととのった…つぎは{next}", "next": "つぎは{next}だ",
})
_JOKES = {  # 小ネタ（sim/persona.py の JOKES と数を合わせる）
    "warm_good": ("12分計、止まってない？", "あと1分…いや、あと30秒…", "となりの人より先には出ない", "会社のこと、ぜんぶ忘れた",
                  "水風呂のことしか考えられない", "汗が目に入った"),
    "water_good": ("羽衣ができた。動かないで…", "肩まで…肩までは…入った！", "声が出そうなのを、がまん", "魚の気持ちがわかる"),
    "rest": ("家に帰りたくない", "このイス、家にほしい", "空が広い", "いびき、かいてないよね？"),
    "rest_totonou": ("宇宙が見える…", "いま、何曜日だっけ", "悩みが、どこかへ行った", "ここに住みたい"),
    "bath_good": ("あ～…と声が出た", "極楽、極楽", "歌いたいのを、がまん", "指がふやけてきた"),
    "lounge_use": ("マンガ、あと1巻だけ", "5分だけ寝る…（1時間）", "ここから動けない"),
    "eating": ("サウナのあとは、何でもうまい", "大盛りにすればよかった", "これのために来た", "まずはオロポ"),
    "shopping": ("ハット、もう5個もってるのに…", "おみやげ、だれに買おう", "財布のひもが、ゆるみっぱなし"),
    "changing": ("ロッカーのカギ、どこだっけ", "くつ下が片方ない", "体重計は…見ないでおく"),
    "washing": ("かけ湯は大事", "シャンプーが目に入った"),
    "arrive": ("この時間のために働いてる", "今日は3セット、いくぞ", "のれんをくぐる時がいちばん好き", "スマホはロッカーに置いていく"),
    "wait": ("並ぶのもサウナのうち", "前の人、長いな…", "待つほど、ととのう…はず"),
    "next": ("{next}が呼んでいる", "{next}、あいてますように", "走りたいけど、走らない", "{next}、{next}…"),
    "totonotta": ("ととのった。もう何もいらない", "ととのった…{next}はどっちだっけ"),
}
_KID_JOKES = {  # 子どもの一言（場面ごと。sim/persona.py の KID_JOKES と数を合わせる）
    "warm_good": ("あつい！でも、がまんできる", "10かぞえたら出る！"),
    "water_good": ("つめたーい！", "足だけ…足だけ…"),
    "rest": ("おなかすいた", "ねむくなってきた…"),
    "bath_good": ("およいじゃダメ？", "もう1回入る！", "100までかぞえる！"),
    "lounge_use": ("マンガよんでいい？", "まだ帰りたくない"),
    "eating": ("アイスもたべたい", "牛乳のむ！", "おかわり！"),
    "shopping": ("これ買って！", "おこづかい、たりるかな"),
    "changing": ("ボタンがとまらない",),
    "washing": ("あわあわ！", "頭は自分であらえる"),
    "arrive": ("おっきいおふろ！", "はやく入ろう！"),
    "wait": ("まだー？", "ひまだなあ"),
    "next": ("つぎは{next}！", "{next}、いちばんのり！"),
}
THOUGHTS.update({f"{k}_{i}": s for k, lines in _JOKES.items() for i, s in enumerate(lines)})
THOUGHTS.update({f"kid_{k}_{i}": s for k, lines in _KID_JOKES.items() for i, s in enumerate(lines)})

# --- M5: 2 階・立地・ランキング・イベント・目標 -------------------------
BAR_RANK = "{business} 人気{rank}位"
BTN_FLOOR = ("1F", "2F")
BTN_ADD_FLOOR = "+2F"
MSG_FLOOR_CONFIRM = "2階を増築 5,000万円 もう一度タップで決定"
MSG_FLOOR_BUILT = "2階ができた！"
EXTEND_SIGN = "＋増築 {cost}"
MSG_EXTEND_CONFIRM = "右へ{n}マス増築 {cost} もう一度タップで決定"
MSG_EXTENDED = "建物を広げた！"


def set_stage(rooftop):
    """ステージに合わせて、階の呼び名を入れかえる。ビルの中の店（都心）は、2 階が屋上。お店をひらくときに呼ぶ。"""
    global BTN_FLOOR, BTN_ADD_FLOOR, MSG_FLOOR_CONFIRM, MSG_FLOOR_BUILT
    upper, add = ("屋上", "屋上をひらく") if rooftop else ("2階", "2階を増築")
    BTN_FLOOR = ("1F", "屋上" if rooftop else "2F")
    BTN_ADD_FLOOR = "+屋上" if rooftop else "+2F"
    MSG_FLOOR_CONFIRM = add + " 5,000万円 もう一度タップで決定"
    MSG_FLOOR_BUILT = upper + "ができた！"
    GOALS["floor2"] = "屋上をひらこう" if rooftop else "2階を増築しよう"
    GOAL_HINTS["floor2"] = f"下の『{BTN_ADD_FLOOR}』を押すと、" + ("屋上を使える" if rooftop else "2階を増築できる")
    ZONE_HINT["bath"] = "1階（屋内）へ" if rooftop else "浴場の奥（屋内）へ"
    ZONE_HINT["open"] = "屋上へ" if rooftop else "浴場の手前（屋外）へ"

MSG_UNLOCKED = "★{v}達成！ {name}が建てられるようになった"
CARD_LOCKED = "★{v}で解放"
MSG_LOCKED = "★{v}になると建てられる"
MSG_MOVE_HINT = "動かす先へなぞって、指をはなす（工事費 {cost}）"
SPOTS = {"boiler": "ボイラー室", "river": "川", "forest": "森"}  # ステージの地形（建てる・動かすあいだだけ、札で見せる）
# 建てる・動かす枠の上の札: 動線の相手（サウナ・水風呂）から歩くマスと、近さ（下がらない / 少し下がる / 口コミで言われる）
FLOW_TAGS = ("{n}マス 近い", "{n}マス やや遠い", "{n}マス 遠い")
MSG_MOVE_ARMED = "画面をなぞって動かす先へ。指をはなすと決まる（工事費 {cost}）"
MSG_MOVE_BLOCKED = "そこには置けない"
MSG_MOVED = "部屋を動かした！（{cost}）"
MSG_MOVED_FREE = "部屋を動かした！（開店前なのでタダ）"
MSG_PREOPEN = "開店前。部屋を長押しすると、タダで動かせる。決まったら『開店』"
MSG_OPENED = "開店した！"
BAR_PREOPEN = "開店前: 長押しで間取りを直せる"

EVENTS = {"aufguss": "熱波師イベント開催中！", "cold_wave": "寒波でお客さん増！", "tv": "テレビで紹介された！",
          "snow": "大雪で客足が止まった…", "rival": "ライバルのイベントに客足をとられ中",
          "nuru": "ぬるいサウナで営業中…", "warm_water": "水風呂がぬるい…", "viral": "SNSでバズって大行列！",
          "storm": "台風で客足が遠のく…"}
# 珍客とハプニング: (見出し, 本文 1, 本文 2, (対応 A, 対応 B), {結果: 一言})
INCIDENT_KIND = {"guest": "珍客あらわる", "trouble": "ハプニング！"}
INCIDENTS = {
    "gaman": ("我慢くらべの二人組", "サウナ室で「先に出たほうが負け」", "もう12分たつ。顔がまっ赤だ", ("止める", "見守る"),
              {"a": "「…助かりました」二人は水風呂へ。マナー+",
               "b": "ふらふらで出てきた。まわりの客がひいている。マナー-",
               "b_lucky": "同時に出て握手！居合わせた客が拍手。話題とファン+"}),
    "diver": ("水風呂ダイバー", "かけ湯なしで水風呂に飛びこむ人が", "あらわれた。しぶきが上がる", ("注意する", "見逃す"),
              {"a": "「すみません…」しょんぼり帰った。マナー+、常連-",
               "b": "「気持ちいい！」まねする人が出た。マナー-、汚れ+"}),
    "nushi": ("ととのいイスの主", "毎日いちばんいいイスにタオルを", "置いていく常連がいる", ("どいてもらう", "そっとしておく"),
              {"a": "「昔はよかった」と言い残した。マナー+、常連-",
               "b": "主は今日も満足そうだ。常連+、マナー-"}),
    "tv_crew": ("テレビのロケ", "「サウナ番組です。今日撮らせて」", "カメラと照明がぞろぞろ来た", ("受ける", "断る"),
                {"a": "放送された！来月は大にぎわい。床はびしょびしょ",
                 "b": "「静かなままがいい」と常連が喜んだ。常連+"}),
    "sleeper": ("帰らない人", "休憩のイスで3時間、", "ととのったまま動かない人がいる", ("起こす", "寝かせておく"),
                {"a": "「あ、もうこんな時間」会釈して帰った。マナー+",
                 "b": "起きて一言「最高でした」。話題+",
                 "b_lucky": "「帰りたくない店」と書かれてバズった！話題++"}),
    "influencer": ("自称インフルエンサー", "「紹介するのでタダにして」", "フォロワーは…よくわからない", ("招待する", "料金をもらう"),
                   {"a": "投稿された。いいねは12。話題+（招待 -5万円）",
                    "a_lucky": "本物だった！動画が100万再生。話題++",
                    "b": "ふつうに入って、ふつうに帰った。常連+、話題-"}),
    "big_stove": ("ストーブが大故障", "サウナ室が60℃までしか上がらない", "修理は150万円。どうする？", ("すぐ直す", "ぬるいまま営業"),
                  {"a": "夜には復活。熱が戻った（-150万円）",
                   "b": "「ぬるい…」客足が落ちた。1か月つづく",
                   "b_lucky": "「ぬるサウナ、長く入れて逆にいい」と話題に！"}),
    "chiller": ("チラーが止まった", "水風呂が22℃。", "氷を買えば今月はしのげる", ("氷を買う", "そのままにする"),
                {"a": "氷を山ほど入れた。キンキンだ（-40万円）",
                 "b": "「ぬるま湯だ」客足が落ちた。マナー-"}),
    "viral": ("突然のバズ", "だれかの投稿が大拡散。", "開店前から長い列ができている", ("整理券を配る", "そのまま入れる"),
              {"a": "並びは落ちついた。来店+、話題+（-20万円）",
               "b": "大混雑で床もびしょびしょ。来店++、汚れ+、マナー-"}),
    "storm": ("台風が来る", "今月は大荒れの予報。", "店を開ける？", ("休業する", "開ける"),
              {"a": "安全第一。常連が「えらい」と言ってくれた",
               "b": "客はまばら。ひっそりした1か月",
               "b_lucky": "「こんな日こそサウナ」の常連で満員。常連+、話題+"}),
}
INCIDENT_NEXT = "つづける"
MSG_EVENT_CONFIRM = "熱波師イベント 100万円 もう一度タップで決定"
MSG_EVENT_NO_STAFF = "熱波師がいない"
MSG_EVENT_WAIT = "あと{n}か月は開催できない"
MSG_EVENT_BUSY = "いまはイベント中"
MSG_BREAKDOWN = "設備故障 -{cost}"
MSG_RANK_UP = "人気 {old}位 → {new}位！"
MSG_RANK_DOWN = "人気 {old}位 → {new}位…"
MSG_RANK_SAME = "人気ランキング {new}位"

GOALS = {  # 操作バーに出す。全角 10 字まで
    "chairs": "休憩のイスをふやそう",
    "cleaner": "清掃スタッフをやとおう",
    "item": "小物をひとつ置こう",
    "style": "香りや音を変えよう",
    "decor": "自販機など飾りを置こう",
    "rating35": "★3.5をめざそう",
    "build5": "施設を5つにしよう",
    "rank50": "人気50位以内に入ろう",
    "build7": "施設を7つにしよう",
    "rating40": "★4.0をめざそう",
    "rank20": "人気20位以内に入ろう",
    "floor2": "2階を増築しよう",
    "rank10": "人気10位以内に入ろう",
    "hat1": "ハットを1個とろう",
    "rank1": "人気1位をめざそう",
}
GOAL_HINTS = {  # やり方（下の帯の目標をタップしたとき・評価の画面の「やること」）
    "chairs": "休憩の部屋の『横に広げる』でイスがふえる",
    "cleaner": "スタッフの一覧から、清掃をやとう",
    "item": "黄色い枠の小物を買ってみよう",
    "style": "黄色い枠のカードで、部屋のこだわりを変えよう",
    "decor": "黄色い枠の飾りをえらんで、空いた列に置こう",
    "rating35": "汚れ・混雑・不満を直すと★が上がる",
    "build5": "お金がたまったら、足りない施設を建てよう",
    "rank50": "★とお客さんの数で、人気の順位が上がる",
    "build7": "お風呂や食事処を足すと、客層が広がる",
    "rating40": "汚れ・混雑・不満を直すと★が上がる",
    "rank20": "★とお客さんの数で、人気の順位が上がる",
    "floor2": "下の『+2F』を押すと、2階を増築できる",
    "rank10": "★とお客さんの数で、人気の順位が上がる",
    "hat1": "審査で70点。上の★をタップ →『評価』で低い点を上げる",
    "rank1": "あと少し。弱いところを直して1位へ",
}
FEATURES = {  # 目標を進めると開く機能の名前
    "staff": "スタッフ", "items": "部屋の小物", "styles": "部屋のこだわり", "decor": "飾りと内装・外観",
    "ads": "宣伝", "policy": "方針", "brand": "ブランド",
    "sameshi": "サ飯の開発",  # 目標ではなく、調理スタッフが育つと開く
}
FEATURE_NOTES = {  # 開いたときのカードに出す 2 行: 何ができるか / どこにあるか・なぜ要るか
    "staff": ("清掃・熱波師・調理のスタッフをやとえる", "まずは清掃。汚れると★が下がる"),
    "items": ("部屋に小物を置ける（5万円から）", "安いわりに、質や接客が少し上がる"),
    "styles": ("部屋ごとに、香り・音・木などをえらべる", "お客さんの好みに合うと、満足が上がる"),
    "decor": ("空いた列に飾りを置ける。内装と外観も変えられる", "『建てる』の『見た目』のタブにある"),
    "ads": ("チラシやSNS広告で、お客さんを呼べる", "下の『宣伝』ボタンから"),
    "policy": ("営業時間・ルールを決め、客層の内わけを見られる", "『経営』→『方針』"),
    "brand": ("お店のロゴを作り、グッズを仕入れて売れる", "『経営』→『ブランド』"),
    "sameshi": ("この店だけの名物を作れる。客層の好みに合うと、よく売れる", "食事処をタップ →『サ飯』"),
}
# --- サ飯（通常メニューとは別の、この店だけの名物）---
SAMESHI_TITLE = "サ飯"
SAMESHI_SUB = "この店だけの名物。高く売れて、満足も大きい"
SAMESHI_MAINS = {"curry": "カレー", "ramen": "ラーメン", "teishoku": "定食", "don": "丼"}
SAMESHI_TASTES = {"spicy": "辛口", "salty": "塩", "light": "さっぱり", "rich": "こってり"}
SAMESHI_EXTRAS = {"none": "なし", "large": "大盛り", "cold": "冷やし", "local": "ご当地"}
SAMESHI_STAGES = ("新作", "名物", "看板", "伝説")
SAMESHI_ROWS = (("main", "主役"), ("taste", "味"), ("extra", "ひと工夫"))
SAMESHI_TYPES = {"sauner": "サウナー", "bather": "風呂好き", "family": "家族", "worker": "仕事帰り"}
SAMESHI_HINTS = {  # 好みのヒント（味だけ見せる。主役は、頼まれ方から探る）
    "sauner": "サウナー: 塩気がほしい", "bather": "風呂好き: さっぱりが好き",
    "family": "家族: 辛いものは苦手", "worker": "仕事帰り: 辛口でがっつり",
}
SAMESHI_NO_RESTAURANT = "食事処を建てると、サ飯を作れる"
SAMESHI_NO_COOK = "調理スタッフをやとって、Lv{level} に育てると開発できる"
SAMESHI_NEED_LEVEL = "調理スタッフを Lv{level} に育てると開発できる（いま Lv{now}）"
SAMESHI_SLOT_LOCKED = "調理 Lv{level} で、2 品目を持てる"
SAMESHI_EXTRA_LOCKED = "調理 Lv{level} から"
SAMESHI_WEAK = "調理スタッフがいない・育っていない: 味が落ちている"
SAMESHI_STAGE = "{stage}"
SAMESHI_NEXT = "{stage}まで あと{n}食"
SAMESHI_TOP = "伝説のサ飯！"
SAMESHI_LAST = "先月 {n}食 +{sales}"
SAMESHI_LAST_NONE = "先月は出ていない"
SAMESHI_PRICE = "1 食 {price}"
SAMESHI_MARKS = ((0.7, "◎"), (0.55, "○"), (0.4, "△"), (0.0, "×"))  # 頼まれやすさ（すすめて頼んだ割合）の印
SAMESHI_MARK_UNKNOWN = "？"
SAMESHI_SLOT = "{n} 品目: まだない"
SAMESHI_EXTRA_NOTE = "ひと工夫は、調理 Lv{level} から"
SAMESHI_NEW = "開発する {cost}"
SAMESHI_REDO = "作り直す"
SAMESHI_RENAME = "名前"
SAMESHI_PROMPT = "サ飯の名前（{n} 字まで。空にすると元の名前）"
SAMESHI_DEVELOP = "開発する {cost}"
SAMESHI_REDO_NOTE = "作り直すと 0 からやり直し"
SAMESHI_SAME = "同じものが、もうある"
SAMESHI_CARD = "サ飯"
SAMESHI_CARD_NONE = "まだない"
SAMESHI_CARD_OPEN = "ひらく"
MSG_SAMESHI_DONE = "サ飯『{name}』ができた！"
MSG_SAMESHI_STAGE = "『{name}』が{stage}になった！（1 食 {price}）"
MSG_SAMESHI_EXTRA = "調理スタッフが育った。サ飯に『ひと工夫』を足せる"
MSG_SAMESHI_SECOND = "調理スタッフが育った。サ飯を 2 品まで持てる"


def sameshi_name(dish):
    """サ飯の名前（自分で付けた名前があればそれ。なければ ひと工夫 + 味 + 主役）。"""
    if dish.get("name"):
        return dish["name"]
    extra = "" if dish["extra"] == "none" else SAMESHI_EXTRAS[dish["extra"]]
    return extra + SAMESHI_TASTES[dish["taste"]] + SAMESHI_MAINS[dish["main"]]


FEATURE_TITLE = "『{name}』ができるようになった！"
FEATURE_TRY = "やってみる"
FEATURE_LATER = "あとで"
STEPS_TITLE = "できること（目標を進めると増える）"
STEPS_FACILITIES = "★が上がると建てられる施設"
STEPS_NEXT = "次: {name}"
STEPS_NEED_GOAL = "目標『{goal}』で開く"
STEPS_NEED_RATING = "★{v}"
STEPS_SECRET = "？？？"
MSG_FEATURE_OPEN = "『{name}』ができるようになった！"
MSG_FEATURE_LOCKED = "目標『{goal}』を達成すると開く"
MSG_GOAL_GUIDE = "{hint}（ごほうび {reward}）"
BAR_GOAL = "目標: {name}"
MSG_GOAL_NEXT = "次の目標: {name}"
BAR_GOAL_TIGHT = "目標の前に、まず黒字に"            # お金を使う目標で、月末に足りない見こみのとき
MSG_GOAL_TIGHT = "月末に{v}不足の見こみ。銀行で借りるか、黒字になってから"
FOCUS_ROOM = "{name}をひらく"
MSG_GUESTS_HIDDEN = "お客さんを半透明にした。部屋をタップできる"
MSG_GUESTS_SHOWN = "お客さんをもどした"
MSG_GOAL = "目標達成！"
MSG_GOAL_REWARD = "目標達成！+{reward}"

LOCATIONS = {  # ステージ: (名前, 特徴 1, 特徴 2)
    "tokyo": ("都心", "通りすがりが多い", "狭いビル・外気浴は屋上"),
    "city": ("地方都市", "街の銭湯を継ぐ", "地元の常連が頼り"),
    "mountain": ("山あい", "SNSが頼り", "天然水・人手不足"),
}
SELECT_TITLE = "どこに店をひらく？"
SELECT_RENT = "家賃 {rent}/月"
SELECT_LOCKED = ("前のステージで", "受賞すると解放")
SELECT_PACK = ("追加ステージ", "タップで購入")   # 有料の追加パックで、まだ買っていないステージ
SELECT_RESTORE = "購入を復元"
# --- チュートリアル（研修）------------------------------------------------------
TUTORIAL = {  # 章ごとの 2 行（1 行は全角 18 字ほどまで）
    "ask": ("研修を受ける？", "2分ほどで、お店の回し方がわかる"),
    "welcome": ("ようこそ！ 上の帯に資金・客の数・★", "★は、お客さんの口コミの点（5点満点）"),
    "award": ("毎年11月に名店ガイド『ムシュラン』の発表", "5年のうちに『今行くべき11施設』に入ろう"),
    "goal": ("下の帯に、いまの目標と順位", "目標をタップすると、やり方が出る"),
    "water": ("水風呂がないと、ととのえない！", "『建てる』から水風呂を建てよう"),
    "guest": ("廊下のお客さんを", "タップしてみよう"),
    "totonou": ("サウナ→水風呂→休憩で『ととのう』", "満足したお客さんが★をつける"),
    "expand": ("休憩の部屋をタップして『横に広げる』", "イスがふえて、ととのえる人がふえる"),
    "staff": ("『スタッフ』で清掃をやとおう", "汚れると★が下がる"),
    "end": ("研修はおしまい！", "あとは下の目標をめざそう"),
}
TUTORIAL_YES = "受ける"
TUTORIAL_NO = "とばす"
TUTORIAL_NEXT = "次へ"
TUTORIAL_SKIP = "やめる"
TUTORIAL_END = "はじめる"
TUTORIAL_BUTTON = "研修"
TUTORIAL_HINT = "点線の枠の中をタップ"

# --- サウナ室のこだわり（部屋のパネル）------------------------------------------
STYLE_PARTS = {"wood": "木", "sound": "音", "light": "明かり", "aroma": "香り",
               "depth": "深さ", "source": "水", "flow": "流れ", "chair": "イス", "view": "景色",
               "ladle": "水の量", "move": "得意技"}
STYLE_NAMES = {
    "wood": {"sugi": "杉", "hinoki": "ヒノキ", "kelo": "ケロ"},
    "sound": {"silent": "無音", "tv": "テレビ", "bgm": "BGM"},
    "light": {"normal": "ふつう", "dim": "暗め", "window": "窓あり"},
    "aroma": {"none": "なし", "birch": "白樺", "mint": "ミント"},
    "depth": {"normal": "ふつう", "deep": "深い", "shallow": "浅め"},
    "source": {"tap": "水道水", "well": "井戸水"},
    "flow": {"still": "ため水", "kakenagashi": "かけ流し"},
    "chair": {"totonoi": "ととのいイス", "infinity": "インフィニティ", "lounger": "寝ころび"},
    "view": {"none": "なし", "garden": "坪庭", "night": "街の夜景", "forest": "森"},
    "ladle": {"normal": "ふつう", "light": "少なめ", "heavy": "多め"},
    "move": {"towel": "タオル回し", "calm": "静かなあおぎ", "fan": "大うちわ", "show": "演舞ショー"},
}
STYLE_HINTS = {  # 選んだときに操作バーに出す一言（次の選択肢の説明）
    "sugi": "いちばん見慣れた、ふつうのサウナ", "hinoki": "やさしい香り。部屋の質が上がる",
    "kelo": "立ち枯れの松。高いが質も個性も上がる", "silent": "ガチ勢が喜ぶ。会話も控えめに",
    "tv": "ビギナー・家族・仕事帰りは喜ぶ。ガチ勢は嫌う", "bgm": "風呂好き・家族が少し喜ぶ",
    "normal": "明るく、だれでも入りやすい", "dim": "慣れた人が集中できる。個性+1",
    "window": "外が見える。家族・風呂好きが喜ぶ", "none": "香りなし",
    "birch": "サウナーが喜ぶ森の香り。個性+1", "mint": "すっとする。ビギナー・家族が喜ぶ",
    "deep": "肩までしずむ。ガチ勢が喜ぶ", "shallow": "こわくない。ビギナー・家族が喜ぶ",
    "tap": "ふつうの水", "well": "やわらかい井戸水。質と個性が上がる", "still": "ためた水",
    "kakenagashi": "いつも新しい水。サウナーが喜ぶ", "totonoi": "定番のととのいイス",
    "infinity": "足まで伸ばせる。サウナーが喜ぶ", "lounger": "寝ころがれる。家族・風呂好きが喜ぶ",
    "garden": "小さな坪庭。質と個性が上がる", "night": "ビルの夜景。仕事帰りが喜ぶ（都心）",
    "forest": "森の中で外気浴（山あい）",
    "depth:normal": "ふつうの深さ", "view:none": "景色なし",
    "ladle:normal": "ふつうの量のロウリュ", "light": "やさしい蒸気。ビギナー・家族が喜ぶ",
    "heavy": "熱い蒸気。ガチ勢は喜び、ビギナーはつらい",
    "towel": "定番のタオル回し", "calm": "静かにあおぐ。慣れた人が喜ぶ（熱波師Lv1～）",
    "fan": "大うちわの熱風。サウナーが喜ぶ。個性+1（Lv2～）",
    "show": "音楽と演舞。ビギナーは大喜び、ガチ勢は苦手。個性+2（Lv3～）",
}
# 熱波師の名前（応募してくる人。実在の有名な熱波師のもじりで、実名は使わない。パネルで呼び名を変えられる）
# const.MASTER_TRAITS と同じ順
MASTER_NAMES = ("猪上マサ", "鱒山みなみ", "六塔あつ子", "箸置サトル", "林ねつろう", "バーン足立", "マッキー山上",
                "伝説のユウ", "熱クマ")
MASTER_PROFILES = ("元レスラー。魂の108回熱波", "予約の取れない人気者", "物語で魅せるショーの女王",
                   "世界の大会をめざす若手", "静かに風を送る職人", "暴風・爆風の力わざ", "遠投とアクロバット",
                   "だれもが知る大ベテラン", "北の大会を連覇した新星")
# 受付・清掃・調理の応募者の名前（どれも架空。const.STAFF_FACES と同じ数）
STAFF_NAMES = {
    "front": ("番台はるか", "湯川まどか", "下駄箱ケン", "のれん のぞみ", "小銭あつむ", "券売きいち", "笑顔さくら", "牛乳びん太"),
    "clean": ("桶谷みがく", "床野ひかる", "しぼり ゆう", "泡立あわ子", "磨きたろう", "ちり とりこ", "水切りゅう", "湯あか おとし"),
    "cook": ("釜田めし子", "出汁川こんぶ", "やき めしお", "から あげた", "みそ しるえ", "麦酒そそぐ", "卵とじろう", "薬味ねぎ子"),
}


def staff_name(role, who):
    """受付・清掃・調理の名前。who は応募のときに決まる番号（なければ空）。熱波師は master_name。"""
    names = STAFF_NAMES.get(role)
    if not names or type(who) is not int:
        return ""
    return names[who % len(names)]


STAFF_TRAIT_LINE = "{name}: {effect}"


def master_name(staff):
    """熱波師の呼び名（自分でつけた名前がなければ、雇ったときの名前）。"""
    if not staff:
        return ""
    return staff.get("name") or MASTER_NAMES[staff.get("nick", 0) % len(MASTER_NAMES)]


CARD_MASTER = "熱波師 {name}"
CARD_MASTER_FANS = "ファン{n}人 上限{limit}"
CARD_MASTER_GROW = "のばす: {tips}"
FANS_TIPS_SHORT = {"loyly": "回数", "train": "研修", "move": "技"}
FANS_TIPS = {"loyly": "ロウリュの回数", "train": "研修", "move": "技"}
MSG_FANS_STUCK = "ファンは{n}人で頭打ち。{tips}で伸びる"
CARD_MASTER_STAR = "名物 {name}"
CARD_MASTER_RENAME = "タップで名前を変える"
MASTER_HINT = "盛り上がるロウリュでファン（指名客）がふえ、来店がふえる"
CARD_MASTER_NONE = "熱波師がいない"
CARD_MASTER_HIRE = "『経営』→『スタッフ』でやとう"
MASTER_PROMPT = "熱波師の名前（{n}文字まで）"
MSG_FANS = "熱波師 {name} のファンが {n} 人に！"
MSG_FANS_STAR = "熱波師 {name} が名物に！指名客が来る（個性+2）"
CARD_STYLE = "{part}: {now}"
CARD_STYLE_NEXT = "→ {name}"
CARD_STYLE_WAITING = "熱波師Lv{n}から効く"
MSG_FIRE_MASTER = "解雇するとファン{n}人がいなくなる（技は部屋に残る）"
MSG_STYLE_SET = "{part}を「{name}」にした！"

# --- 小物（備品）。部屋のパネルで買う ---------------------------------------------
ITEMS = {  # (名前, 一言)
    "flowers": ("季節の生け花", "受付の空気が、すっと変わる"),
    "shampoo": ("いいシャンプー", "髪がきしまない。それが大事"),
    "dryer": ("強風ドライヤー", "髪が乾くまでがサウナです"),
    "amenity": ("アメニティ一式", "化粧水と綿棒、忘れ物ゼロ"),
    "mat": ("サウナマット", "おしりが熱くない。それだけで"),
    "timer": ("12分計", "針が一周するまで、もう少し"),
    "pail": ("かけ水の桶", "まずは汗を流してから"),
    "server": ("ウォーターサーバー", "水分補給も、ととのいのうち"),
    "awning": ("外気浴の屋根", "雨の日も、ととのえる"),
    "hinoki": ("檜の湯桶", "木の香りで、湯がやわらぐ"),
    "manga": ("マンガの棚", "続きが気になって長居する"),
    "drink": ("サウナドリンク", "サウナのあとの、この一杯"),
}
ITEM_EFFECTS = {"quality": "質+{v}%", "hosp": "接客+{v}", "fun": "楽しさ+{v}", "place": "雰囲気+{v}", "meal": "料理+{v}%"}
CARD_ITEM_OWNED = "設置ずみ"
MSG_ITEM_BOUGHT = "{name}を置いた！"

# --- 宣伝メニュー（操作バーの「宣伝」）---------------------------------------------
ADS_TITLE = "宣伝"
ADS_NOTE = "タップしてえらび、もう一度タップで決定"
ADS_CROWDED = "満員ぎみ。客をふやす宣伝は効きにくい"
ADS_NAMES = {"event": "熱波師イベント", "flyer": "チラシ配り", "magazine": "地域情報誌に載せる",
             "sns": "SNS 広告", "jobs": "求人広告", "tv_cm": "テレビCM"}
ADS_EFFECTS = {
    "event": "1か月、来店とサウナの質が上がる",
    "flyer": "1か月、通りすがりの新規 → 来店 +{p}%",
    "magazine": "2か月、新規と常連 → 来店 +{p}%",
    "sns": "話題で新規がふえる → 来店 +{p}%",
    "jobs": "すぐ全役職に応募（腕の良い人が来やすい）",
    "tv_cm": "3か月、全国に流れる → 来店 +{p}%",
}
ADS_RUNNING = "開催中"
ADS_RUNNING_FOR = "実施中（あと{n}か月）"
ADS_AGAIN = "もう一度で決定"
ADS_DONE = "{name}を出した！"

# --- 店の評価カード（上の帯の★をタップ）-------------------------------------------
SCORE_TITLE = "店の評価"
SCORE_TABS = (("todo", "やること"), ("steps", "できること"), ("score", "評価"), ("numbers", "数字"), ("quotes", "迷言"))
# 口コミの名言・迷言（sim/quotes.py）
QUOTES = {
    "wallet": "ととのいすぎて財布を忘れた", "three_hours": "気づいたら3時間たっていた",
    "past_life": "水風呂で前世を思い出した", "live_here": "ここに住みたい。住所を教えて",
    "day_off": "会社を休んで来た。後悔はない", "kinder": "サウナのあと、人にやさしくなれた",
    "fan_life": "熱波師のうちわで人生が変わった", "chair": "イスから立てない。立ちたくない",
    "work_for_meal": "サ飯のために働いている", "no_towel": "タオルを忘れたのに幸せだった",
    "satori": "シングルで悟りを開いた", "bath_loop": "湯めぐりが終わらない。助けて",
    "hat": "ハットを買った。もう後戻りできない", "tent_smoke": "薪のにおいが服についた。うれしい",
    "queue_totonou": "行列で、ととのった気がした", "queue_hot": "サウナより行列のほうが熱い",
    "shoebox": "靴箱の前で人生を考えた", "floor": "床がぬるぬるで、冒険だった",
    "wallet_cold": "財布だけがととのわない", "stare": "常連の視線で水風呂より冷えた",
}
# 実績としばり（sim/achievements.py）: (名前, 条件)
ACHIEVEMENTS = {
    "first_hat": ("はじめてのハット", "ムシュランでハット1個"),
    "two_hats": ("ハットふたつの湯", "ムシュランでハット2個"),
    "three_hats": ("三つのハット", "ムシュランでハット3個"),
    "selected": ("今行くべき11施設", "ムシュランの11施設に選ばれる"),
    "top100": ("全国100位", "ムシュランで全国100位以内"),
    "master": ("名物熱波師", "熱波師のファンが300人"),
    "yumeguri": ("湯めぐり", "お風呂を3種類そろえる"),
    "incidents10": ("百戦錬磨", "珍客・ハプニングに10回対応"),
    "gambler": ("勝負師", "思いきった対応が当たる"),
    "decorator": ("飾りつけ名人", "飾りを6つ置く"),
    "quotes5": ("迷言コレクター", "迷言を5つ集める"),
    "ending": ("5年のれんを守る", "5年目のムシュランまで続ける"),
    "tv_cm": ("お茶の間デビュー", "テレビCMを流す"),
    "tv_cm_year": ("国民的サウナ", "テレビCMを1年流しつづける"),
    "no_water": ("水風呂なし", "水風呂なしでハットを取る"),
    "one_sauna": ("一室入魂", "サウナ室1つでハット2個"),
    "tiny": ("小さな名店", "6部屋以下でハットを取る"),
    "cheap": ("良心価格", "1年ずっと1,500円以下でハット"),
    "shark_hat": ("借金王", "まちかど金融に借りたままハット"),
    "tv_only": ("テレビっ子", "全サウナ室テレビでハット"),
    "no_loan": ("無借金経営", "一度も借りずに5年目を終える"),
}
ACH_TITLE = "実績"
ACH_COUNT = "{n} / {total}"
ACH_KIND = {"normal": "実績", "challenge": "しばり"}
ACH_CLOSE = "とじる"
MSG_ACHIEVEMENT = "実績「{name}」を達成！"
BTN_ACHIEVEMENTS = "実績"
QUOTES_TITLE = "お客さんの名言・迷言"
QUOTES_NONE = "まだない。お客さんがたまに、変な一言を残す"
QUOTES_SHARE = "シェア"
QUOTES_HINT = "タップでえらんで、シェアできる"
QUOTE_SHARE_TEXT = "『THE SAUNA』うちの店「{name}」に届いた口コミ：「{quote}」★{stars} #THESAUNA #サウナ"
MSG_QUOTE = "口コミ「{quote}」"
MSG_FULL_HOUSE = "満員御礼！ 店じゅうが大にぎわい"
TODO_NONE = "いまは とくになし。下の目標をめざそう"
STAR_TARGET = "いま ★{now} → 次の目標 ★{v}"
STAR_TARGET_UNLOCK = "いま ★{now} → ★{v}で{name}が建てられる"
PL_PROFIT_MARK = "━ 利益"
TODO_TITLES = {
    "minus": "「{name}」を直す（{v}）",
    "aspect": "{name}が{v}点（20点中）",
    "goal": "目標: {name}",
    "crowded": "{name}が混んでいる（{v}人待ち）",
    "want": "お客さんが欲しがっている: {name}",
}
TODO_GOAL_NOTE = "達成するとボーナスが出る"
TODO_CROWDED_NOTE = "広げるか、グレードを上げる"
NUMBERS = {  # 経営の数字（ラベル, 補足）
    "funds": ("手元の資金", ""), "profit": ("先月の利益", ""), "profit3": ("3か月の平均利益", ""),
    "per_day": ("1日の来店", "人"), "per_guest": ("客単価", "1人あたりの売上"),
    "regulars": ("常連の厚み", "満足した客がまた来る"), "price": ("入浴料 / 目安", ""),
    "utilities": ("先月の水道光熱費", ""), "loan": ("借入の残高", ""),
}
NUMBERS_NONE = "月末に出る"
SCORE_LAST = "第{n}回の発表の点"
SCORE_BEFORE = "発表前（11月に出る）"
SCORE_MINUS = "減点のもと"
SCORE_MINUS_NONE = "いまは とくになし"
SCORE_TAP = "項目をタップすると上げ方が出る"
SCORE_CLOSE = "とじる"
SCORE_HINTS = {  # 観点ごとの上げ方（2 行、1 行は全角 18 字まで）
    "heat": ("サウナ室を熱く（96℃以上も）", "ストーブを薪・大型ストーンに"),
    "cold": ("水風呂を冷たく（14℃以下）", "水風呂を広げてグレードを上げる"),
    "rest": ("休憩所を広げてイスをふやす", "屋外の外気浴は質が高い"),
    "bath": ("お風呂の種類をふやす", "湯温を客層に合わせる"),
    "food": ("食事処を建てる", "調理スタッフをやとって研修"),
    "goods": ("売店の品を切らさない（4品で満点）", "毎月の発注を入れると切れにくい"),
    "hosp": ("受付スタッフを育てる", "待たせない（受付・更衣室）"),
    "fun": ("ロウリュの間隔を短く", "熱波師イベント・休憩ラウンジ"),
    "place": ("清掃スタッフで汚れをへらす", "黙浴などのルールでマナー"),
    "character": ("ロウリュやテントなど看板設備", "96℃・14℃など攻めた設定"),
}
MINUS_LABELS = {  # 減点のもと（口コミの不満のほかに、いまの店の状態）
    "dirt_now": "店が汚れている", "worn": "設備が傷んでいる", "manners": "マナーが悪い",
}
MINUS_HINTS = {
    "crowded": ("部屋を広げる・グレードを上げる", "受付と更衣室もつまりやすい"),
    "pricey": ("入浴料を目安まで下げる", "設備をふやすと目安が上がる"),
    "dirty": ("清掃スタッフをやとう・育てる", "マナーが悪いと早く汚れる"),
    "dirt_now": ("清掃スタッフをやとう・育てる", "マナーが悪いと早く汚れる"),
    "sauna_cool": ("サウナ室を熱く", "部屋ごとに温度を変えられる"),
    "sauna_too_hot": ("サウナ室をぬるく", "ぬるい部屋を 1 つ用意する"),
    "water_warm": ("水風呂を冷たく", "チラー強化（グレード）も効く"),
    "water_too_cold": ("水風呂を少しぬるく", "ビギナーにはつめたすぎる"),
    "far": ("水風呂と休憩所をサウナの近くへ", "部屋は長押しで動かせる"),
    "few_baths": ("お風呂の種類をふやす", "露天・炭酸泉・ジェットバス"),
    "nothing_to_do": ("食事処・休憩ラウンジを建てる", "家族連れはとくに欲しがる"),
    "worn": ("傷んだ部屋を修繕する", "部屋をタップ →『修繕する』"),
    "manners": ("ルールで黙浴・巡回をする", "方針で客層をしぼる手も"),
}

# --- 思い出（これまでのお店）----------------------------------------------------
MEMORIES_BUTTON = "思い出"
MEMORIES_TITLE = "思い出のサウナ"
MEMORIES_EMPTY = "まだ思い出はない。お店をひらこう"
MEMORIES_CLOSE = "とじる"
MEMORIES_OPEN = "営業中"
MEMORIES_CLOSED = "閉店"
MEMORIES_BANKRUPT = "閉店（資金が尽きた）"
MEMORIES_WHERE = "{stage}・{year}年目 {season}"
MEMORIES_RANK = "ムシュラン 全国{rank}位"
MEMORIES_NO_RANK = "ムシュラン 発表まだ"
MEMORIES_SELECTED = "今行くべき11施設に選出"
MEMORIES_HATS = "ハット {n}個・部門賞 {a}"
MEMORIES_FUNDS = "資金 {funds}"
MEMORIES_PAGE = "{i} / {n}"
MEMORIES_ERASE = "けす"
MEMORIES_ERASE_CONFIRM = "もう一度タップすると、この思い出を消す"
MEMORIES_ERASE_LIVE = "いまあるお店の思い出は消せない"

# --- ライセンス -------------------------------------------------------------
LICENSES_TITLE = "ライセンス"
LICENSES_CLOSE = "とじる"
LICENSES_BUTTON = "ライセンス"
LICENSES_MISSING = "ライセンスの文が見つからない（assets/licenses.txt）"

# --- お店の名前 -------------------------------------------------------------
NAMING_TITLE = "お店の名前を決めよう"
NAMING_PLACE = "{stage}で開業"
NAMING_INPUT = "名前を入力"
NAMING_RANDOM = "おまかせ"
NAMING_START = "この名前で開店"
NAMING_PROMPT = "お店の名前（{n}字まで）"
NAMING_NOTE = "名前はあとで『経営』→『ブランド』でも変えられる"
NAMING_LOGO = (("mark", "マーク"), ("color", "色"))
NAMING_DROPPED = "使えない字をのぞいた"

# --- シェア -----------------------------------------------------------------
BTN_SHARE = "撮影してシェア"
PHOTO_SHOOT = "撮る"
PHOTO_BACK = "もどる"
PHOTO_BANNER = ("帯あり", "帯なし")
PHOTO_GUESTS = ("客あり", "客なし")
PHOTO_HINT = "指で動かす・2本指で拡大"
SHARE_NOTE = "お店の絵と成績を SNS に"
MSG_SHARED = "シェアの画面をひらいた"
MSG_SHARE_SAVED = "画像を保存した"
MSG_SHARE_FAILED = "シェアできなかった"
SHARE_RANK = "ムシュラン全国{rank}位"
SHARE_SELECTED = "（今行くべき11施設）"
SHARE_HATS = " ハット{n}個"
SHARE_RATING = "★{rating}"
SHARE_LINE = "{stage} {year}年目  {result}"
# 店の称号（sim/titles.py）: (称号, どうすると付くか)
TITLES = {
    "legend": ("今行くべき伝説の一軒", "ムシュランの11施設に選ばれた"),
    "survivor": ("なぜか潰れない店", "高利の借金を抱えて2年目"),
    "heat_hall": ("熱波の殿堂", "名物熱波師がいる"),
    "cold_demon": ("水風呂の鬼", "シングルか、深い井戸水の水風呂"),
    "silent": ("黙浴の聖地", "黙浴ルール・無音・マナー70以上"),
    "lone_cabin": ("孤高の薪小屋", "6部屋以下で薪ストーブ"),
    "yumeguri": ("湯めぐりの里", "お風呂が3種類"),
    "family": ("家族の楽園", "お風呂・食事処・休憩ラウンジ"),
    "gourmet": ("サ飯の名店", "ムシュランの食事の点が16点以上"),
    "merch": ("グッズ御殿", "ムシュランのグッズの点が16点以上"),
    "stylish": ("世界観の館", "店に合うテーマと飾り3つ"),
    "craftsman": ("こだわりの職人", "こだわりを5つ以上"),
    "queue": ("行列のできる店", "★4.0以上で話題"),
    "tv_room": ("テレビのあるサウナ", "サウナ室にテレビ"),
    "regulars": ("常連の集う湯", "常連が厚い"),
    "newcomer": ("街のサウナ小屋", "これからの店"),
}
TITLE_LABEL = "称号"
# 年間レポート（ムシュランの発表のあと）
REPORT_TITLE = "{name}　{year}年目のまとめ"
REPORT_ROWS = {
    "guests": ("来店", "{v:,}人"), "totonou": ("ととのった人", "{v:,}人"), "sales": ("売上", "{v}"),
    "profit": ("利益", "{v}"), "top_room": ("いちばん人気", "{v}"), "master": ("熱波師", "{v}"),
    "incidents": ("できごと", "{v}件"), "rank": ("ムシュラン", "{v}"),
}
REPORT_MASTER = "{name}（ファン{n}人）"
REPORT_NO_MASTER = "いない"
REPORT_RANK = "{total}点・全国{rank}位"
REPORT_SHARE = "シェア"
REPORT_SHARE_TEXT = "『THE SAUNA』{year}年目のまとめ。「{name}」は【{title}】 来店{guests:,}人・{rank} #THESAUNA #サウナ"
SHARE_TITLE = "【{title}】"
SHARE_TAG = "#THESAUNA"
SHARE_TEXT = "サウナ経営ゲーム『THE SAUNA』で「{name}」を経営中！ 称号は【{title}】 {stage}・{year}年目 {result} #THESAUNA #サウナ"
PACKS = {}  # 追加パックの名前（sim/location.PACKS と同じ id）
SELECT_BEST = "最高順位 {rank}位"
MSG_VIRAL = "SNSでバズった！"
MSG_TV_CM_SEEN = "{name}のテレビに、うちの店のCMが映った！"
STAFF_NO_APPLICANT = "今月は応募なし。宣伝の『求人広告』ですぐ来る"
STAFF_TURNOVER = "応募者は毎月入れかわる"
STAFF_NEEDS = {"restaurant": "食事処を建てると募集できる"}
SELECT_START = "ここではじめる"

WIN_TITLE = "人気ランキング 1位！"
WIN_SUB = "{business}部門"
WIN_CONTINUE = "つづける"
OVER_TITLE = "倒産してしまった…"
OVER_REASON = "資金のマイナスが{n}か月つづいた"
DEBT_TITLE = "資金がマイナス！"
DEBT_SUB = "あと{n}か月つづくと倒産する"
DEBT_ADVICE = ("銀行で借りる・入浴料を見直す", "人件費や広げすぎを見直す")
DEBT_BANK = "銀行へ"
DEBT_BADGE = "倒産まで あと{n}か月"
DEBT_BADGE_NOW = "資金マイナス！月末までに戻そう"
MSG_CASH_LOW = "資金が少ない。来月の支払いは{cost}"
OVER_SUB = "{year}年目 {season} / 最高 {rank}位"
OVER_RETRY = "はじめから"

# --- M6: タイトル・音・その他 -------------------------------------------
TITLE_SUB = "サウナ経営シミュレーション"
TITLE_CONTINUE = "つづきから"
TITLE_NEW = "はじめから"
TITLE_START = "はじめる"
TITLE_SLOTS = "お店をえらぶ"            # セーブがあるとき: 枠（3 つ）をえらぶ画面へ
SLOTS_TITLE = "どのお店であそぶ？"
SLOTS_EMPTY = "あき"
SLOTS_PLAY = "つづける"
SLOTS_CLOSE = "閉店する"
SLOTS_WHERE = "{stage}・{year}年目"
SLOTS_RANK = "全国{rank}位"
SLOTS_NO_RANK = "発表まだ"
SLOTS_HINT = "お店は3つまで残せる"
SLOTS_CONFIRM = "もう一度タップすると閉店する（思い出には残る）"
TITLE_SAUNA_TEMP = "SAUNA ROOM {v}℃"    # タイトルの表題欄
TITLE_WATER_TEMP = "COLD BATH  {v}℃"

TABS = ("料金・温度", "方針", "損益", "スタッフ", "銀行", "ブランド", "その他")

# --- M10・M11: 方針タブ ------------------------------------------------------
LEAN_LABEL = "客層"
LEAN_NAMES = ("ビギナー寄り", "ふつう", "ガチ勢寄り")   # 店の中身で決まる（Game.guest_lean）
HOURS_LABEL = "営業時間"
HOURS_NAMES = ("～22時", "～深夜2時", "24時間")
RULE_NAMES = {"sign": "マナー掲示", "patrol": "巡回", "silent": "黙浴ルール", "self_loyly": "セルフロウリュ"}
RULE_STATES = {"self_loyly": ("禁止", "許可")}  # ほかは (オフ, オン)
RULE_HINTS = {  # 右に出す、代わりに失うもの
    "sign": "雰囲気が少し下がる",
    "patrol": "清掃が遅くなる",
    "silent": "ビギナー・家族が窮屈",
    "self_loyly": "マナーが悪いと故障",
}
LEAN_HINTS = ("・宣伝が効く", "", "・高値も可")   # LEAN_NAMES のうしろに続ける
LEAN_PARTS = {"heat": "サウナ{v}℃", "cold": "水風呂{v}℃", "stove": "薪・石のストーブ", "loyly": "ロウリュ", "fans": "熱波師のファン",
              "mild": "スチーム・塩サウナ", "silent": "黙浴", "baths": "お風呂{v}種", "restaurant": "食事処", "lounge": "ラウンジ"}
LEAN_WHY = "{name}の理由: {parts}"
LEAN_WHY_NONE = "客層は、温度・設備・ルールで決まる"
HOURS_HINTS = ("", "仕事帰り増・給料割増", "仮眠代が入る・清掃できない")
MANNERS_LABEL = "マナー {v}"
GUESTS_OPEN = "客層を見る"
GUESTS_TITLE = {"last": "先月のお客さん 計{n:,}人", "now": "今月のお客さん（途中）計{n:,}人"}
GUESTS_EMPTY = "お客さんが帰ると、ここに内わけが出る"
GUESTS_VISITS = {"new": "新規", "repeat": "リピーター"}
FOCUS_REPEAT = "リピーター"
GUESTS_BACK = {"new": "また来たい {v}%（★{n}以上の人）", "repeat": "続けて来る {v}%（★{n}以上の人）"}
GUESTS_STARS = "★{v:.1f}"
MSG_STOVE = "{name}のストーブが故障 -{cost}"
MSG_NOISE = "近所から苦情 -{cost}"
BROKEN = "故障中"

# --- M12: サウナ室のつくり込み ---------------------------------------------
STOVE_NAMES = {"electric": "電気", "gas": "ガス", "wood": "薪", "stone": "大型ストーン", "boiler": "ボイラー"}
# 建てる一覧のジャンルのタブ
GENRES = {"all": "すべて", "warm": "サウナ", "water": "水風呂", "bath": "お風呂", "rest": "休憩", "shop": "お店", "look": "見た目"}
# 部屋をタップしたときの「いまの状況」の札
STATUS_NOW = "{a}/{b}人"
STATUS_BROKEN = "故障中"
STATUS_STOVE = "{name}ストーブ"
STATUS_LOYLY = "{m}分ごと"
STATUS_LOYLY_OFF = "ロウリュ なし"
STATUS_QUALITY = "質{v}"
STATUS_STYLE = "{part} {name}"
STATUS_ITEM_NONE = "{name}なし"
STOVE_HINTS = {"electric": "安い・壊れにくい", "gas": "光熱費安・ロウリュ不可", "wood": "質が高い・薪代",
               "stone": "ロウリュ最強・高い"}
CARD_TEMP_DOWN = "温度を下げる"
CARD_TEMP_UP = "温度を上げる"
CARD_TEMP = "{v}℃ → {n}℃"
CARD_STOVE = "ストーブ交換"
CARD_STOVE_NOW = "いま {name}"
CARD_STOVE_NEXT = "→{name}"
MSG_STOVE_SET = "{name}ストーブにした！"
CARD_CONVERT = "ロウリュ改修"
CARD_CONVERT_TO = "→{name}"
CONVERT_HINT = "ロウリュができる部屋に"
MSG_CONVERTED = "{name}に改修した！"

# --- M13: ロゴとグッズ -------------------------------------------------------
NAME_A = ("湖畔の", "街の", "森の", "黄金の", "真夜中の", "ととのい")
NAME_B = ("サウナ", "蒸し小屋", "湯", "サウナ道場", "ロウリュ館", "熱気堂")
LOGO_MARKS = ("炎", "ハット", "雪", "木", "波", "月")
LOGO_FRAMES = ("丸", "四角", "のれん")
BRAND_PARTS = (("mark", "マーク"), ("color", "色"), ("frame", "枠"), ("name_a", "店名 前"), ("name_b", "店名 後"))
GOODS_NAMES = {"hat": "サウナハット", "tshirt": "Tシャツ", "towel": "タオル", "sticker": "ステッカー"}
GOODS_OPEN = "仕入れ・売れ行き"
GOODS_TITLE = "グッズ"
GOODS_CHART_ON = "グラフ"
GOODS_CHART_OFF = "仕入れ"
GOODS_CHART_NOTE = "月ごとの売れた数（{n} か月。右はしの青は今月の途中）"
GOODS_CHART_SUM = "計 {n:,}個"
GOODS_CHART_LAST = "先月 {n:,}"
GOODS_CHART_BEST = "最高 {n:,}"
GOODS_CHART_PROFIT = "この間のもうけ +{profit}"
GOODS_CHART_EMPTY = "月が変わると、ここに棒がふえていく"
GOODS_APPEAL = "売れ行き {v}%"
GOODS_STORAGE = "保管 月{cost}"
GOODS_NO_SHOP = "売店を建てると、売れはじめる"
GOODS_FANS = {"hat": "サウナー・ガチ勢に人気", "tshirt": "家族・ビギナーに人気", "towel": "風呂好きに人気", "sticker": "もうけは小さい・歩く広告"}
GOODS_STOCK = "在庫{n}"
GOODS_ART_PRICE = "売値 ¥{price:,}"
GOODS_ART_BY = "{shop} の"
GOODS_ART_CLOSE = "タップでとじる"
GOODS_FULL = "在庫いっぱい"
GOODS_LOT_LABEL = "仕入れる量"
GOODS_LOTS = {"small": "少なめ", "normal": "ふつう", "large": "大量"}
GOODS_LOT_NOTES = {"small": "割高。余りにくい", "normal": "ふつうの値段", "large": "20%安い。余ると損"}
BTN_ORDER = "{n:,}個 {cost}"
BTN_AUTO_OFF = "毎月オフ"
GOODS_AUTO = {"low": "需要の80%", "same": "需要どおり", "high": "需要120%"}  # 毎月の発注のボタン。全角 5 字まで
GOODS_AUTO_NEXT = "来月 {n:,}個 {cost}"
GOODS_AUTO_NONE = "来月はとどかない"
GOODS_LAST = "¥{price:,} 先月{n:,}個"
GOODS_LAST_NONE = "¥{price:,} 先月は0個"
GOODS_MONTHS = "あと{v}か月ぶん"
GOODS_EMPTY = "品切れ！"
GOODS_SEASONAL = "4月に型落ち（あと{n}か月）"
GOODS_SEASONAL_OLD = "{n:,}個は4月に型落ち"   # 2 月・3 月: いまある今年度のぶん
GOODS_NEW = "新作（4月も売れる）"
GOODS_EMPTY_NEW = "品切れ！ 仕入れは新作"
GOODS_SPOIL = "月末に10%が期限切れ"
GOODS_MISSED = "先月の売り逃し {n:,}人（品切れ）"
GOODS_LAST_WANTED = "先月{n:,}個（需要{w:,}）"
GOODS_BRIEF = "在庫{n:,} 先月{sold:,}個"
GOODS_BRIEF_EMPTY = "品切れ"
MSG_SOLD_OUT = "{name}が売り切れた！"
MSG_SOLD_OUT_AUTO = "{name}が売り切れた（次は来月はじめにとどく）"
MSG_CLEARANCE = "型落ちのハットとTシャツを処分した（{cost}もどる）"
MSG_ORDERED = "{name}を発注した！"
MSG_ORDERED_NEW = "{name}の新作を発注した！ 4月も売れる"
MSG_AUTO_ON = "{name}: 毎月はじめに、先月の{mode}がとどく（在庫があっても）"
MSG_AUTO_OFF = "{name}の毎月の発注をやめた"
MSG_AUTO_ORDERED = "毎月の発注でグッズがとどいた（{cost}）"
MSG_AUTO_FAILED = "お金が足りず、毎月の発注ができなかった品がある"
MSG_GOODS_NO_SHOP = "売店を建てると、仕入れられる"
MSG_GOODS_REPORT = "先月は{name}が{n:,}個売れた（もうけ {profit}）"

# --- M15: ライバル店（名前は架空）-----------------------------------------------
RIVALS = {
    "saunaz": "渋谷SAUNAZ", "shuren": "サウナ修練場", "kaishin": "改新湯",
    "ozeki": "サウナ大関", "kashiya": "KASHIYA サウナ",
    "hotaru": "月野温泉 ホタルの湯", "yujiba": "The YUJIBA 竹川館", "tabijitaku": "タビジタクサウナ",
}
RIVAL_TAGS = {  # ライバルの特徴（比べ合いの画面の下に出す）
    "saunaz": "個性のちがうサウナ室がずらり。音と光の演出",
    "shuren": "熱さと熱波で鍛える道場。ストイックな常連",
    "kaishin": "壁画のデザイナーズ銭湯。軟水の水風呂",
    "ozeki": "相撲がテーマの大きなサウナ。熱とにぎわい",
    "kashiya": "菓子屋の横丁のそばの、小さなデザインサウナ",
    "hotaru": "森の中のかけ流しの温泉。露天と食事",
    "yujiba": "古い旅館を直した湯治場。泊まってととのう",
    "tabijitaku": "宿の小さなサウナ。湧き水の水風呂が自慢",
}
RIVAL_NEWS = {
    "renew": "{name}が設備を新しくした",
    "event": "{name}がイベント開催中…",
    "branch": "近くに{name}の2号店…",
    "poach": "{role}が{name}に引き抜かれた…",
}
RIVALS_TITLE = "ライバルとの比べ合い"
RIVALS_YOU = "あなた"
RIVALS_NOTE = "緑=勝ち　ピンク=負け"
OTHER_BGM = "音楽"
OTHER_SE = "効果音"
OTHER_AWAKE = "画面を消さない"  # 端末の自動スリープを止める
ON, OFF = "オン", "オフ"
BTN_TO_TITLE = "タイトルにもどる"
BTN_CONTACT = "LINEでお問い合わせ"  # LINE を開く（経営 → その他）
MSG_CONTACT = "LINEをひらく"
MSG_CONTACT_FAILED = "LINEをひらけなかった"
OTHER_NOTE = "あそんでいる間、自動でセーブする。"
RESUME = "タップでつづける"

# --- M9: ムシュラン -------------------------------------------------------
GAME_TITLE = "THE SAUNA"
BAR_DEADLINE = "ムシュランの発表 あと{n}回"
BAR_DEADLINE_LAST = "最後の審査の年！"
MSG_INSPECTOR = "…あの客、メモを取っていたような"
ASPECTS = {"heat": "熱", "cold": "冷", "rest": "休", "bath": "湯", "food": "食", "goods": "物",
           "hosp": "接客", "fun": "楽しさ", "place": "雰囲気", "character": "個性"}
ASPECTS_SHORT = dict(ASPECTS, hosp="接", fun="楽", place="雰", character="個")  # ライバルの表の見出し
AWARDS = {  # 部門賞（料理と映画の賞のもじり）
    "bib": "ビブ・ロウリュ",
    "stove": "ゴールデン・ストーブ賞",
    "cold": "金冷し賞",
    "towel": "ブルータオル賞",
    "bath": "名湯賞",
    "food": "金のおたま賞",
    "goods": "ナイス・グッズ賞",
    "hosp": "おもてなし賞",
    "fun": "エンタメ賞",
    "rookie": "新人賞",
}
AWARD_NOTES = {  # 部門賞: 何がほめられたか（発表の「部門賞」の画面。全角 14 字まで）
    "bib": "安いのに、しっかりいい店",
    "stove": "サウナ室の熱さがすばらしい",
    "cold": "水風呂の冷たさと質がいい",
    "towel": "清潔で、雰囲気がいい",
    "bath": "お風呂の種類と湯がいい",
    "food": "料理がおいしい",
    "goods": "グッズの品ぞろえがいい",
    "hosp": "接客が行き届いている",
    "fun": "ロウリュやイベントが楽しい",
    "rookie": "1年目から評判の店",
}
AWARDS_TITLE = "部門賞　{n}つ受賞！"
AWARDS_NOTE = "金色が ことしの受賞"
JUDGES = {  # ムシュランの審査員（実在のサウナ界の人のもじり。頭の字は得意な観点）
    "hot": "熱・ゆのみ万平",          # サウナ好きの芸人（全年齢向けなので、お酒を思わせる名前と言い回しは使わない）
    "totonoi": "休・ととのい親方",    # 「ととのう」を広めたプロデューサー
    "yu": "湯・ぬれタオルちゃん",     # 全国の温浴施設をめぐる伝道師
    "meshi": "食・ナカタカツオ先生",  # サウナの道を描いた漫画家
    "mono": "物・サファリ高梨",       # サウナ番組の顔の芸人。サウナグッズも手がける
}
SHIKISHI_FROM = {"influencer": "インフルエンサー", "tv": "テレビ番組"}  # 審査員は JUDGES の名前
MSG_SHIKISHI = "{who}のサイン色紙をもらった！受付にかざった"
JUDGE_COMMENTS = {  # 講評: (いちばん良い観点をほめる, 悪い観点に注文, ふつう)
    "high": {"heat": "熱は申し分ない", "cold": "水風呂は文句なし", "rest": "休憩所で深くととのえた",
             "bath": "湯めぐりが見事", "food": "サ飯が絶品", "goods": "グッズが欲しくなる",
             "hosp": "気配りが行き届く", "fun": "熱波に沸いた", "place": "清潔で静か"},
    "low": {"heat": "熱がもう一歩", "cold": "水風呂がぬるい", "rest": "休める場所が足りない",
            "bath": "お風呂がさびしい", "food": "料理がもう一歩", "goods": "売店がさびしい",
            "hosp": "待たされすぎた", "fun": "もうひと盛り上がり", "place": "混雑とマナーが気になる"},
    "none": {"heat": "サウナがないとは", "cold": "水風呂がほしい", "rest": "休む場所がほしい",
             "bath": "お風呂があれば推せた", "food": "食事処があれば推せた", "goods": "売店があれば推せた",
             "hosp": "", "fun": "", "place": ""},
    "mid": "悪くない。次に期待",
    "absent": "今年は来られなかった",
}
# 審査員ごとの口ぶり（講評）。{a} は観点の呼び名。なければ上の JUDGE_COMMENTS を使う
JUDGE_ASPECT = {"heat": "熱", "cold": "水風呂", "rest": "休憩所", "bath": "お風呂", "food": "サ飯", "goods": "グッズ",
                "hosp": "接客", "fun": "熱波", "place": "空気"}
JUDGE_VOICE = {
    "hot": {"high": "{a}最高！オロポがうまい", "low": "{a}がぬるい。オロポもぬるなる",
            "none": "{a}がない？帰って寝るわ", "mid": "ふつう。でも嫌いじゃない", "absent": "ロケで来られず。すまん"},
    "totonoi": {"high": "{a}で宇宙が見えた", "low": "{a}では、ととのえん",
                "none": "{a}なしでは語れん", "mid": "あと一歩で、ととのう", "absent": "サウナ旅に出ていた"},
    "yu": {"high": "{a}に感謝です～", "low": "{a}、もったいないです～",
           "none": "{a}があれば通います～", "mid": "のんびりできました～", "absent": "別の湯に寄り道を…"},
    "meshi": {"high": "{a}、マンガに描きたい", "low": "{a}はボツ。描き直し",
              "none": "{a}なしではコマが埋まらん", "mid": "ネームは通る。もう一声", "absent": "締め切りで来られず"},
    "mono": {"high": "{a}ええやん！番組で言うわ", "low": "{a}は、オチが弱いなあ",
             "none": "{a}ないんかい！", "mid": "ぼちぼちやな", "absent": "収録が押してもうて"},
}


def judge_words(judge, kind, key):
    """審査員の講評の一言（その人の口ぶりで）。"""
    voice = JUDGE_VOICE.get(judge, {}).get(kind)
    if voice:
        return voice.format(a=JUDGE_ASPECT.get(key, ""))
    return JUDGE_COMMENTS[kind] if kind in ("mid", "absent") else JUDGE_COMMENTS[kind][key]


CEREMONY_PANEL = "審査員の協議"
CEREMONY_MORE = "ほか{n}賞"
CEREMONY_PANEL_NOTE = "5人が推すハットの数の、まん中の数に決まる"
CEREMONY_TITLE = "第{n}回ムシュラン　11月11日 ととのいの日"
CEREMONY_TOTAL = "合計 {total}点"
CEREMONY_HATS = "ハット {n}個！"
CEREMONY_NO_HAT = "ハットなし"
CEREMONY_RANK = "全国 {rank}位 / 1.2万施設"
CEREMONY_SELECTED = "今行くべき11施設に選出！"
CEREMONY_NOT_SELECTED = "選出まで あと{n}施設"
CEREMONY_NO_AWARD = "部門賞なし"
# 受賞のお祝い（発表のくわしい表の前に出す）
TROPHY_HEAD = "第{n}回 11月11日 ととのいの日"
TROPHY_TITLES = {"selected": "ムシュラン 11施設に選出！", "hats": "ムシュラン ハット獲得！", "awards": "ムシュラン 部門賞！"}
TROPHY_FIRST = "はじめてのハット！"
TROPHY_MORE = "ハットが{n}個にふえた！"
TROPHY_KEEP = "ことしもハット{n}個！"
TROPHY_SCORE = "{total}点・全国{rank}位"
TROPHY_BONUS = "来年の来店 +{n}%・SNSで話題に"
TROPHY_NEXT = "くわしく見る"
ENDINGS = {  # (見出し, 一言)
    "legend": ("ハット3個 達成！", "あなたのサウナは、聖地になった"),
    "listed": ("ムシュラン選出", "今行くべき11施設に選ばれた"),
    "popular": ("街でいちばんの人気店", "賞より、のれんをくぐる人の数"),
    "local": ("みんなの町のサウナ", "賞はなくても、今日も客が来る"),
    "struggle": ("まだ道なかば", "ここから、もう一度"),
}
ENDING_HEAD = "5年間、おつかれさまでした"
ENDING_STATS = ("来たお客さん {v}万人", "ととのった人 {v}万人", "いちばんの点 {v}点", "5年の利益 {v}")
ENDING_NOTE = "5回目の発表が終わった。このまま続けられる"
