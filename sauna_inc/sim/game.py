"""店 1 つぶんの状態と、1 ティックの進行。Pyxel には依存しない。"""

import random

import const
from sim import business as biz
from sim import incidents
from sim import quotes
from sim import titles
from sim import economy as eco
from sim import facilities as fa
from sim import goals
from sim import judging
from sim import location as loc
from sim import review
from sim import rivals
from sim import sameshi
from sim.customer import Customer
from sim.world import World, room_side

SALES_KEYS = ("bath", "meal", "sameshi", "shop")  # 入浴料 / 食事（通常メニュー）/ サ飯 / 売店


def _step_value(value, rng, direction):
    low, high, step = rng
    return max(low, min(high, value + step * direction))


class Game:
    def __init__(self, seed=None, location="tokyo"):
        self.rng = random.Random(seed)
        self.location = location   # ステージ（sim/location.STAGES のキー）
        self.has_2f = False
        stage = loc.STAGES.get(location, {})  # 開業時の幅はステージごと（start。なければ const.START_WIDTH）
        self.lot_width = min(stage.get("start", const.START_WIDTH), stage.get("width", const.START_WIDTH))
        self.buzz = const.START_BUZZ          # SNS の話題
        self.regulars = loc.STAGES.get(location, {}).get("regulars", const.START_REGULARS)  # 常連
        self.month_served = 0    # 今月に帰った客（常連の計算用）
        self.month_happy = 0     # そのうち ★4 以上
        self.rank = const.START_RANK
        self.season_served = 0   # この季節に帰った客（ランキング用）
        self.season_happy = 0    # そのうち ★4 以上
        self.goal = 0            # sim/goals.GOALS の何番目に取り組んでいるか
        self.preopen = False     # 開店前（2 つめからの店）: 時間は止まっていて、部屋の移動はタダ。open_shop で開店
        self.won = False         # 1 位になったことがある
        self.boost = None        # 開催中のイベント {"name", "ticks", "arrival", "quality"}
        self.event_wait = 0      # 熱波師イベントをつぎに開けるまでの月数
        self.tick = 0            # 今月に入ってからのティック数
        self.month = 0           # 開業からの通算月（0 = 1 年目 春の 1 か月目）
        self.funds = const.START_FUNDS
        self.sauna_temp = const.START_SAUNA_TEMP  # 新しいサウナ室の温度（経営メニューでは全室まとめて変える）
        self.rooms = []          # 部屋の一覧（dict: id / kind / floor / x / y / w / d / level）
        self.next_id = 1
        # 開業時の間取りはステージごと（なければ const.START_ROOMS）。7 つ目があれば、部屋の設定の上書き（薪ストーブなど）
        for kind, floor, x, side, w, d, *more in loc.STAGES[location].get("rooms", const.START_ROOMS):
            self._add_room(kind, floor, x, side, w, d).update(more[0] if more else {})
        self.price = const.START_PRICE
        self.sauna_temp = const.START_SAUNA_TEMP
        self.water_temp = const.START_WATER_TEMP
        self.bath_temp = const.START_BATH_TEMP
        self.loyly = const.START_LOYLY        # const.LOYLY_MINUTES の何番目か
        self.reviews = []        # 直近の口コミ（★の数）
        self.review_keys = []    # 上と同じ順の、一言のキー
        self.sales = dict.fromkeys(SALES_KEYS, 0)  # 今月の売上
        self.history = []        # 過去の月の損益（新しいものが後ろ）
        self.staff = dict.fromkeys(const.STAFF_ROLES)
        self.staff["front"] = self._new_staff(1, loc.STAGES[location]["wage"])  # 時給
        self.candidates = {}
        self.loan = 0
        self.dirt = 0.0          # 汚れ 0〜100
        self.debt_months = 0     # 資金マイナスがつづいている月数
        self.hours = const.START_HOURS        # 営業時間（const.HOURS の何番目か）
        self.rules = dict(const.START_RULES)  # マナーのためのルール
        self.manners = const.START_MANNERS    # 店内の客のマナー（0〜100）
        self.brand = dict(const.START_BRAND, **loc.STAGES.get(location, {}).get("brand", {}))  # 店名とロゴ
        self.shop_name = ""  # 自分で入力したお店の名前（空なら brand の店名の前・後を使う）
        # お店ごとの印（思い出の一覧で同じお店をまとめる）。sim の乱数は使わない（同じ種なら同じ印）
        self.ads = {}  # 出している宣伝: キー → 残りの月数（const.ADS）
        self.unlocked = []  # 評判（★）で解放した施設（const.UNLOCK_RATING。下がっても解放のまま）
        self.items = []     # 買った小物（const.ITEMS）
        self.shark = 0      # まちかど金融（高利）の借金
        self.fans = 0.0     # 熱波師のファン（指名客の人数）
        self.guided = False        # 案内つきの店か（目標を進めるごとに、できることが増える。sim/goals.FEATURES）
        self.ever_loan = False     # 一度でも借りたか（しばり「借金なしで 5 年」用）
        self.shikishi = []         # もらったサイン色紙（"influencer" / "tv" / 審査員のキー）。受付にならぶ
        self.water_temps = {}      # 水風呂の、部屋ごとの温度 {部屋の id（文字）: ℃}。ない部屋は店の水温（water_temp）
        self.ever_tv_cm = False    # テレビ CM を流したことがあるか（実績用）
        self.tv_cm_streak = 0      # テレビ CM を流しつづけている月数（とぎれると 0）
        self.tv_cm_year = False    # テレビ CM を 12 か月つづけて流したことがあるか（実績用）
        self.quotes = []           # 口コミの名言・迷言 [キー, ★]（新しいものがうしろ）
        self.year_stats = self._new_year_stats()  # 今年度（発表から次の発表まで）の数。年間レポート用
        self.guest_stats = self._new_guest_stats()       # 今月帰った客の内わけ: 客層・慣れごとの [組の数, ★の合計]
        self.guest_stats_last = self._new_guest_stats()  # 先月のぶん（経営 → 方針 → 客層を見る）
        self.incident = None       # 対応を待っている珍客・ハプニング（sim/incidents のキー）。セーブしない
        self.incident_wait = 0     # 次のできごとまで空ける月数
        self.incident_log = []     # これまでの対応 [キー, 結果]（a / b / a_lucky / b_lucky）。実績・年間レポート用
        self.theme = loc.STAGES[location].get("theme", "standard")   # 内装のテーマ（const.THEMES）。山あいは丸太小屋から
        self.facade = "standard"  # 外観（const.FACADES）
        self.decor = []           # 飾り [{"kind", "floor", "x", "side"}]（1 列）
        self.styles = {}    # サウナ室のこだわり: 部屋の id（文字）→ {選び方: 選んだもの}（const.STYLES。ないものは標準）
        self.month_ads = 0  # 今月の広告費（払ったときに引いてある。決算に出す）
        self.store_id = f"{random.Random(None if seed is None else f'store-{seed}').getrandbits(48):012x}"
        self.stock = dict.fromkeys(const.GOODS_ORDER, 0)  # グッズの在庫
        self.stock_new = dict.fromkeys(const.GOODS_SEASONAL, 0)  # そのうち、来年度の新作（4 月に型落ちしない）
        self.goods_auto = dict.fromkeys(const.GOODS_ORDER, "")  # 毎月はじめの自動の発注（const.GOODS_AUTO の名前。"" は発注しない）
        self.goods_sold = 0      # 今月売れたグッズ（SNS の話題用）
        self.month_goods = 0     # 今月のグッズの仕入れ代（払ったときに引いてある。決算に出す。処分で戻ったぶんは引く）
        self.goods_month = dict.fromkeys(const.GOODS_ORDER, 0)  # 今月売れた数（品ごと）
        self.goods_last = dict.fromkeys(const.GOODS_ORDER, 0)   # 先月売れた数（品ごと）
        self.goods_missed = 0    # 今月、売店に何もなくて売り逃した人数
        self.goods_wanted = dict.fromkeys(const.GOODS_ORDER, 0)       # 今月ほしがられた数（品ごと。品切れで買えなかったぶんも数える）
        self.goods_wanted_last = dict.fromkeys(const.GOODS_ORDER, 0)  # 先月ほしがられた数（毎月の発注のもと）
        self.goods_total = dict.fromkeys(const.GOODS_ORDER, 0)  # これまでに売れた数（品ごと。身につけて来る客の多さ）
        self.goods_missed_last = 0
        self.goods_fill = [0, 0]  # 今年度（発表から次の発表まで）に [品をほしがった組の数, ほしい品が棚にあった組の数]。審査の「物」のもと
        self.goods_history = []  # 月ごとの売れた数（品ごと。新しい月がうしろ。const.GOODS_HISTORY か月ぶん）
        self.sameshi = []        # 開発したサ飯（sim/sameshi.py。2 品まで）
        self.month_repairs = 0   # 今月の修理代（故障。決算の「修繕費」に入る）
        self.rival_bonus = rivals.start_state(location)  # ライバルが設備を新しくして上がった点
        self.pressure = 1.0      # ライバルの 2 号店に取られて減った来店の倍率
        self.judgments = []      # ムシュランの発表の結果（年ごと。sim/judging.judge）
        self.visits = []         # 今年の覆面調査員の点
        self.fame = 1.0          # 受賞による来店の倍率（次の発表まで）
        self.ending = ""         # 出したエンディングのキー（まだなら空）
        self._schedule_inspections()
        self._refresh_candidates()
        # 開業時の入浴料は、そのステージでサウナーが納得する額（東京は高く、地方都市は安い）
        self.price = max(const.PRICE_RANGE[0], round(self.fair_price("sauner") / 100) * 100)
        self._reset_runtime()

    def _reset_runtime(self):
        """セーブしない部分（店内の客など）を作り直す。"""
        self.world = World(self.rooms, bool(self.stage.get("outdoor")), bool(self.stage.get("rooftop")), self.river())
        self._apply_items()
        self.customers = []
        self.events = []         # このティックに起きたこと。画面の演出用（step のたびに消える）
        self.action_events = []  # 建設などの操作で起きたこと。画面側が読んで消す
        self._in_step = False
        self._repeat_acc = 0.0   # リピーターの割合をためて、こえたら次の客をリピーターにする（乱数を使わない）
        self.stats = dict.fromkeys(("arrived", "served", "totonou", "skips") + biz.TYPES, 0)
        self._business = self.business

    # --- 暦 -----------------------------------------------------------
    @property
    def year(self):
        return self.month // 12 + 1

    @property
    def season(self):
        return (self.month % 12) // const.MONTHS_PER_SEASON

    # --- 店の数字 -----------------------------------------------------
    @property
    def guests(self):
        return len(self.customers)

    @property
    def rating(self):
        n = max(0, const.REVIEW_PRIOR - len(self.reviews))  # 開業時の仮の口コミは、実際の口コミで置きかわる
        return (const.START_RATING * n + sum(self.reviews)) / (n + len(self.reviews))

    @property
    def kinds(self):
        """建っている部屋の種類（部屋の数だけ。同じ種類が重なることもある）。"""
        return [r["kind"] for r in self.rooms]

    @property
    def levels(self):
        return [r["level"] for r in self.rooms]

    @property
    def business(self):
        return biz.business(self.kinds, self.has_2f)

    @property
    def rent(self):
        """月の家賃 = 基本（ロビー・廊下。建物の幅に比例）＋ 部屋のマス数 × マスあたり。広げるほど高くなる。"""
        # 更衣室は建物を横切るが、家賃はほかの部屋と同じ奥行きで数える（通路ぶんは基本の家賃に入っている）
        cells = sum(r["w"] * min(r["d"], const.ROOM_D) for r in self.rooms)
        base = self.stage["rent"] * self.width / self.stage["width"]
        return round(base / 1000) * 1000 + self.stage["rent_cell"] * cells

    @property
    def stage(self):
        return loc.STAGES[self.location]

    @property
    def width(self):
        """建物のいまの幅（マス）。増築で広がる。"""
        return self.lot_width

    @property
    def hall(self):
        """建物の右どなりに建て増した、名物の大きな部屋。なければ None。"""
        return next((r for r in self.rooms if fa.zone(r["kind"]) == "hall"), None)

    @property
    def full_width(self):
        """名物の部屋もふくめた、敷地の幅（マス）。画面で見せる範囲。"""
        hall = self.hall
        return self.width + (hall["w"] if hall else 0)

    @property
    def unlock_rating(self):
        """評判（★）で解放する施設 → 要る★。ほかのステージの名物設備は入れない。"""
        return {k: v for k, v in const.UNLOCK_RATING.items() if fa.landmark(k) in (None, self.location)}

    def extend_cost(self):
        """右へ EXTEND_STEP マス増築する費用。もう広げられなければ None。"""
        step = min(const.EXTEND_STEP, self.stage["width"] - self.lot_width)
        return None if step <= 0 else self.stage["extend"] * step

    def extend(self):
        """建物を右へ増築する。"""
        cost = self.extend_cost()
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        before = self.lot_width
        self.lot_width = min(self.stage["width"], self.lot_width + const.EXTEND_STEP)
        self._rooms_changed()
        self._emit(("extended", before, 0, self.lot_width))  # 画面の演出用（広がったところが光る）
        return True

    def channels(self):
        """集客の経路ごとの強さ（開業時のふつうの店で、どれもおよそ 1）。"""
        a, b = const.RATING_ARRIVAL
        power = {"walk": 1.0, "word": a + b * self.rating, "sns": self.buzz, "regular": self.regulars}
        k = self.ad_power()
        for key in self.ads:  # 出している宣伝の上乗せ
            for channel, mult in const.ADS[key].get("boost", {}).items():
                power[channel] *= 1 + (mult - 1) * k
        return power

    # --- 宣伝 ---------------------------------------------------------
    def ad_power(self):
        """宣伝の効き目の倍率。ビギナー寄りの店ほどよく効く。"""
        return self._by_lean(const.POLICY_ADS)

    def ad_cost(self, key):
        spec = const.ADS[key]
        if spec.get("flat"):
            return spec["cost"]
        return int(round(spec["cost"] * self.stage["price"] / 10_000) * 10_000)

    def can_run_ad(self, key):
        return key not in self.ads and self.funds >= self.ad_cost(key)

    def ad_effect(self, key):
        """その宣伝で、来店がおよそ何 % ふえるか（求人広告は 0）。ステージの集客の経路で効き方がちがう。"""
        spec, weights, power = const.ADS[key], self.stage["channels"], self.channels()
        reach = sum(weights[k] * power[k] for k in weights) or 1.0
        k = self.ad_power()
        gain = sum(weights[ch] * power[ch] * (m - 1) * k for ch, m in spec.get("boost", {}).items()
                   if key not in self.ads)
        gain += weights["sns"] * spec.get("buzz", 0) * k
        return round(100 * gain / reach)

    def is_crowded(self):
        """店が満員ぎみか（宣伝で客をふやしても、入れない客と不満がふえるだけ）。

        最近の口コミでいちばん多い不満が「混んでいる」か、この季節に満員であきらめた回数が客の 1 割を超えたとき。
        """
        served = self.stats["served"]
        return self.top_complaint() == "crowded" or (served >= 10 and self.stats["skips"] > 0.1 * served)

    def _tv_cm_on_air(self):
        """テレビ CM が流れているあいだ、サウナ室にテレビがあれば、うちの店の CM が映る（ニュースと、SNS の話題が少し）。"""
        room = next((r for r in self.rooms if self.style(r["id"]).get("sound") == "tv"), None)
        if room is None:
            return
        self.buzz = min(const.BUZZ_MAX, self.buzz + const.TV_CM_SEEN_BUZZ)
        self.events.append(("tv_cm_seen", room["id"], 0, 0))

    def run_ad(self, key):
        """宣伝を出す（お金はすぐ払う）。"""
        if not self.can_run_ad(key):
            return False
        spec, cost = const.ADS[key], self.ad_cost(key)
        self.funds -= cost
        self.month_ads += cost
        self.ads[key] = spec["months"]
        if key == "tv_cm":
            self.ever_tv_cm = True
            self._tv_cm_on_air()
        if "buzz" in spec:
            self.buzz = min(const.BUZZ_MAX, self.buzz + spec["buzz"] * self.ad_power())
        if "staff" in spec:  # 求人広告: すぐ全役職に応募が来る
            weights = [a + b for a, b in zip(self.stage["staff"], spec["staff"])]
            for role in const.STAFF_ROLES:
                if not self.staff[role]:
                    self.candidates[role] = self._applicants(role, weights, const.CANDIDATES_MAX)
        return True

    def boost_value(self, key):
        """開催中のイベントの効果。arrival は倍率、quality は上乗せ。"""
        if self.boost is None:
            return 1.0 if key == "arrival" else 0.0
        return self.boost[key]

    @property
    def bankrupt(self):
        return self.debt_months >= const.DEBT_MONTHS_LIMIT

    def guest_lean_parts(self):
        """客層のかたむきを作っているもの [(名前, 見せる値, 効き目)]。効き目がプラスはガチ勢寄り、マイナスはビギナー寄り。"""
        k, out = const.LEAN, []
        temps = [r["temp"] for r in self.rooms if r.get("temp") is not None and fa.fixed_temp(r["kind"]) is None]
        mild = len({r["kind"] for r in self.rooms if r["kind"] in fa.MILD_KINDS})
        if mild:  # スチーム・塩サウナ（低温で、ビギナーが入りやすい）
            out.append(("mild", mild, k["mild"] * mild))
        if temps:  # サウナ室の温度の平均（ぬるめの部屋もある店は、ビギナーも入りやすい）
            base, span, w = k["heat"]
            temp = round(sum(temps) / len(temps))
            out.append(("heat", temp, w * max(-1.0, min(1.0, (temp - base) / span))))
        if set(fa.WATER_KINDS) & set(self.kinds):  # いちばん冷たい水風呂
            base, span, w = k["cold"]
            temp = self.coldest_water()
            icy_base, icy_span, icy_w = k["icy"]  # 12℃ より下は、さらにガチ勢寄り（1 けたの水風呂）
            icy = icy_w * max(0.0, min(1.0, (icy_base - temp) / icy_span))
            out.append(("cold", temp, w * max(-1.0, min(1.0, (base - temp) / span)) + icy))
        if any(r.get("stove") in ("wood", "stone") for r in self.rooms):
            out.append(("stove", 0, k["stove"]))
        if "loyly" in self.kinds and self.staff["aufguss"]:
            out.append(("loyly", 0, k["loyly"] * self.loyly / (len(const.LOYLY_BONUS) - 1)))
            out.append(("fans", int(self.fans), k["fans"] * min(1.0, self.fans / const.FANS["star"])))
        if self.rules["silent"]:
            out.append(("silent", 0, k["silent"]))
        baths = len({r["kind"] for r in self.rooms if r["kind"] in fa.BATH_KINDS})
        if baths:
            out.append(("baths", baths, k["baths"] * min(baths, k["baths_max"])))
        for kind in ("restaurant", "lounge"):
            if kind in self.kinds:
                out.append((kind, 0, k[kind]))
        return [part for part in out if part[2]]

    def guest_lean(self):
        """客層のかたむき（-1 ビギナー寄り 〜 +1 ガチ勢寄り）。店の中身（温度・設備・ルール）で決まる。"""
        return max(-1.0, min(1.0, sum(w for _, _, w in self.guest_lean_parts())))

    def _by_lean(self, triple):
        """(ビギナー寄り, ふつう, ガチ勢寄り) の値から、いまのかたむきの値を取る。

        かたむきが const.LEAN_NAME までは「ふつう」のまま（どちらの設備もある店は、ふつうの客層）。そこから先で効きはじめる。
        """
        lean = self.guest_lean()
        a, b = (triple[1], triple[0]) if lean < 0 else (triple[1], triple[2])
        return a + (b - a) * max(0.0, abs(lean) - const.LEAN_NAME) / (1 - const.LEAN_NAME)

    def skill_mix(self):
        """来る客の慣れ（ビギナー / ふつう / ガチ勢）の割合。"""
        return [self._by_lean(col) for col in zip(*const.POLICY_SKILLS)]

    def demand(self):
        d = biz.demand(self.kinds, self.levels, self.price / self.stage["price"], self.has_2f)  # 相場で割り引いて比べる
        arrival, fair = self._by_lean(const.POLICY_ARRIVAL), self._by_lean(const.POLICY_FAIR)
        for ctype, factor in loc.mix(self.location).items():
            d[ctype] *= factor * arrival
            d[ctype] *= (const.HOURS_WORKER if ctype == "worker" else const.HOURS_OTHERS)[self.hours]
        # ガチ勢寄りの店は、サウナーが高い料金でも納得する（そのぶん来店も落ちにくい）
        d["sauner"] *= min(const.PRICE_FACTOR_MAX, fair ** const.PRICE_ELASTICITY)
        return d

    def fair_price(self, ctype):
        fair = biz.fair_price(self.kinds, self.levels, ctype) * self.stage["price"]
        return fair * self._by_lean(const.POLICY_FAIR) if ctype == "sauner" else fair

    def repeat_share(self):
        """来る客のうち、リピーターの割合（0〜1）: 来店のきっかけのうち、常連のぶん。

        新規は 通りすがり・口コミ・SNS で来る（宣伝で増える）。リピーターは、常連の厚み（regulars）が育つほど増える。
        """
        weights, power = self.stage["channels"], self.channels()
        reach = sum(weights[k] * power[k] for k in weights)
        return weights.get("regular", 0) * power["regular"] / reach if reach > 0 else 0.0

    def arrival_rate(self):
        weights, power = self.stage["channels"], self.channels()
        reach = sum(weights[k] * power[k] for k in weights)  # 店を知って来たくなる人の多さ
        rate = const.ARRIVAL_PER_TICK * reach * sum(self.demand().values())
        rate *= self.stage["season"][self.season]
        rate *= self.boost_value("arrival") * self.fame * self.pressure * (1 + self.fans_bonus())
        return rate * (const.FACADE_POINTS["arrival"] if self.facade_matches() else 1.0)

    def extra_price(self, fac):
        return fa.FACILITIES[fac.kind]["price"]

    # --- ブランド（店名・ロゴ・グッズ）-----------------------------------
    _BRAND_SIZES = {"mark": len(const.LOGO_MARKS), "color": len(const.LOGO_COLORS),
                    "frame": len(const.LOGO_FRAMES), "name_a": 6, "name_b": 6}

    def change_brand(self, part, direction):
        """ロゴ・店名の部品を 1 つ送る（ぐるっと回る）。店名の部品を変えたら、入力した名前はやめる。"""
        self.brand[part] = (self.brand[part] + direction) % self._BRAND_SIZES[part]
        if part in ("name_a", "name_b"):
            self.shop_name = ""

    @staticmethod
    def clean_name(name):
        """入力された名前を整える: 改行などをのぞき、前後の空白を取り、NAME_MAX 字まで。"""
        text = "".join(ch for ch in str(name or "") if ch.isprintable() or ch == "\u3000").strip()  # 全角の空白は残す
        return text[:const.NAME_MAX]

    def rename(self, name):
        """お店の名前を自分で決める。空なら店名の部品の名前にもどる。整えた名前を返す。"""
        self.shop_name = self.clean_name(name)
        return self.shop_name

    # --- グッズ（7-128）: まとめて仕入れて在庫を持つ。売値は相場で決まっていて、変えられない -------
    @staticmethod
    def _lot(item, size):
        """その量で仕入れる (個数, 1 個の値段)。"""
        _, units, price = next(row for row in const.GOODS_LOTS if row[0] == size)
        g = const.GOODS[item]
        return int(g["lot"] * units), int(round(g["cost"] * price))

    def order_units(self, item, size="normal"):
        return self._lot(item, size)[0]

    def order_cost(self, item, size="normal"):
        units, unit_cost = self._lot(item, size)
        if self.stock[item] + units > const.STOCK_MAX:
            return None
        return unit_cost * units

    def order(self, item, size="normal"):
        """グッズをまとめて発注する（すぐ届く）。size: 少なめ・ふつう・大量（const.GOODS_LOTS）。"""
        cost = self.order_cost(item, size)
        if cost is None or cost > self.funds:
            return False
        self.funds -= cost
        self.month_goods += cost
        self.stock[item] += self.order_units(item, size)
        if item in self.stock_new and self.new_season_goods():  # 年度替わりの前に仕入れたぶんは、来年度の新作
            self.stock_new[item] += self.order_units(item, size)
        return True

    @staticmethod
    def _unit_cost(item, units):
        """その個数をまとめて仕入れるときの 1 個の値段（多いほど安い。const.GOODS_LOTS の刻み）。"""
        g, price = const.GOODS[item], const.GOODS_LOTS[0][2]
        for _, size, mult in const.GOODS_LOTS:
            if units >= int(g["lot"] * size):
                price = mult
        return int(round(g["cost"] * price))

    def auto_units(self, item, mode=None):
        """毎月の発注でとどく個数: 先月ほしがられた数 × const.GOODS_AUTO の倍率（在庫の上限まで）。

        ほしがられた数は、売れた数に、品切れで買えなかったぶんを足したもの（売り切れた月のあとに、少ないまま続かないように）。
        先月だれもほしがらなければ、在庫が空のときだけ少なめの量。在庫があるなら、とどかない。
        """
        mode = self.goods_auto[item] if mode is None else mode
        mult = dict(const.GOODS_AUTO).get(mode)
        if mult is None:
            return 0
        sold = self.goods_wanted_last[item]
        if sold > 0:
            units = max(const.GROUP, int(round(sold * mult)))
        else:
            units = self.order_units(item, const.GOODS_LOTS[0][0]) if self.stock[item] == 0 else 0
        return max(0, min(units, const.STOCK_MAX - self.stock[item]))

    def auto_cost(self, item, mode=None):
        units = self.auto_units(item, mode)
        return units * self._unit_cost(item, units)

    def _auto_order(self, item):
        """その品の毎月の発注を 1 回ぶん行う。(払ったお金, できたか) を返す（とどく数が 0 なら (0, True)）。"""
        units = self.auto_units(item)
        if units == 0:
            return 0, True
        cost = units * self._unit_cost(item, units)
        if cost > self.funds:
            return 0, False
        self.funds -= cost
        self.month_goods += cost
        self.stock[item] += units
        if item in self.stock_new and self.new_season_goods():
            self.stock_new[item] += units
        return cost, True

    def set_goods_auto(self, item, mode):
        """毎月の自動の発注を決める。mode: 先月の 8 割・同じ・1.2 倍（const.GOODS_AUTO）。"" でやめる。

        在庫があっても、月のはじめに、先月売れた数に合わせた量がとどく。入れたときに在庫がなければ、その場で 1 回ぶん仕入れる。
        """
        if item not in self.goods_auto or mode not in ("",) + tuple(row[0] for row in const.GOODS_AUTO):
            return False
        self.goods_auto[item] = mode
        if mode and self.stock[item] == 0 and "shop" in self.kinds:
            self._auto_order(item)
        return True

    def _auto_orders(self):
        """月のはじめ: 自動の発注（在庫があっても、先月売れた数に合わせて仕入れる）。お金が足りない品はとばす。"""
        if "shop" not in self.kinds:
            return
        paid, failed = 0, 0
        for item in const.GOODS_ORDER:
            cost, ok = self._auto_order(item)
            paid += cost
            failed += not ok
        if paid:
            self.events.append(("auto_ordered", 0, 0, paid))
        if failed:
            self.events.append(("auto_order_failed", 0, 0, failed))

    def new_season_goods(self):
        """いま仕入れるハット・T シャツが、来年度の新作になるか（年度替わりの前の const.GOODS_NEW_MONTHS か月）。"""
        return 12 - self.month % 12 <= const.GOODS_NEW_MONTHS

    def goods_old(self, item):
        """4 月に型落ちする在庫の数（今年度のぶん。新作と、型落ちしない品は数えない）。"""
        return max(0, self.stock[item] - self.stock_new[item]) if item in self.stock_new else 0

    def goods_score(self, shelf=None):
        """審査の「物」の点（調査員が売店に寄ったとき）: 品ぞろえが 7 割、自分の店のグッズがあれば 3 割。

        品ぞろえは、今年度に「ほしい品が棚にあった」客の割合（1 年の品切れの少なさ）。調査員が来た日の棚だけでは決めない。
        まだほとんど売れていない店は、いまの棚（shelf。なければ在庫のある品の割合）で見る。
        """
        wanted, got = self.goods_fill
        if wanted >= const.GOODS_FILL_MIN:
            shelf = got / wanted
        elif shelf is None:
            shelf = len(self.in_stock()) / len(const.GOODS_ORDER)
        return round(const.ASPECT_MAX * (0.7 * shelf + 0.3 * (self.goods_kinds() >= 1)))

    def in_stock(self):
        """いま在庫のある品（品の順）。"""
        return [k for k in const.GOODS_ORDER if self.stock[k] > 0]

    def goods_margin(self, item):
        """その品が 1 個売れたときのもうけ（ふつうの量で仕入れたとして）。"""
        return const.GOODS[item]["price"] - const.GOODS[item]["cost"]

    def goods_months_left(self, item):
        """いまの在庫が、先月の売れ行きであと何か月もつか。先月売れていなければ None。"""
        sold = self.goods_last[item]
        return self.stock[item] / sold if sold > 0 else None

    @staticmethod
    def goods_like(item, customer):
        """その客が、その品をどれくらい好むか（えらぶときの重み）。"""
        likes = const.GOODS_LIKES[item]
        weight = likes.get(customer.ctype, likes["other"])
        if customer.skill == 2:
            weight *= likes.get("gachi", 1.0)
        elif customer.skill == 0:
            weight *= likes.get("beginner", 1.0)
        return weight

    def goods_appeal(self, customer=None):
        """売店に寄った客がグッズを買う確率（0〜1）。★・SNS の話題・熱波師のファンが多いほど高い。

        customer を渡すと、その人の買いやすさ（サウナーはよく買う）をふくめる。なければ店の売れ行き（画面に出す値）。
        """
        a = const.GOODS_APPEAL
        rating = max(0.0, min(1.0, (self.rating - a["rating_from"]) / a["rating_span"]))
        buzz = max(0.0, min(1.0, self.buzz / const.BUZZ_MAX))
        fans = max(0.0, min(1.0, self.fans / a["fans_full"])) if self.staff["aufguss"] else 0.0
        extra = 0.0
        if customer is not None and customer.ctype == "sauner":
            extra = a["gachi"] if customer.skill == 2 else a["sauner"]
        return min(1.0, a["base"] + a["rating"] * rating + a["buzz"] * buzz + a["fans"] * fans + extra)

    def goods_owners(self, item):
        """その品を身につけて来る客の割合（0〜const.GOODS_OWNERS["max"]）。これまでに売れた数で決まる。見た目だけ。"""
        o = const.GOODS_OWNERS
        return min(o["max"], o["max"] * self.goods_total[item] / o["full"])

    def goods_storage(self):
        """いまの在庫の保管代（月）。ステッカーはかさばらないので安い。"""
        return sum(const.GOODS[k].get("storage", const.STORAGE_PER_ITEM) * n for k, n in self.stock.items())

    def sell_goods(self, customer):
        """売店に寄った客が、在庫のある品を好みで 1 つ買う。買ったものを返す（なければ None）。

        買うかどうかは店の人気しだい（goods_appeal）。何も置いていなければ、売り逃しに数える。
        """
        if "shop" not in self.kinds or self.rng.random() >= self.goods_appeal(customer):
            return None
        want = self.rng.choices(const.GOODS_ORDER, [self.goods_like(k, customer) for k in const.GOODS_ORDER])[0]
        self.goods_wanted[want] += const.GROUP  # ほしかった品（なくても数える）
        items = self.in_stock()
        self.goods_fill[0] += 1
        self.goods_fill[1] += want in items
        if not items:
            self.goods_missed += const.GROUP
            return None
        # ほしい品がなければ、ある品から好みでえらぶ
        item = want if want in items else self.rng.choices(items, [self.goods_like(k, customer) for k in items])[0]
        units = min(self.stock[item], const.GROUP)  # グループの人数ぶん買う（在庫が足りなければあるだけ）
        self.stock[item] -= units
        if item in self.stock_new:  # 今年度のぶんから先に売れる
            self.stock_new[item] = min(self.stock_new[item], self.stock[item])
        self.goods_month[item] += units
        self.goods_total[item] += units
        self.goods_sold += units  # 身につけた人・貼った人は歩く広告
        self.pay(const.GOODS[item]["price"] * units, customer.x, customer.y, "shop", const.GOODS[item]["price"])
        if self.stock[item] == 0:
            self.events.append(("sold_out", 0, 0, item))
        return item

    def _close_goods(self):
        """月末: 売れた数をしめる。4 月はハットと T シャツが型落ち（仕入れ値の半分で処分）。そのあと、毎月の発注。"""
        if any(self.goods_month.values()):
            best = max(const.GOODS_ORDER, key=lambda k: self.goods_month[k] * self.goods_margin(k))
            self.events.append(("goods_report", self.goods_month[best], self.goods_month[best] * self.goods_margin(best), best))
        self.goods_last, self.goods_month = self.goods_month, dict.fromkeys(const.GOODS_ORDER, 0)
        self.goods_history = (self.goods_history + [dict(self.goods_last)])[-const.GOODS_HISTORY:]
        self.goods_missed_last, self.goods_missed = self.goods_missed, 0
        self.goods_wanted_last, self.goods_wanted = self.goods_wanted, dict.fromkeys(const.GOODS_ORDER, 0)
        for item, rate in const.GOODS_SPOIL.items():
            self.stock[item] -= int(self.stock[item] * rate)
        if self.month % 12 == 0:  # 年度替わり
            back = 0
            for item in const.GOODS_SEASONAL:  # 今年度のぶんだけ処分する。年度替わりの前に仕入れた新作は残る
                back += int(self.goods_old(item) * const.GOODS[item]["cost"] * const.GOODS_CLEARANCE)
                self.stock[item], self.stock_new[item] = self.stock_new[item], 0
            if back:
                self.funds += back
                self.month_goods -= back
                self.events.append(("clearance", 0, 0, back))
        self._auto_orders()

    # --- サ飯（sim/sameshi.py）-----------------------------------------
    def cook_level(self):
        s = self.staff["cook"]
        return s["level"] if s else 0

    def sameshi_slots(self):
        """いま持てるサ飯の数（調理のレベルで決まる。食事処がなければ 0）。"""
        if "restaurant" not in self.kinds:
            return 0
        k, level = const.SAMESHI, self.cook_level()
        return 2 if level >= k["second_level"] else (1 if level >= k["level"] else 0)

    def sameshi_extras_open(self):
        return self.cook_level() >= const.SAMESHI["extra_level"]

    def sameshi_cost(self):
        return int(round(const.SAMESHI["cost"] * self.stage["price"] / 10_000) * 10_000)

    def sameshi_block(self, slot, main, taste, extra="none"):
        """その枠にその品を開発できない理由（"restaurant" / "level" / "extra" / "same" / "funds"）。できるなら None。"""
        if "restaurant" not in self.kinds:
            return "restaurant"
        if (main not in const.SAMESHI_MAINS or taste not in const.SAMESHI_TASTES or extra not in const.SAMESHI_EXTRAS
                or not 0 <= slot <= len(self.sameshi) or slot >= self.sameshi_slots()):
            return "level"
        if extra != "none" and not self.sameshi_extras_open():
            return "extra"
        if any((d["main"], d["taste"], d["extra"]) == (main, taste, extra) for d in self.sameshi):
            return "same"
        if self.funds < self.sameshi_cost():
            return "funds"
        return None

    def develop_sameshi(self, slot, main, taste, extra="none"):
        """サ飯を開発する（slot 番目。もうあれば作り直しで、売れた数は 0 から）。"""
        if self.sameshi_block(slot, main, taste, extra):
            return False
        self.funds -= self.sameshi_cost()
        self.month_repairs += self.sameshi_cost()  # 決算では修繕費（設備）に入れる
        dish = sameshi.new(main, taste, extra)
        if slot < len(self.sameshi):
            self.sameshi[slot] = dish
        else:
            self.sameshi.append(dish)
        return True

    def rename_sameshi(self, slot, name):
        """サ飯の名前を自分で決める。空なら組み合わせの名前にもどる。"""
        text = self.clean_name(name)[:const.SAMESHI_NAME_MAX]
        self.sameshi[slot]["name"] = text
        return text

    def sameshi_power(self):
        """サ飯の出来（1.0）。調理スタッフがいない・レベルが足りないと、味が落ちる。"""
        return 1.0 if self.cook_level() >= const.SAMESHI["level"] else const.SAMESHI["weak"]

    def sameshi_draw(self, ctype):
        """その客層が食事処に寄る確率の倍率（相性のよいサ飯があると上がる。段階が上がるほど効く）。"""
        dish = sameshi.best(self.sameshi, ctype)
        if dish is None:
            return 1.0
        k = const.SAMESHI
        steps = len(k["stages"])
        return 1.0 + k["draw"] * sameshi.fit(dish, ctype) * (sameshi.stage(dish) + 1) / steps * self.sameshi_power()

    def sameshi_price(self, dish, fac=None):
        """サ飯 1 人前の値段（通常メニュー + 段階ごとの上乗せ）。"""
        base = self.extra_price(fac) if fac else fa.FACILITIES["restaurant"]["price"]
        return base + const.SAMESHI["premium"][sameshi.stage(dish)]

    def serve_sameshi(self, customer):
        """食事処に来た客が、サ飯を頼むか決める。頼んだ品を返す（頼まなければ None。通常メニューを食べる）。"""
        dish = sameshi.best(self.sameshi, customer.ctype)
        if dish is None:
            return None
        a, b = const.SAMESHI["order"]
        dish["seen"][customer.ctype] += const.GROUP
        if self.rng.random() >= (a + b * sameshi.fit(dish, customer.ctype)) * self.sameshi_power():
            return None
        before = sameshi.stage(dish)
        dish["sold"] += const.GROUP
        dish["month"] += const.GROUP
        dish["orders"][customer.ctype] += const.GROUP
        if sameshi.stage(dish) > before:
            self.events.append(("sameshi_stage", self.sameshi.index(dish), 0, sameshi.stage(dish)))
        return dish

    def sameshi_gain(self, dish, ctype):
        """サ飯を食べた客の、満足の上乗せの倍率（通常メニューの満足にかける）。"""
        return 1.0 + const.SAMESHI["gain"][sameshi.stage(dish)] * sameshi.fit(dish, ctype) * self.sameshi_power()

    def sameshi_judge(self, dish, ctype):
        """審査の「サ飯」の質にかける倍率。"""
        steps = len(const.SAMESHI["stages"])
        return 1.0 + (const.SAMESHI["judge"] * sameshi.fit(dish, ctype) * (sameshi.stage(dish) + 1) / steps
                      * self.sameshi_power())

    def _close_sameshi(self):
        """月末: サ飯の売れた数をしめる。"""
        for dish in self.sameshi:
            dish["last"], dish["month"] = dish["month"], 0

    def goods_kinds(self):
        """在庫のあるグッズの種類の数。"""
        return len(self.in_stock())

    def pay(self, amount, x, y, category, each=None):
        """売上を受け取る。amount: グループ（GROUP 人）全体の額。each: 1 人が払う額（画面の「＋¥800」に出す）。"""
        self.funds += amount
        self.sales[category] += amount
        self.events.append(("pay", x, y, amount if each is None else each))

    def admit_next(self, fac):
        """空いた席に、行列の先頭を入れる。"""
        while fac.queue:
            spot = fac.free_spot()
            if spot is None:
                return
            fac.queue.pop(0).enter(fac, spot)
            for position, waiting in enumerate(fac.queue):  # 行列を前に詰める
                waiting.move_in_queue(position)

    # --- スタッフの働きが効くところ -----------------------------------
    def skill(self, role):
        """その役職の実力（レベル × やる気による働き）。いなければ 0。"""
        s = self.staff[role]
        if not s:
            return 0.0
        a, b = const.MORALE_PERFORMANCE
        return s["level"] * (a + b * s["morale"] / 100)

    def trait(self, role):
        """その役職のスタッフの特徴（const.STAFF_TRAITS）。いない・特徴がなければ None。"""
        s = self.staff[role]
        return s.get("trait") if s else None

    def use_ticks(self, fac):
        ticks = fac.use_ticks
        if fac.group == "reception":
            skill = self.skill("front")
            a, b, low = const.RECEPTION_STAFF
            ticks *= max(low, a - b * skill) if skill else const.RECEPTION_NO_STAFF
            if self.trait("front") == "quick":
                ticks *= const.TRAIT["quick"]
        return max(1, round(ticks))

    def loyly_bonus(self):
        """ロウリュによるサウナの質の上乗せ（熱波師がいて、間隔が「なし」でないとき）。"""
        power = const.TRAIT["power"] if self.trait("aufguss") == "power" else 1.0
        return const.LOYLY_BONUS[self.loyly] * min(1.0, self.skill("aufguss") / 3) * power

    def aufguss_show(self):
        """アウフグースの盛り上がり（0〜1）: ロウリュの間隔の短さ × 熱波師の腕。熱波師がいなければ 0。"""
        if not self.staff["aufguss"]:
            return 0.0
        often = const.LOYLY_BONUS[self.loyly] / max(const.LOYLY_BONUS)
        return often * (0.4 + 0.6 * min(1.0, self.skill("aufguss") / 3))

    # --- サウナ室のこだわり ----------------------------------------------
    def style_parts(self, room_id):
        room = self.room(room_id)
        return const.STYLE_SETS.get(room["kind"], ()) if room else ()

    def style(self, room_id):
        """その部屋のこだわり {選び方: 選んだもの}（選んでいないところは標準）。"""
        mine = self.styles.get(str(room_id), {})
        return {part: mine.get(part, next(iter(const.STYLES[part]))) for part in self.style_parts(room_id)}

    def style_spec(self, room_id, part):
        """選んだもののききめ。熱波師がいない・腕が足りないあいだは、標準のものとして数える。"""
        spec = const.STYLES[part][self.style(room_id)[part]]
        if spec.get("level", 0) > self.staff_level("aufguss"):
            return next(iter(const.STYLES[part].values()))
        return spec

    def style_waiting(self, room_id, part):
        """選んだものが、熱波師の腕が足りなくて効いていないとき、要る Lv。効いていれば 0。"""
        need = const.STYLES[part][self.style(room_id)[part]].get("level", 0)
        return need if need > self.staff_level("aufguss") else 0

    def staff_level(self, role):
        s = self.staff[role]
        return s["level"] if s else 0

    def style_allowed(self, part, option):
        spec = const.STYLES[part][option]
        return (self.location in spec.get("stages", (self.location,))  # そのステージで選べる
                and spec.get("level", 0) <= self.staff_level("aufguss"))  # 熱波師の腕が足りる

    def style_choices(self, room_id, part):
        return [o for o in const.STYLES[part] if self.style_allowed(part, o)]

    def next_style(self, room_id, part):
        """選び方 part の、次の選択肢（ぐるっと回る）。"""
        options = self.style_choices(room_id, part)
        now = self.style(room_id)[part]
        return options[(options.index(now) + 1) % len(options)] if now in options else options[0]

    def style_cost(self, room_id, part, option):
        cost = const.STYLES[part][option]["cost"]
        room = self.room(room_id)
        if part in const.STYLE_AREA and room:  # 木・深さ・イスは広さに比例
            cost = cost * fa.area_ratio(room["kind"], room["w"], room["d"])
        return int(round(cost / 10_000) * 10_000)

    def set_style(self, room_id, part, option):
        room = self.room(room_id)
        if room is None or part not in self.style_parts(room_id) or option not in const.STYLES[part]:
            return False
        if not self.style_allowed(part, option):
            return False
        cost = self.style_cost(room_id, part, option)
        if self.funds < cost or self.style(room_id)[part] == option:
            return False
        self.funds -= cost
        self.month_repairs += cost  # 決算では修繕費（設備）に入れる
        self.styles.setdefault(str(room_id), {})[part] = option
        return True

    def style_reaction(self, room_id, customer):
        """そのサウナ室のこだわりで、そのお客さんが受ける (満足, 不満, 楽しさ)。"""
        tags = {f"skill{customer.skill}", customer.ctype}
        gain = pain = fun = 0.0
        for part in self.style_parts(room_id):
            spec = self.style_spec(room_id, part)
            if tags & set(spec.get("like", ())):
                gain += spec.get("gain", 0)
            if tags & set(spec.get("dislike", ())):
                pain += spec.get("pain", 0)
            fun = max(fun, spec.get("fun", 0.0))
        return gain, pain, fun

    def style_character(self):
        """こだわりの革新の点（部屋の種類ごとに、いちばん凝った部屋で数えて足す）。"""
        best = {}
        for room in self.rooms:
            parts = self.style_parts(room["id"])
            if parts:
                points = sum(self.style_spec(room["id"], p).get("character", 0) for p in parts)
                group = fa.FACILITIES[room["kind"]]["group"]
                best[group] = max(best.get(group, 0), points)
        return min(const.STYLE_CHARACTER_MAX, sum(best.values())) + (2 if self.star_master() else 0)

    # --- 熱波師のファン ----------------------------------------------------
    def fans_bonus(self):
        """ファン（指名客）による来店の上乗せ（割合）。"""
        if not self.staff["aufguss"]:
            return 0.0
        return min(const.FANS["max"], self.fans / 100 * const.FANS["per"])

    def star_master(self):
        return bool(self.staff["aufguss"]) and self.fans >= const.FANS["star"]

    def _fans_gain(self):
        """熱波師のファンが 1 か月にふえる数。熱波師かロウリュサウナがなければ None。"""
        loyly = next((r for r in self.rooms if r["kind"] == "loyly"), None)
        if not self.staff["aufguss"] or loyly is None:
            return None
        move = self.style_spec(loyly["id"], "move").get("fun", 0.0)
        gain = const.FANS["gain"] * (const.TRAIT["show"] if self.trait("aufguss") == "show" else 1.0)
        return gain * self.aufguss_show() * (1 + move)

    def fans_limit(self):
        """いまのやり方を続けたとき、ファンが落ち着く人数（ふえる数とへる数がつり合うところ）。"""
        gain = self._fans_gain()
        return 0 if gain is None else int(min(const.FANS["cap"], gain / const.FANS["decay"]))

    def fans_tips(self):
        """ファンをもっとふやせる手: loyly（ロウリュの回数）・train（研修）・move（技）。もう打ってある手は出さない。"""
        loyly = next((r for r in self.rooms if r["kind"] == "loyly"), None)
        if not self.staff["aufguss"] or loyly is None:
            return []
        tips = []
        if self.loyly < len(const.LOYLY_BONUS) - 1:
            tips.append("loyly")
        if self.skill("aufguss") < 3 and self.staff["aufguss"]["level"] < const.STAFF_MAX_LEVEL:
            tips.append("train")
        best = max(spec.get("fun", 0.0) for spec in const.STYLES["move"].values())
        if self.style_spec(loyly["id"], "move").get("fun", 0.0) < best:
            tips.append("move")
        return tips

    def _update_fans(self):
        before = self.fans
        gain = self._fans_gain()
        if gain is None:
            self.fans = 0.0
            return
        f = const.FANS
        self.fans = min(f["cap"], self.fans * (1 - f["decay"]) + gain)
        limit, edge = self.fans_limit(), 0.9
        ahead = [m for m in const.FANS_MILESTONES if m > limit]
        if ahead and self.fans_tips() and before < limit * edge <= self.fans:  # 次の節目に届かないまま頭打ち: 一度だけ知らせる
            self.events.append(("fans_stuck", 0, 0, limit))
        for mark in const.FANS_MILESTONES:
            if before < mark <= self.fans:
                self.events.append(("fans", 0, 0, mark))

    def rename_master(self, name):
        s = self.staff["aufguss"]
        if s:
            s["name"] = self.clean_name(name)

    def style_quality(self, fac):
        """こだわり（木・深さ・水・イス・景色など）による部屋の質の上乗せ。"""
        if fac.kind not in const.STYLE_SETS:
            return 0.0
        return sum(self.style_spec(fac.id, p).get("quality", 0.0) for p in self.style_parts(fac.id))

    def warm_quality(self, fac):
        stove = const.STOVE[fac.stove]
        base = fac.quality + stove["quality"]
        base += self.style_quality(fac)  # 木のこだわり
        if stove["keeper"] and not (self.staff["aufguss"] or self.staff["clean"]):
            base -= const.WOOD_NO_KEEPER  # 薪の世話をする人がいない
        if fac.kind == "theater":  # オートロウリュ: 熱波師がいなくても上乗せがある。いれば、腕のぶんまで上がる
            return base * (1 + max(const.THEATER_LOYLY, self.loyly_bonus() * stove["loyly"]))
        if fac.kind != "loyly":
            return base
        if stove["loyly"] == 0:  # ガスストーブではロウリュできない
            return base * const.LOYLY_NO_STAFF
        if not self.staff["aufguss"]:  # 熱波師がいなくても、セルフロウリュができれば質は落ちない
            return base * (1.0 if self.rules["self_loyly"] else const.LOYLY_NO_STAFF)
        return base * (1 + self.loyly_bonus() * stove["loyly"])

    def warm_match(self, fac, skill):
        """その慣れの客にとって、この部屋の温度がどれだけ好みに合うか（0〜1）。"""
        if fa.fixed_temp(fac.kind) is not None:  # スチーム・塩: 温度は決まっていて、慣れごとの合い方も決まっている
            return fa.FACILITIES[fac.kind]["match"][skill]
        return max(const.MIN_QUALITY, 1 - abs(fac.temp - const.PREF_SAUNA[skill]) / const.TEMP_SPAN_SAUNA)

    # --- サウナ室ごとの温度とストーブ -----------------------------------
    def water_temp_of(self, room_id):
        """その水風呂の温度（シングルはいつも SINGLE_TEMP。部屋ごとに決めていなければ、店の水温）。"""
        room = self.room(room_id)
        if room is not None and room["kind"] == "single":
            return const.SINGLE_TEMP
        if room is not None and room["kind"] == "pier":
            return const.PIER_TEMP
        return self.water_temps.get(str(room_id), self.water_temp)

    def coldest_water(self):
        """いちばん冷たい水風呂の温度（シングルをふくむ。水風呂がなければ、店の水温）。"""
        temps = [self.water_temp_of(r["id"]) for r in self.rooms if r["kind"] in fa.WATER_KINDS]
        return min(temps, default=self.water_temp)

    def change_room_temp(self, room_id, direction):
        room = self.room(room_id)
        if room is not None and room["kind"] == "water":  # 水風呂: 部屋ごとの水温
            new = _step_value(self.water_temp_of(room_id), const.WATER_RANGE, direction)
            if new == self.water_temp_of(room_id):
                return False
            self.water_temps[str(room_id)] = new
            return True
        if room is None or room["temp"] is None or fa.fixed_temp(room["kind"]) is not None:
            return False
        new = _step_value(room["temp"], const.SAUNA_RANGE, direction)
        if new == room["temp"]:
            return False
        room["temp"] = new
        self._rooms_changed()
        return True

    def next_stove(self, room_id):
        """入れかえ候補（いまの次の種類）。サウナ室でなければ None。"""
        room = self.room(room_id)
        if room is None or room["stove"] is None or room["stove"] not in const.STOVES or room["kind"] in ("tent", "theater"):
            return None  # テントは薪ストーブだけ。スチーム・塩はボイラーだけ
        return const.STOVES[(const.STOVES.index(room["stove"]) + 1) % len(const.STOVES)]

    def stove_cost(self, room_id, stove):
        room = self.room(room_id)
        return int(round(const.STOVE[stove]["cost"] * fa.area_ratio(room["kind"], room["w"], room["d"]) / 1000) * 1000)

    def set_stove(self, room_id, stove):
        room = self.room(room_id)
        if (room is None or room["stove"] not in const.STOVES or stove not in const.STOVES or stove == room["stove"]
                or room["kind"] == "tent"):
            return False
        cost = self.stove_cost(room_id, stove)
        if self.funds < cost:
            return False
        self.funds -= cost
        room["stove"] = stove
        self._rooms_changed()
        return True

    def meal_factor(self):
        none, a, b, top = const.COOK_GAIN
        skill = self.skill("cook")
        extra = sum(const.ITEMS[k].get("meal", 0.0) for k in self.items)  # サ飯のドリンクなど
        chef = const.TRAIT["chef"] if self.trait("cook") == "chef" else 0.0
        return (min(top, a + b * skill) if skill else none) + extra + chef

    # --- 設定 ---------------------------------------------------------
    def change(self, name, direction):
        """設定を 1 段階うごかす。name: price / sauna_temp / water_temp / bath_temp / loyly"""
        if name == "loyly":
            self.loyly = max(0, min(len(const.LOYLY_MINUTES) - 1, self.loyly + direction))
        elif name == "sauna_temp":  # 全室まとめて。部屋ごとの温度はそろう
            self.sauna_temp = _step_value(self.sauna_temp, const.SAUNA_RANGE, direction)
            for room in self.rooms:
                if room["temp"] is not None and fa.fixed_temp(room["kind"]) is None:
                    room["temp"] = self.sauna_temp
            self._rooms_changed()
        else:
            rng = {"price": const.PRICE_RANGE, "sauna_temp": const.SAUNA_RANGE,
                   "water_temp": const.WATER_RANGE, "bath_temp": const.BATH_RANGE}[name]
            setattr(self, name, _step_value(getattr(self, name), rng, direction))
            if name == "water_temp":  # 全室まとめて。部屋ごとの水温はそろう
                self.water_temps.clear()

    # --- スタッフ -----------------------------------------------------
    def _new_staff(self, level, ask, trait=None):
        staff = {"level": level, "wage": ask, "ask": ask, "morale": const.START_MORALE}
        if trait:
            staff["trait"] = trait
        return staff

    def _ask(self, level):
        """希望の時給。Lv1 はステージの時給の目安（東京が高い）。"""
        ask = (self.stage["wage"] + const.WAGE_LEVEL_STEP * (level - 1)) * self.rng.uniform(0.95, 1.08)
        return round(ask / const.WAGE_STEP) * const.WAGE_STEP

    def _refresh_candidates(self):
        """各役職の応募者を入れ替える（毎月）。人の集まりにくいステージでは、来ない月もある。"""
        first = self.goal <= goals.INDEX["cleaner"]  # 目標「清掃スタッフをやとおう」を終えるまで、清掃の応募は必ず来る
        for role in const.STAFF_ROLES:
            miss = self.rng.random() >= self.stage["applicant"] * const.HOURS_APPLICANT[self.hours]
            if miss and not (first and role == "clean"):
                self.candidates[role] = []
                continue
            n = 2 if self.rng.random() < const.CANDIDATE_SECOND else 1
            self.candidates[role] = self._applicants(role, self.stage["staff"], n)

    def _applicants(self, role, weights, n):
        """その役職の応募者 n 人（腕・希望の時給・特徴。特徴は重ならない）。"""
        n = min(n, const.CANDIDATES_MAX)
        if role == "aufguss":  # 熱波師は名前のある人が来る（特徴は人ごとに決まっている。2 人の特徴は重ならない）
            who = [self.rng.randrange(len(const.MASTER_TRAITS))]
            others = [i for i, tr in enumerate(const.MASTER_TRAITS) if tr != const.MASTER_TRAITS[who[0]]]
            who += self.rng.sample(others, n - 1)
            picks = [(const.MASTER_TRAITS[i], i) for i in who]
        else:
            faces = self.rng.sample(range(const.STAFF_FACES), n)  # 名前と顔（特徴とは別に決まる）
            picks = list(zip(self.rng.sample(const.STAFF_TRAITS[role], n), faces))
        out = []
        for trait, i in picks:
            level = self.rng.choices((1, 2, 3), weights)[0]
            out.append({"level": level, "ask": self._ask(level), "trait": trait, **({} if i is None else {"who": i})})
        return out

    def staff_monthly(self, hourly):
        """その時給の人を 1 つの役職に入れたときの、月の人件費（いまの営業時間で。雇う前に見せる）。"""
        return const.ROLE_CREW * eco.monthly_wage(hourly, self.hours)

    def can_recruit(self, role):
        """その役職を募集できるか（調理は、食事処が建ってから）。"""
        need = const.ROLE_NEEDS.get(role)
        return need is None or need in self.kinds

    def hire(self, role, index=0):
        """応募者（index 番目）を雇う。"""
        cands = self.candidates.get(role) or []
        if self.staff[role] or not 0 <= index < len(cands) or not self.can_recruit(role):
            return False
        cand = cands[index]
        self.staff[role] = self._new_staff(cand["level"], cand["ask"], cand.get("trait"))
        self.candidates[role] = []
        if role == "aufguss":  # 熱波師には呼び名がつく（あとで変えられる）
            who = cand.get("who")
            self.staff[role].update(nick=self.rng.randrange(1000) if who is None else who, name="")
            self.fans = 0.0
        elif cand.get("who") is not None:  # 受付・清掃・調理: 応募のときの名前と顔のまま
            self.staff[role]["nick"] = cand["who"]
        return True

    def fire(self, role):
        if not self.staff[role]:
            return False
        self.staff[role] = None
        return True

    def train_cost(self, role):
        s = self.staff[role]
        if not s or s["level"] >= const.STAFF_MAX_LEVEL:
            return None
        cost = const.TRAIN_COST_PER_LEVEL * s["level"]
        return round(cost * const.TRAIT["learner"]) if s.get("trait") == "learner" else cost

    def train(self, role):
        cost = self.train_cost(role)
        if cost is None or cost > self.funds:
            return False
        s = self.staff[role]
        self.funds -= cost
        s["level"] += 1
        s["ask"] += const.WAGE_LEVEL_STEP  # 腕が上がると希望の時給も上がる
        if role == "cook" and s["level"] in (const.SAMESHI["level"], const.SAMESHI["extra_level"],
                                             const.SAMESHI["second_level"]):
            self.action_events.append(("sameshi_open", 0, 0, s["level"]))  # サ飯でできることが増えた（時間が止まっていても知らせる）
        return True

    def change_wage(self, role, direction):
        s = self.staff[role]
        if s:
            s["wage"] = max(const.WAGE_STEP, s["wage"] + const.WAGE_STEP * direction)

    # --- 銀行 ---------------------------------------------------------
    def loan_limit(self):
        return eco.loan_limit(self)

    def borrow(self):
        if self.loan + const.LOAN_UNIT > self.loan_limit():
            return False
        self.loan += const.LOAN_UNIT
        self.funds += const.LOAN_UNIT
        self.ever_loan = True
        return True

    # --- まちかど金融（高利）------------------------------------------
    def bank_refuses(self):
        """銀行がもう貸さない（上限まで借りている）。"""
        return self.loan + const.LOAN_UNIT > self.loan_limit()

    def can_borrow_shark(self):
        return self.bank_refuses() and self.shark + const.SHARK["unit"] <= const.SHARK["limit"]

    def borrow_shark(self):
        if not self.can_borrow_shark():
            return False
        self.shark += const.SHARK["unit"]
        self.funds += const.SHARK["unit"]
        self.ever_loan = True
        return True

    def repay_shark(self):
        amount = min(const.SHARK["unit"], self.shark)
        if amount <= 0 or amount > self.funds:
            return False
        self.shark -= amount
        self.funds -= amount
        return True

    def repay(self):
        amount = min(const.LOAN_UNIT, self.loan)
        if amount <= 0 or amount > self.funds:
            return False
        self.loan -= amount
        self.funds -= amount
        return True

    # --- 部屋を置く・広げる・グレードを上げる・こわす -------------------------
    def room(self, room_id):
        return next((r for r in self.rooms if r["id"] == room_id), None)

    def room_at(self, floor, cx, cy):
        """マス (cx, cy) にある部屋。なければ None。"""
        for r in self.rooms:
            if r["floor"] == floor and r["x"] <= cx < r["x"] + r["w"] and r["y"] <= cy < r["y"] + r["d"]:
                return r
        return None

    @staticmethod
    def place_y(side, d):
        """部屋の上端の行。どの部屋も廊下に面するよう、奥行きから決まる。更衣室（"full"）は奥から手前まで。"""
        if side in ("full", "hall"):
            return 0
        top, bottom = const.ZONES[side]
        return bottom - d if side == "up" else top

    @property
    def gate(self):
        """更衣室の (左端, 右端) の列。ここより左がロビー、右が浴場。"""
        r = next((r for r in self.rooms if r["kind"] == "locker" and r["floor"] == 0), None)
        return (r["x"], r["x"] + r["w"]) if r else (0, 0)

    def is_open(self, floor, x, side):
        """そのマスが屋外（浴場の手前の列。2 階はベランダ）か。ビルの中の店（rooftop）は、屋上（2 階）のぜんぶ。"""
        if self.stage.get("rooftop"):
            return floor > 0
        return side == "down" and (floor > 0 or x >= self.gate[1])

    def spots(self, right=None):
        """1 階の地形: [(種類, 列, 左, 右)]（location の spots）。更衣室の右はし（right。なければいまの位置）から数える。"""
        right = self.gate[1] if right is None else right
        return [(art, side, right + a, max(right + a, self.width if b is None else min(self.width, right + b)))
                for art, side, a, b in self.stage.get("spots", ())]

    def river(self):
        """川の (左, 右) の列。川のないステージは None。"""
        return next(((x0, x1) for art, _, x0, x1 in self.spots() if art == "river"), None)

    def spot_ok(self, kind, floor, x, side, w, right=None):
        """地形にじゃまされずに置けるか。ボイラー室・森には何も置けない。川には水風呂だけ（川の幅におさまること）。"""
        if floor != 0:
            return True
        for art, sd, x0, x1 in self.spots(right):
            if side not in (sd, "full") or not (x < x1 and x0 < x + w):
                continue
            if not (art == "river" and kind == "water" and x0 <= x and x + w <= x1):
                return False
        return True

    def zone_ok(self, kind, floor, x, side, w, ignore=None):
        """その種類を、そこに置いてよいか（ロビー / 更衣室 / 浴場の屋内 / 屋外）。"""
        zone = fa.zone(kind)
        if zone == "gate":  # 更衣室: 1 階だけ。ロビーのものは左、浴場のものは右に残るように
            if floor != 0 or side != "full":
                return False
            for r in self.rooms:
                if r["floor"] != 0 or r["id"] == ignore:
                    continue
                if (r["x"] + r["w"] > x) if fa.zone(r["kind"]) == "front" else (r["x"] < x + w):
                    return False
                if not self.spot_ok(r["kind"], 0, r["x"], room_side(r), r["w"], x + w):
                    return False  # 更衣室を動かすと地形もずれる: いまある部屋が、ずれた地形に重なる
            return True
        if zone == "hall":  # 名物の大きな部屋: 増築を最後まで済ませた建物の、すぐ右どなり。1 店に 1 つ
            return (floor == 0 and side == "hall" and x == self.width == self.stage["width"]
                    and not any(fa.zone(r["kind"]) == "hall" and r["id"] != ignore for r in self.rooms))
        if side not in const.ZONES or not self.spot_ok(kind, floor, x, side, w):
            return False
        roof = self.stage.get("rooftop")
        yard = side == "down" and kind in self.stage.get("yard", ())  # 山あいの川の水風呂
        if floor > 0:  # 2 階: ぜんぶ浴場の続き。手前はベランダ（屋外）
            if zone == "front":
                return fa.upstairs(kind) and side == "up"
            if roof:  # 屋上: 奥も手前も屋外。屋外のものだけ
                return zone == "open"
            return (side == "down") == (zone == "open" or yard)
        left, right = self.gate
        if zone == "front":
            return x + w <= left
        if roof:  # ビルの 1 階: 手前の列も屋内。屋外のものは置けない
            return x >= right and zone != "open"
        return x >= right and (side == "down") == (zone == "open" or yard)

    def can_place(self, kind, floor, x, side, w, d, ignore=None):
        """その位置・大きさで置けるか（はみ出し・重なり・大きさの決まり・階）。kind が "decor" なら飾り（1 列）。"""
        (min_w, min_d), (max_w, max_d), _ = ((1, const.ROOM_D), (1, const.ROOM_D), None) if kind == "decor" \
            else fa.size_limits(kind)
        if side != (fa.room_side_of(kind) if kind != "decor" else None) and side not in const.ZONES:
            return False
        if not (min_w <= w <= max_w and min_d <= d <= max_d):
            return False
        limit = self.width + (w if kind != "decor" and fa.zone(kind) == "hall" else 0)  # 名物の部屋は建物の右どなり
        if x < 0 or x + w > limit or not 0 <= floor < (2 if self.has_2f else 1):
            return False
        if kind != "decor":
            if fa.landmark(kind) and any(r["kind"] == kind and r["id"] != ignore for r in self.rooms):
                return False  # 名物設備は 1 店に 1 つ
            if not self.zone_ok(kind, floor, x, side, w, ignore):
                return False
            if fa.outdoor_only(kind) and not (self.stage.get("outdoor") and floor == 0):
                return False  # テントサウナは自然の庭だけ
        elif not self.spot_ok(kind, floor, x, side, w):
            return False
        y = self.place_y(side, d)
        for r in self.rooms:
            if r["id"] == ignore or r["floor"] != floor:
                continue
            if x < r["x"] + r["w"] and r["x"] < x + w and y < r["y"] + r["d"] and r["y"] < y + d:
                return False
        for dec in getattr(self, "decor", ()):  # 飾りのある列
            if dec["floor"] == floor and side in (dec["side"], "full") and x <= dec["x"] < x + w:
                return False
        return True

    def _add_room(self, kind, floor, x, side, w, d, level=1):
        warm = fa.FACILITIES[kind]["group"] == "warm"  # サウナ室はストーブと温度を部屋ごとに持つ
        room = {"id": self.next_id, "kind": kind, "floor": floor, "x": x, "y": self.place_y(side, d),
                "w": w, "d": d, "level": level, "stove": fa.start_stove(kind) if warm else None,
                "temp": (fa.fixed_temp(kind) or self.sauna_temp) if warm else None, "wear": 0.0}
        self.next_id += 1
        self.rooms.append(room)
        return room

    # --- 小物 ---------------------------------------------------------
    def item_cost(self, key):
        """その小物の値段。買えない（もう買った・その部屋がない）なら None。"""
        spec = const.ITEMS.get(key)
        if spec is None or key in self.items or not set(spec["rooms"]) & set(self.kinds):
            return None
        return spec["cost"]

    def buy_item(self, key):
        cost = self.item_cost(key)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost  # 決算では修繕費（設備）に入れる
        self.items.append(key)
        self._apply_items()
        return True

    def item_points(self, aspect):
        """買った小物による、審査の観点の点（hosp / fun / place）。場には見た目（テーマ・外観・飾り）も入る。"""
        look = self.look_points() if aspect == "place" else 0.0
        return look + sum(const.ITEMS[k].get(aspect, 0.0) for k in self.items if set(const.ITEMS[k]["rooms"]) & set(self.kinds))

    def _apply_items(self):
        """小物による部屋の質の上乗せを、施設に写す。"""
        bonus = self.world.item_bonus
        bonus.clear()
        for key in self.items:
            for kind in const.ITEMS[key]["rooms"]:
                bonus[kind] = bonus.get(kind, 0.0) + const.ITEMS[key].get("quality", 0.0)

    # --- 見た目のこだわり（テーマ・外観・飾り）----------------------------
    def theme_cost(self, theme):
        spec = const.THEMES[theme]
        return spec["cost"] + spec["per_col"] * self.width if theme != self.theme else None

    def set_theme(self, theme):
        cost = self.theme_cost(theme) if theme in const.THEMES else None
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost
        self.theme = theme
        return True

    def theme_matches(self):
        return self.theme_matches_option(self.theme)

    def theme_matches_option(self, theme):
        """そのテーマが店に合っているか（こだわりや施設・ステージとそろっている）。"""
        styles = [self.style(r["id"]) for r in self.rooms if self.style_parts(r["id"])]
        picked = {(p, o) for st in styles for p, o in st.items()}
        return {
            "wa": bool(picked & {("wood", "hinoki"), ("view", "garden")}),
            "nordic": bool(picked & {("wood", "kelo"), ("aroma", "birch")}),
            "retro": "bath" in self.kinds,
            "industrial": self.location == "tokyo" or ("sound", "bgm") in picked,
            "cabin": self.location == "mountain" or "tent" in self.kinds,
        }.get(theme, False)

    def facade_cost(self, facade):
        return const.FACADES[facade]["cost"] if facade != self.facade else None

    def set_facade(self, facade):
        cost = self.facade_cost(facade) if facade in const.FACADES else None
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost
        self.facade = facade
        return True

    def facade_matches(self):
        return self.location in const.FACADES[self.facade]["stages"]

    def look_points(self):
        """見た目による「場」の点: テーマ・外観・飾り。"""
        points = 0.0
        if self.theme != "standard":
            points += const.THEME_POINTS["match" if self.theme_matches() else "plain"]
        if self.facade != "standard":
            points += const.FACADE_POINTS["match" if self.facade_matches() else "plain"]
        decor = sum(const.DECOR[d["kind"]]["place"] for d in self.decor)
        return points + min(const.DECOR_MAX, decor) + const.SHIKISHI_PLACE * len(self.shikishi)

    def _give_shikishi(self, key):
        """サイン色紙をもらう（同じ人からは 1 枚）。"""
        if key not in self.shikishi:
            self.shikishi.append(key)
            self._emit(("shikishi", 0, 0, key))

    def look_character(self):
        return const.THEME_POINTS["character"] if self.theme != "standard" and self.theme_matches() else 0

    def decor_at(self, floor, cx, cy):
        for i, d in enumerate(self.decor):
            top, bottom = const.ZONES[d["side"]]
            if d["floor"] == floor and d["x"] == cx and top <= cy < bottom:
                return i
        return None

    def can_decorate(self, floor, x, side, kind=None):
        """飾りを置けるか。浴場のもの（ハットかけ）は、更衣室より奥（2 階はどこでも）だけ。"""
        if const.DECOR.get(kind, {}).get("zone") == "bath" and floor == 0 and x < self.gate[1]:
            return False
        return self.can_place("decor", floor, x, side, 1, const.ROOM_D)

    def add_decor(self, kind, floor, x, side):
        spec = const.DECOR.get(kind)
        if spec is None or self.funds < spec["cost"] or not self.can_decorate(floor, x, side, kind):
            return False
        self.funds -= spec["cost"]
        self.month_repairs += spec["cost"]
        self.decor.append({"kind": kind, "floor": floor, "x": x, "side": side})
        return True

    def remove_decor(self, index):
        if not 0 <= index < len(self.decor):
            return False
        self.decor.pop(index)
        return True

    def buildable(self, kind):
        """このステージで建てられる種類か（テントサウナは屋外のあるステージだけ。評判で解放するものは解放後）。"""
        return (kind in fa.BUILDABLE and (not fa.outdoor_only(kind) or bool(self.stage.get("outdoor")))
                and fa.landmark(kind) in (None, self.location) and self.is_unlocked(kind))

    def floor_allows(self, kind, floor):
        """その種類を、その階に置けることがあるか。ビルの中の店（rooftop）は、屋外のものは屋上だけ、浴場の屋内のものは 1 階だけ。"""
        if fa.zone(kind) == "hall":  # 名物の大きな部屋は 1 階の右どなり
            return floor == 0
        if not self.stage.get("rooftop") or fa.zone(kind) in ("front", "gate"):
            return True
        return (fa.zone(kind) == "open") == (floor > 0)

    def is_unlocked(self, kind):
        return kind not in const.UNLOCK_RATING or kind in self.unlocked or kind in self.kinds

    def _check_unlocks(self):
        """★が上がったら、評判で解放する施設を解放する（月末）。"""
        for kind, need in self.unlock_rating.items():
            if kind not in self.unlocked and self.rating >= need:
                self.unlocked.append(kind)
                self.events.append(("unlock", 0, 0, kind))

    def build_cost(self, kind, w=None, d=None):
        dw, dd = fa.default_size(kind)
        return fa.build_cost(kind, w or dw, d or dd)

    def month_bill(self):
        """今月末に払う見こみ（内訳）。水道代と消耗品は、今月ここまでの客のぶん（月末までに増える）。"""
        costs = eco.monthly_costs(self)
        costs["repay"] = sum(eco.loan_payment(self.loan)) + sum(eco.shark_payment(self.shark))
        return costs

    RUNNING_KEYS = ("wages", "electric", "gas", "rent", "repair")  # 部屋を建てると毎月ふえる費用

    def running_cost(self, kind, w=None, d=None):
        """その部屋を建てると、毎月の費用（係の人件費・光熱費・家賃・保守）がいくら増えるか。"""
        dw, dd = fa.default_size(kind)
        before = eco.monthly_costs(self)
        next_id = self.next_id
        self._add_room(kind, 0, 0, "up", w or dw, d or dd)  # 仮に置いて、支出だけ数える（店には出さない）
        try:
            after = eco.monthly_costs(self)
        finally:
            self.rooms.pop()
            self.next_id = next_id
        return sum(after[k] - before[k] for k in self.RUNNING_KEYS)

    def change_running(self, room_id, action):
        """部屋に手を入れると、毎月の費用がいくら変わるか。action: upgrade / expand_w / stove / temp_up / temp_down。

        できない変更なら None。部屋を仮に変えて支出だけ数え、すぐもとに戻す（店には出さない）。
        """
        room = self.room(room_id)
        if room is None:
            return None
        keep = dict(room)
        if action == "upgrade":
            if self.upgrade_cost(room_id) is None:
                return None
            change = {"level": room["level"] + 1}
        elif action == "expand_w":
            new = self._expanded(room, "w")
            if new is None:
                return None
            change = {"x": new[0], "w": new[1], "d": new[2]}
        elif action == "stove":
            stove = self.next_stove(room_id)
            if stove is None:
                return None
            change = {"stove": stove}
        elif action == "convert":
            if room["kind"] not in fa.CONVERT:
                return None
            change = {"kind": fa.CONVERT[room["kind"]]}
        elif action in ("temp_up", "temp_down") and room["kind"] == "water":  # 水風呂の温度: 部屋の外（water_temps）に持つ
            key, had = str(room_id), self.water_temps.get(str(room_id))
            before = eco.monthly_costs(self)
            self.water_temps[key] = _step_value(self.water_temp_of(room_id), const.WATER_RANGE, 1 if action == "temp_up" else -1)
            try:
                after = eco.monthly_costs(self)
            finally:
                if had is None:
                    del self.water_temps[key]
                else:
                    self.water_temps[key] = had
            return sum(after[k] - before[k] for k in self.RUNNING_KEYS)
        elif action in ("temp_up", "temp_down") and room["temp"] is not None and fa.fixed_temp(room["kind"]) is None:
            change = {"temp": _step_value(room["temp"], const.SAUNA_RANGE, 1 if action == "temp_up" else -1)}
        else:
            return None
        before = eco.monthly_costs(self)
        room.update(change)
        try:
            after = eco.monthly_costs(self)
        finally:
            room.clear()
            room.update(keep)
        return sum(after[k] - before[k] for k in self.RUNNING_KEYS)

    def month_forecast(self):
        """月末の着地の見こみ（sim/economy.month_forecast）。"""
        return eco.month_forecast(self)

    def landing(self):
        """月末の着地のうち、自分のお金と言えるぶん。まちかど金融（高利）の借金は足りている数に入れない。

        銀行の借入は返済が毎月の支払いに入るので、そのまま資金として数える。
        """
        return self.month_forecast()["after"] - self.shark

    def short_after(self, cost, running=0):
        """いま cost を払い、毎月の費用が running 増えると、月末に足りなくなる額。足りるなら 0。"""
        return max(0, -(self.landing() - cost - running))

    def repay_monthly(self):
        """借入（銀行 ＋ まちかど金融）の毎月の返済と利息。借りていなければ 0。"""
        return sum(eco.loan_payment(self.loan)) + sum(eco.shark_payment(self.shark))

    def build(self, kind, floor, x, side, w=None, d=None):
        """部屋を建てる。建てた部屋の id、できなければ None。"""
        dw, dd = fa.default_size(kind)
        w, d = w or dw, d or dd
        cost = fa.build_cost(kind, w, d)
        if not self.buildable(kind) or self.funds < cost or not self.can_build_at(kind, floor, x, side, w, d):
            return None
        moved = []
        if not self.can_place(kind, floor, x, side, w, d):  # ロビーに足す: 更衣室と浴場を右へずらす
            moved = self._shift(self.gate[0], self.lobby_push(kind, floor, x, side, w, d))
        self.funds -= cost
        room = self._add_room(kind, floor, x, side, w, d)
        self._rooms_changed()
        self._emit(("built", room["id"], 0, kind))  # 画面の演出用（完成した部屋が光る）
        for r in moved:
            self._rewalk(self.world.by_id[r["id"]])
        return room["id"]

    def find_space(self, kind, floor=0, w=None, d=None, side=None):
        """建てられる場所 (x, side) を左から探す（自動プレイ・テスト用）。なければ None。"""
        dw, dd = fa.default_size(kind)
        for sd in ((side,) if side else ("up", "down")):
            for x in range(self.width):
                if self.can_place(kind, floor, x, sd, w or dw, d or dd):
                    return x, sd
        for sd in ((side,) if side else ("up", "down")):  # ロビーがいっぱいなら、更衣室と浴場を右へずらして足す
            for x in range(self.gate[0] + 1):
                if self.lobby_push(kind, floor, x, sd, w or dw, d or dd):
                    return x, sd
        return None

    def _expanded(self, room, axis):
        """広げた後の (x, w, d)。広げられなければ None。axis: "w"（横）/ "d"（奥）"""
        side = room_side(room)
        if axis == "d":  # 奥行きは決まっている（廊下から壁まで）
            return None
        else:  # まず右、だめなら左に 1 マス
            options = [(room["x"], room["w"] + 1, room["d"]), (room["x"] - 1, room["w"] + 1, room["d"])]
        for x, w, d in options:
            if self.can_place(room["kind"], room["floor"], x, side, w, d, ignore=room["id"]):
                return x, w, d
        # 更衣室と、更衣室のすぐ左のロビーの部屋: 右側をまるごと 1 列ずらして広げる
        right = room["x"] + room["w"]
        pushes = room["kind"] == "locker" or (room["floor"] == 0 and fa.zone(room["kind"]) == "front" and right == self.gate[0])
        if pushes and room["w"] < fa.size_limits(room["kind"])[1][0] and self._can_shift(right, 1):
            return room["x"], room["w"] + 1, room["d"]
        return None

    def expand_block(self, room_id):
        """横に広げられないわけ: "max"（いちばん広い）/ "blocked"（となりがふさがっている）。広げられるなら None。"""
        room = self.room(room_id)
        if room is None or self._expanded(room, "w") is not None:
            return None
        return "max" if room["w"] >= fa.size_limits(room["kind"])[1][0] else "blocked"

    def capacity_at(self, room_id, w):
        """その部屋の幅を w にしたときの定員。"""
        room = self.room(room_id)
        return fa.capacity(room["kind"], room["level"], w, room["d"])

    # --- 1 階の右側をまるごとずらす（更衣室を広げる・ロビーに部屋を足す）---------
    def _shifted(self, x):
        """列 x から右にある、1 階の部屋と飾り。"""
        return ([r for r in self.rooms if r["floor"] == 0 and r["x"] >= x and fa.zone(r["kind"]) != "hall"],
                [d for d in self.decor if d["floor"] == 0 and d["x"] >= x])

    def _can_shift(self, x, n):
        """列 x から右を n 列ずらせるか（建物の右はしに n 列の空きがある）。"""
        rooms, decor = self._shifted(x)
        return max([r["x"] + r["w"] for r in rooms] + [d["x"] + 1 for d in decor] + [x]) + n <= self.width

    def _shift(self, x, n):
        rooms, decor = self._shifted(x)
        for thing in rooms + decor:
            thing["x"] += n
        return rooms

    def lobby_push(self, kind, floor, x, side, w, d):
        """ロビーのものを更衣室にかかる位置に置くとき、更衣室と浴場を右へずらす列数。できなければ 0。

        ロビーがせまくても、建物の右はしに空きがあれば、売店や食堂を足せる。
        """
        left = self.gate[0]
        n = x + w - left
        if floor != 0 or side not in const.ZONES or kind == "reception" or fa.zone(kind) != "front" or not 0 < n <= w:
            return 0
        (min_w, min_d), (max_w, max_d), _ = fa.size_limits(kind)
        if x < 0 or not (min_w <= w <= max_w and min_d <= d <= max_d) or not self._can_shift(left, n):
            return 0
        if x < left and not self.can_place(kind, floor, x, side, left - x, d) and (
                left - x >= min_w or any(self.room_at(0, cx, const.ZONES[side][0]) or self.decor_at(
                    0, cx, const.ZONES[side][0]) is not None for cx in range(x, left))):
            return 0  # ロビーにかかる部分がふさがっている
        return n

    def flow_preview(self, kind, floor, x, w, ignore=None):
        """建てる・動かす前の動線の目安（world.flow_preview）: (相手の施設, 歩くマス, 動線の良さ) か None。"""
        return self.world.flow_preview(kind, floor, x, w, loc.stairs_x(self.width), ignore)

    def can_build_at(self, kind, floor, x, side, w, d):
        """そこに建てられるか（そのまま置けるか、更衣室と浴場を右へずらせば置ける）。"""
        return self.can_place(kind, floor, x, side, w, d) or self.lobby_push(kind, floor, x, side, w, d) > 0

    def expand_cost(self, room_id, axis):
        room = self.room(room_id)
        new = self._expanded(room, axis) if room else None
        if new is None:
            return None
        return fa.expand_cost(room["kind"], room["w"], room["d"], new[1], new[2])

    def expand(self, room_id, axis):
        cost = self.expand_cost(room_id, axis)
        if cost is None or self.funds < cost:
            return False
        room = self.room(room_id)
        side = room_side(room)
        new = self._expanded(room, axis)
        moved = []
        if not self.can_place(room["kind"], room["floor"], new[0], side, new[1], new[2], ignore=room_id):
            moved = self._shift(room["x"] + room["w"], 1)  # 右どなり（更衣室・浴場）を押す
        room["x"], room["w"], room["d"] = new
        room["y"] = self.place_y(side, room["d"])
        self.funds -= cost
        self._rooms_changed()
        for r in moved:
            self._rewalk(self.world.by_id[r["id"]])
        self.admit_next(self.world.by_id[room_id])  # 増えた席に、待っている客を入れる
        self._emit(("built", room_id, 0, room["kind"]))
        return True

    def can_shrink(self, room_id):
        """その部屋を横に 1 マスせまくできるか（受付はそのまま。いちばんせまい幅まで）。"""
        room = self.room(room_id)
        return bool(room) and room["kind"] != "reception" and room["w"] > fa.size_limits(room["kind"])[0][0]

    def shrink(self, room_id):
        """部屋を横に 1 マスせまくする（右はしをけずる。お金は戻らない）。広げすぎて、となりに建てられないときに。"""
        if not self.can_shrink(room_id):
            return False
        room = self.room(room_id)
        room["w"] -= 1
        moved = []
        if room["kind"] == "locker":  # 更衣室のすぐ右は浴場: すき間ができないように、右側を 1 列つめる
            moved = self._shift(room["x"] + room["w"] + 1, -1)
        self._rooms_changed()
        for r in moved:
            self._rewalk(self.world.by_id[r["id"]])
        return True

    def move_cost(self, room_id):
        """部屋を動かす工事費。受付は 1 階のまま。"""
        room = self.room(room_id)
        if room is None:
            return None
        if self.preopen and room["kind"] not in const.PREOPEN_PAID:  # 開店前の間取り直しはタダ
            return 0
        cost = fa.build_cost(room["kind"], room["w"], room["d"]) * const.MOVE_COST_RATE
        return max(const.MOVE_COST_MIN, int(round(cost / 10_000) * 10_000))

    def open_shop(self):
        """開店する（開店前を終える）。ここから時間が進み、移動に工事費がかかる。"""
        self.preopen = False

    def can_move(self, room_id, x, side):
        """その部屋を、同じ階の (x, side) に動かせるか（大きさはそのまま）。"""
        room = self.room(room_id)
        if room is None:
            return False
        return self.can_place(room["kind"], room["floor"], x, side, room["w"], room["d"], ignore=room_id)

    def move_room(self, room_id, x, side):
        """部屋を動かす（大きさ・グレード・傷みはそのまま）。使っていた客は、そのまま次へ進む。"""
        cost = self.move_cost(room_id)
        room = self.room(room_id)
        if cost is None or self.funds < cost or not self.can_move(room_id, x, side):
            return False
        if room["x"] == x and room["y"] == self.place_y(side, room["d"]):
            return False  # 動いていない
        fac = self.world.by_id[room_id]
        room["x"], room["y"] = x, self.place_y(side, room["d"])
        self.funds -= cost
        self._rooms_changed()
        self._rewalk(fac)
        return True

    def _rewalk(self, fac):
        """動いた部屋の中の客・並んでいた客は、動かした先へ歩き直す（同じ工程をやり直す。受付を飛ばさない）。"""
        users = [cu for cu in self.customers if cu.facility is fac and cu.state != "leave"]
        fac.occupants = [None] * len(fac.occupants)
        fac.queue.clear()
        for cu in users:
            cu.facility = cu.spot = None
            cu.next_step(self)

    def convert_cost(self, room_id):
        """改修（ドライサウナ → ロウリュサウナ）の費用。改修できない部屋なら None。"""
        room = self.room(room_id)
        return fa.convert_cost(room["kind"], room["w"], room["d"], room["level"]) if room else None

    def convert(self, room_id):
        """部屋を改修する。広さ・グレード・ストーブ・温度・こだわりはそのまま、種類だけ変わる。"""
        cost = self.convert_cost(room_id)
        if cost is None or self.funds < cost:
            return False
        room = self.room(room_id)
        self.funds -= cost
        room["kind"] = fa.CONVERT[room["kind"]]
        self._rooms_changed()
        self._emit(("built", room_id, 0, room["kind"]))
        return True

    def upgrade_cost(self, room_id):
        room = self.room(room_id)
        return fa.upgrade_cost(room["kind"], room["level"]) if room else None

    def upgrade(self, room_id):
        cost = self.upgrade_cost(room_id)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.room(room_id)["level"] += 1
        self._rooms_changed()
        self._emit(("built", room_id, 0, self.room(room_id)["kind"]))
        self.admit_next(self.world.by_id[room_id])
        return True

    # --- 修繕 ----------------------------------------------------------
    def repair_cost(self, room_id):
        """傷みを 0 に戻す費用（いまの大きさで建てたときの費用の REPAIR_RATE）。傷んでいなければ None。"""
        room = self.room(room_id)
        if room is None or room["wear"] < 1:
            return None
        build = fa.build_cost(room["kind"], room["w"], room["d"]) or fa.FACILITIES[room["kind"]]["up_cost"]
        return int(round(build * const.REPAIR_RATE / 10_000) * 10_000)

    def repair(self, room_id):
        cost = self.repair_cost(room_id)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost
        self.room(room_id)["wear"] = 0.0
        self._rooms_changed()
        return True

    def _wear_rooms(self):
        """月末: 部屋は年月と使われた回数で傷む。傷みが進むと、ときどき故障する。"""
        threshold, scale = const.WEAR_BREAK
        for room in self.rooms:
            fac = self.world.by_id[room["id"]]
            room["wear"] = round(min(100.0, room["wear"] + const.WEAR_PER_MONTH + const.WEAR_PER_USE * fac.uses), 1)
            fac.uses = 0
            if not fac.broken and self.rng.random() < max(0.0, room["wear"] - threshold) / scale:
                build = fa.build_cost(room["kind"], room["w"], room["d"]) or fa.FACILITIES[room["kind"]]["up_cost"]
                cost = int(round(build * const.WEAR_REPAIR_COST / 10_000) * 10_000)
                self.funds -= cost
                self.month_repairs += cost
                fac.broken = const.REPAIR_TICKS
                self.events.append(("worn", room["id"], 0, cost))
        self._rooms_changed()

    def demolish(self, room_id):
        room = self.room(room_id)
        if room is None or room["kind"] in ("reception", "locker"):  # 受付と更衣室はこわせない
            return False
        self.rooms.remove(room)
        self._rooms_changed()
        return True

    # --- 研修: 水風呂を自分で建ててもらう ---------------------------------
    def start_water(self):
        """開業時の間取りにある水風呂の場所 (階, 列, 上か下か, 幅, 奥行き)。1 つでなければ None。"""
        spots = [tuple(r[1:6]) for r in self.stage.get("rooms", const.START_ROOMS) if r[0] == "water"]
        return spots[0] if len(spots) == 1 else None

    def lend_water(self):
        """研修のはじめ: 開業時の水風呂をいったん取りのぞき、工事費を資金にもどす。取りのぞいたら True。"""
        spot = self.start_water()
        if spot is None:
            return False
        floor, x, side, w, d = spot
        room = next((r for r in self.rooms if r["kind"] == "water" and r["floor"] == floor and r["x"] == x
                     and room_side(r) == side and (r["w"], r["d"]) == (w, d)), None)
        if room is None or not self.demolish(room["id"]):
            return False
        self.funds += fa.build_cost("water", w, d)
        return True

    def return_water(self):
        """研修を水風呂の前でやめた: もとの場所に建てなおす（工事費をはらう）。建てたら True。"""
        spot = self.start_water()
        if spot is None or {"water", "single"} & set(self.kinds):
            return False
        floor, x, side, w, d = spot
        return self.build("water", floor, x, side, w, d) is not None

    def buy_second_floor(self):
        if self.has_2f or self.funds < const.SECOND_FLOOR_COST:
            return False
        self.funds -= const.SECOND_FLOOR_COST
        self.has_2f = True
        self._rooms_changed()  # 2 階ができると業態が変わることがある
        self._emit(("floor2", 0, 0, 0))  # 画面の演出用（2 階のふちが光って、紙ふぶき）
        return True

    # --- イベント -----------------------------------------------------
    def can_hold_event(self):
        return (self.boost is None and self.event_wait == 0 and self.staff["aufguss"] is not None
                and self.funds >= const.AUFGUSS_EVENT["cost"])

    def hold_event(self):
        """熱波師イベントを開く（1 か月、来店とサウナの質が上がる）。"""
        if not self.can_hold_event():
            return False
        ev = const.AUFGUSS_EVENT
        self.funds -= ev["cost"]
        self.event_wait = ev["cooldown"]
        self._start_boost("aufguss", ev["arrival"], ev["quality"])
        return True

    def _emit(self, event):
        """できごとを画面側に伝える。step の外（操作）で起きたものは、次の step で消えない側に入れる。"""
        (self.events if self._in_step else self.action_events).append(event)

    def _start_boost(self, name, arrival, quality=0.0):
        self.boost = {"name": name, "ticks": const.EVENT_TICKS, "arrival": arrival, "quality": quality}
        self.buzz = min(const.BUZZ_MAX, self.buzz + const.BUZZ_EVENT.get(name, 0.0))
        self._emit(("event", 0, 0, name))

    @staticmethod
    def _new_year_stats():
        return {"guests": 0, "sales": 0, "profit": 0, "totonou": 0, "months": 0, "incidents": 0, "max_price": 0,
                "rooms": {}}

    GUEST_KEYS = tuple(const.CUSTOMER) + tuple(f"skill{i}" for i in range(len(const.POLICY_SKILLS[0]))) + ("new", "repeat")

    @classmethod
    def _new_guest_stats(cls):
        return {k: [0, 0, 0] for k in cls.GUEST_KEYS}  # [組の数, ★の合計, また来たいと思った組の数]

    def guest_report(self):
        """どんなお客さんが多かったか。先月のぶん（まだなければ、今月のここまで）。

        {"month": "last" か "now", "total": 人数, "types": [(客層, 人数, 割合, ★の平均)], "skills": [(慣れの番号, …)],
         "visits": [("new" か "repeat", 人数, 割合, ★の平均, また来たいと思った割合)]}。多い順ではなく、決まった順。
        """
        month = "last" if any(e[0] for e in self.guest_stats_last.values()) else "now"
        stats = self.guest_stats_last if month == "last" else self.guest_stats
        total = sum(stats[k][0] for k in const.CUSTOMER)

        def row(name, key):
            n, stars, _ = stats[key]
            return name, n * const.GROUP, (n / total if total else 0.0), (stars / n if n else 0.0)
        return {"month": month, "total": total * const.GROUP,
                "types": [row(k, k) for k in const.CUSTOMER],
                "skills": [row(i, f"skill{i}") for i in range(len(const.POLICY_SKILLS[0]))],
                "visits": [row(k, k) + (stats[k][2] / stats[k][0] if stats[k][0] else 0.0,) for k in ("new", "repeat")]}

    def year_report(self):
        """今年度のまとめ（年間レポート）。発表のときに judgments に残す。"""
        ys = self.year_stats
        rooms = {k: v for k, v in ys["rooms"].items() if k not in ("reception", "locker", "wash")}  # 通り道はのぞく
        s = self.staff["aufguss"]
        return {
            "guests": ys["guests"], "sales": ys["sales"], "profit": ys["profit"], "totonou": ys["totonou"] * const.GROUP,
            "top_room": max(rooms, key=rooms.get) if rooms else None,
            "incidents": ys["incidents"], "fans": int(self.fans) if s else 0,
            "master": [s.get("nick", 0), s.get("name", "")] if s else None,
            "title": titles.title(self), "rating": round(self.rating, 1), "rooms": len(self.rooms),
            "max_price": max(ys["max_price"], self.price),
        }

    def _maybe_incident(self):
        """月の初めに、たまに珍客かハプニング。対応を選ぶまで self.incident に置く。"""
        if self.incident_wait:
            self.incident_wait -= 1
            return
        if self.incident or self.month < incidents.FIRST_MONTH or self.rng.random() >= incidents.CHANCE:
            return
        seen = {k for k, _ in self.incident_log[-4:]}  # 同じものが続かないように
        pool = [k for k in incidents.eligible(self) if k not in seen] or incidents.eligible(self)
        self.incident = self.rng.choice(pool)
        self.events.append(("incident", 0, 0, self.incident))

    def resolve_incident(self, choice):
        """対応（0 か 1）を選ぶ。結果のキー（a / b / a_lucky / b_lucky）を返す。"""
        key, self.incident = self.incident, None
        if key is None or choice not in (0, 1):
            return None
        option = incidents.INCIDENTS[key]["options"][choice]
        result = "ab"[choice]
        effects = option
        if "luck" in option and self.rng.random() < option["luck"][0]:
            effects, result = option["luck"][1], result + "_lucky"
        incidents.apply(self, effects)
        self.incident_wait = incidents.WAIT
        self.year_stats["incidents"] += 1
        self.incident_log = (self.incident_log + [[key, result]])[-60:]
        if choice == 0 and key in const.SHIKISHI_GUESTS:  # 招いた・取材を受けた: 色紙を置いていってくれる
            self._give_shikishi(const.SHIKISHI_GUESTS[key])
        return result

    def _random_event(self):
        """月の初めに、たまに起きること。"""
        self._maybe_incident()
        self._stove_breakdowns()
        self._rival_moves()
        nc = const.NOISE_COMPLAINT
        if self.hours == 2 and self.location in nc["stages"] and self.rng.random() < nc["chance"]:
            self.funds -= nc["cost"]  # 24 時間営業の音で、近所から苦情
            self.events.append(("noise", 0, 0, nc["cost"]))
        r = self.rng.random()
        if self.boost is None and self.season == 3 and r < self.stage["snow"]:
            self._start_boost("snow", const.SNOW["arrival"])
        elif self.boost is None and self.season == 3 and r < const.COLD_WAVE["chance"]:
            self._start_boost("cold_wave", const.COLD_WAVE["arrival"])
        elif self.boost is None and self.rating >= const.TV_SHOW["rating"] and r < const.TV_SHOW["chance"]:
            self._start_boost("tv", const.TV_SHOW["arrival"])
        elif self.rng.random() < const.BREAKDOWN["chance"]:
            b = const.BREAKDOWN
            cost = int(max(b["low"], min(b["high"], self.funds * b["share"])))
            self.funds -= cost
            self.month_repairs += cost
            self.events.append(("breakdown", 0, 0, cost))

    # --- ランキングと目標 ---------------------------------------------
    def score(self):
        """ランキングの点（0〜100）。★評価・さばいた客の数・満足した客の割合から出す。"""
        w_rating, w_volume, w_happy = const.RANK_WEIGHTS
        happy = self.season_happy / self.season_served if self.season_served else 0
        return (w_rating * (self.rating - 1) / 4
                + w_volume * min(1.0, self.season_served / const.RANK_VOLUME)
                + w_happy * happy)

    def _close_season(self):
        score = self.score()
        step = (const.RIVAL_TOP - const.RIVAL_BOTTOM) / (const.START_RANK - 2)
        ahead = sum(const.RIVAL_TOP - i * step > score for i in range(const.START_RANK - 1))
        old, self.rank = self.rank, 1 + ahead
        self.season_served = self.season_happy = 0
        self.events.append(("rank", old, self.rank, self.business))
        if self.rank == 1 and not self.won:
            self.won = True
            self.events.append(("win", 0, 0, self.business))

    def check_goal(self):
        goal = goals.current(self)
        if goal and goal[1](self):
            self.goal += 1
            self.funds += goal[2]
            self._emit(("goal", 0, 0, goal[0]))

    def _rooms_changed(self):
        self.world.river = self.river()  # 更衣室が動くと、地形（川）もずれる
        for fac in self.world.sync(self.rooms):
            for cu in self.customers:
                if cu.facility is fac:
                    cu.evict(self)
        for fac in self.world.by_id.values():  # せまくして席がなくなった客: 不満なしで次へ
            for cu in fac.displaced:
                if cu.facility is fac:
                    cu.evict(self)
            fac.displaced = []
        if self.business != self._business:
            self._business = self.business
            self._emit(("business", 0, 0, self._business))

    # --- ムシュラン -----------------------------------------------------
    @property
    def years_left(self):
        """エンディングまでに残っている発表の回数（今年の分を含む）。"""
        return max(0, const.DEADLINE_YEARS - len(self.judgments))

    @property
    def best_hats(self):
        return max((r["hats"] for r in self.judgments), default=0)

    def _schedule_inspections(self):
        """次の発表までに調査員が来る月を決め、今月来るなら時刻も決める。

        いまの月から、発表の 2 か月前まで（行列で長居しても、発表までに帰って協議できるように）。
        """
        now = self.month % 12
        span = (const.JUDGING_MONTH - now - 1) % 12 + 1  # 発表までの月数（今月を含む）
        cycle = [(now + i) % 12 for i in range(max(1, span - const.INSPECTOR_MARGIN))]
        months = self.rng.sample(cycle, min(len(cycle), const.INSPECTOR_VISITS))
        months.sort(key=cycle.index)
        order = list(judging.JUDGE_KEYS)
        self.rng.shuffle(order)
        self.inspections = months
        self.inspection_order = order  # その月に来る審査員（inspections と同じ順）
        self._plan_inspector()

    def _plan_inspector(self):
        due = self.month % 12 in self.inspections
        self.inspector_tick = self.rng.randrange(const.TICKS_PER_MONTH // 2) if due else -1

    def _close_year(self):
        """11 月「ととのいの日」: ムシュランの発表。5 回目のあとにエンディング。"""
        for cu in self.customers:  # まだ店にいる審査員は、ここまでの体験で採点に入れる（回る場所の多い店で、発表に間に合わないことがある）
            if cu.inspector and not getattr(cu, "judged", False):
                self.visits.append(judging.visit(cu, self))
                cu.judged = True  # 帰るときに、来年のぶんとして数え直さない
        result = judging.judge(self, self.visits)
        result["rivals"] = rivals.results(self.location, result["year"], self.rival_bonus)
        result["report"] = self.year_report()
        self.year_stats = self._new_year_stats()
        self.goods_fill = [0, 0]
        for cu in self.customers:
            cu.counter = self.year_stats["rooms"]
        self.judgments.append(result)
        for p in result["panel"]:  # ハットをすすめてくれた審査員は、色紙も書いてくれる
            if p["hats"] >= 1:
                self._give_shikishi(p["judge"])
        self.fame = judging.fame(result)
        self.buzz = min(const.BUZZ_MAX, self.buzz + const.BUZZ_PER_HAT * result["hats"]
                        + const.BUZZ_PER_AWARD * len(result["awards"]))
        self.visits = []
        self.events.append(("judging", 0, 0, len(self.judgments) - 1))
        if not self.ending and len(self.judgments) >= const.DEADLINE_YEARS:
            self.ending = judging.ending(self.judgments, self.funds)
            self.events.append(("ending", 0, 0, self.ending))
        self._schedule_inspections()

    # --- 進行 ---------------------------------------------------------
    def step(self):
        """1 ティック進める。月が替わったら True を返す。"""
        self.events.clear()
        if self.preopen:  # 開店前は時間が進まない
            return False
        self._in_step = True
        try:
            return self._step()
        finally:
            self._in_step = False

    def _step(self):
        if self.tick == self.inspector_tick:  # 審査員は満員でも入ってくる
            month = self.month % 12
            order = getattr(self, "inspection_order", list(judging.JUDGE_KEYS))
            judge = order[self.inspections.index(month) % len(order)] if month in self.inspections else order[0]
            self._arrive(inspector=judge)
        elif len(self.customers) < const.MAX_GUESTS and self.rng.random() < self.arrival_rate():
            self._arrive()
        for customer in self.customers:
            customer.update(self)
        if any(cu.done for cu in self.customers):
            for cu in self.customers:
                if cu.done:
                    self._review(cu)
            self.customers = [cu for cu in self.customers if not cu.done]
        a, b = const.DIRT_DECAY
        cleaning = (a + b * self.skill("clean")) * const.HOURS_CLEANING[self.hours]
        if self.trait("clean") == "thorough":
            cleaning *= const.TRAIT["thorough"]
        if self.rules["patrol"]:  # 巡回にまわるぶん、掃除が遅くなる
            cleaning *= const.PATROL_CLEANING
        self.dirt = max(0.0, self.dirt - cleaning)
        self._update_manners()
        for fac in self.world.facilities:
            if fac.broken:
                fac.broken -= 1
        if self.boost is not None:
            self.boost["ticks"] -= 1
            if self.boost["ticks"] <= 0:
                self.boost = None
        if self.tick % const.GOAL_CHECK_TICKS == 0:
            self.check_goal()

        self.tick += 1
        if self.tick < const.TICKS_PER_MONTH:
            return False
        self.tick = 0
        self.month += 1
        self._close_month()
        if self.month % const.MONTHS_PER_SEASON == 0:
            self._close_season()
        if self.month % 12 == const.JUDGING_MONTH:
            self._close_year()
        else:
            self._plan_inspector()
        self.event_wait = max(0, self.event_wait - 1)
        self._random_event()
        return True

    def _arrive(self, inspector=None):
        demand = self.demand()
        if inspector:
            ctype = judging.judge_spec(inspector)["ctype"]
        else:
            ctype = self.rng.choices(biz.TYPES, [demand[t] for t in biz.TYPES])[0]
        customer = Customer(self.rng, ctype, self.world.kinds(), inspector, loc.stairs_x(self.width),
                            self.skill_mix(), self.world.inner_kinds(),
                            self.sameshi_draw(ctype))
        customer.counter = self.year_stats["rooms"]
        if not inspector:  # 新規かリピーターか（割合どおりになるように、ためて決める）
            self._repeat_acc += self.repeat_share()
            if self._repeat_acc >= 1:
                self._repeat_acc -= 1
                customer.repeat = True
        self.customers.append(customer)
        self.stats["arrived"] += 1
        if not inspector:  # 客層の数には審査員を入れない
            self.stats[ctype] += 1
        customer.next_step(self)

    def _review(self, customer):
        self.stats["served"] += 1
        if self.rules["silent"] and (customer.skill == 0 or customer.ctype == "family"):
            customer.unhappy += const.SILENT_UNHAPPY  # 黙浴ルールは、ビギナーと家族連れには窮屈
        if customer.inspector and not getattr(customer, "judged", False):  # 発表のときに店にいて、もう採点に入れた審査員は数えない
            self.visits.append(judging.visit(customer, self))
            self.events.append(("inspector", customer.x, customer.y, 0))
        customer.unhappy += self.dirt * const.DIRT_UNHAPPY
        a, b = const.DIRT_MANNERS  # マナーの悪い店ほど汚れる
        washed = const.WASH_DIRT if getattr(customer, "washed", False) else 1.0  # 体を洗ったお客さんは汚さない
        self.dirt = min(100.0, self.dirt + const.DIRT_PER_CUSTOMER * washed * (1 + max(0.0, a - self.manners) / b))
        fair = self.fair_price(customer.ctype)
        stars = customer.stars(self.price, fair)
        if customer.paid:  # 受付に入れずに帰った客は、さばいた数に入れない（口コミは残る）
            self.season_served += 1
            self.season_happy += stars >= 4
            visit = "repeat" if getattr(customer, "repeat", False) else "new"
            need = const.RETURN_STARS[visit]  # また来たいと思ったか（新規のほうが、ハードルが高い。ビギナーの新規は低い）
            if visit == "new" and customer.skill == 0:
                need = const.RETURN_STARS_BEGINNER
            back = stars >= need
            self.month_served += 1
            self.month_happy += back
            for key in (customer.ctype, f"skill{customer.skill}", visit):  # どんなお客さんが多かったか
                if key in self.guest_stats:
                    self.guest_stats[key][0] += 1
                    self.guest_stats[key][1] += stars
                    self.guest_stats[key][2] += back
        key = review.comment(customer, stars, self, fair)
        self.reviews = (self.reviews + [stars])[-const.REVIEW_WINDOW:]
        self.review_keys = (self.review_keys + [key])[-const.REVIEW_WINDOW:]
        quote = quotes.pick(self, stars, self.rng)
        if quote:  # たまに、変な一言が残る
            self.quotes = (self.quotes + [[quote, stars]])[-quotes.KEEP:]
            self.events.append(("quote", 0, 0, quote))

    def _close_month(self):
        """月末の決算: 支出、返済、スタッフのやる気、応募者の入れ替え。"""
        self._wear_rooms()
        costs = eco.monthly_costs(self)
        principal, interest = eco.loan_payment(self.loan)
        self.loan -= principal
        costs["repay"] = principal + interest
        s_principal, s_interest = eco.shark_payment(self.shark)  # まちかど金融は利息が重い
        self.shark -= s_principal
        costs["repay"] += s_principal + s_interest
        sales_total = sum(self.sales.values())
        self.funds -= sum(costs.values())
        costs["repair"] += self.month_repairs  # 今月の修理・修繕（払ったときに引いてある）も決算に出す
        self.month_repairs = 0
        costs["ads"] = self.month_ads  # 今月の広告費（払ったときに引いてある）
        self.month_ads = 0
        self._close_sameshi()
        self._close_goods()
        costs["goods"] = self.month_goods  # 今月のグッズの仕入れ（払ったときに引いてある。処分で戻ったぶんは引く）
        self.month_goods = 0
        self.tv_cm_streak = self.tv_cm_streak + 1 if "tv_cm" in self.ads else 0  # この月に流れていたか
        self.tv_cm_year = self.tv_cm_year or self.tv_cm_streak >= const.TV_CM_YEAR
        self.ads = {k: m - 1 for k, m in self.ads.items() if m > 1}  # 宣伝は 1 か月ずつ切れていく
        if "tv_cm" in self.ads:  # まだ流れている月は、サウナ室のテレビにも映る
            self._tv_cm_on_air()
        self.history = (self.history + [{
            "sales": dict(self.sales), "costs": costs, "sales_total": sales_total,
            "profit": sales_total - sum(costs.values()),
            "guests": self.month_served * const.GROUP,  # 先月の来店（実際の人数）
        }])[-const.SALES_HISTORY:]
        ys = self.year_stats
        ys["guests"] += self.month_served * const.GROUP
        ys["sales"] += sales_total
        ys["profit"] += sales_total - sum(costs.values())
        ys["months"] += 1
        ys["max_price"] = max(ys["max_price"], self.price)  # その年度でいちばん高かった入浴料（しばり用）
        self.sales = dict.fromkeys(SALES_KEYS, 0)
        self.debt_months = self.debt_months + 1 if self.funds < 0 else 0
        if 0 < self.debt_months < const.DEBT_MONTHS_LIMIT:  # 倒産の前に知らせる（あと何か月か）
            self.events.append(("debt", 0, 0, const.DEBT_MONTHS_LIMIT - self.debt_months))
        elif self.funds >= 0 and self.funds < sum(costs.values()):  # 来月の支払いに足りないかもしれない
            self.events.append(("cash_low", 0, 0, sum(costs.values())))
        self._update_reach()
        self._check_unlocks()

        low, high = const.MORALE_CHANGE
        for role, s in self.staff.items():
            if not s:
                continue
            delta = (s["wage"] / s["ask"] - 1) * 100 - const.HOURS_MORALE[self.hours]  # 深夜営業は疲れる
            change = max(low, min(high, delta))
            if change < 0 and s.get("trait") == "steady":  # まじめな人は、不満があってもやる気が落ちにくい
                change *= const.TRAIT["steady"]
            s["morale"] = max(0, min(100, s["morale"] + change))
            if s["morale"] <= 0:
                self.staff[role] = None
                self.events.append(("quit", 0, 0, role))
            elif s["morale"] < 30:
                self.events.append(("low_morale", 0, 0, role))
        self._update_fans()
        self._refresh_candidates()

    # --- ライバル ------------------------------------------------------
    def _rival_moves(self):
        """ときどき、ライバルのどこかが動く。"""
        if self.rng.random() >= rivals.ACTION_CHANCE:
            return
        roster = rivals.roster(self.location)
        index = self.rng.randrange(len(roster))
        action = self.rng.choice(rivals.ACTIONS)
        spec = roster[index]
        if action == "renew":  # 設備を新しくする: 得意な観点が上がる
            self.rival_bonus[index][spec["grow"]] += rivals.RENEW_GAIN
        elif action == "event":  # イベントを開く: この月はこちらの客足が減る
            if self.boost is not None:
                return
            self.boost = {"name": "rival", "ticks": const.EVENT_TICKS,
                          "arrival": rivals.RIVAL_EVENT["arrival"], "quality": 0.0}
        elif action == "branch":  # 近くに 2 号店: ずっと少し客を取られる
            if self.pressure <= rivals.PRESSURE_MIN:
                return
            self.pressure = max(rivals.PRESSURE_MIN, self.pressure * rivals.BRANCH_PRESSURE)
        else:  # やる気の低いスタッフを引き抜く
            low = [r for r, s in self.staff.items() if s and s["morale"] < rivals.POACH_MORALE]
            if not low:
                return
            role = self.rng.choice(low)
            self.staff[role] = None
            self.events.append(("rival", index, role, "poach"))
            return
        self.events.append(("rival", index, 0, action))

    # --- マナー --------------------------------------------------------
    def rule_manners(self):
        return sum(v for k, v in const.RULE_MANNERS.items() if self.rules[k])

    def _update_manners(self):
        """店内の客のマナーの平均に、ゆっくり近づく。"""
        if not self.customers:
            return
        avg = sum(const.SKILL_MANNERS[cu.skill] for cu in self.customers) / len(self.customers)
        target = min(100.0, avg + self.rule_manners())
        self.manners += (target - self.manners) * const.MANNERS_FOLLOW


    def change_hours(self, direction):
        self.hours = max(0, min(len(const.HOURS) - 1, self.hours + direction))

    def toggle_rule(self, name):
        self.rules[name] = not self.rules[name]

    def _stove_breakdowns(self):
        """セルフロウリュができる店では、マナーが悪いほどサウナのストーブが壊れる。"""
        if not self.rules["self_loyly"]:
            return
        a, b, top = const.STOVE_BREAK
        chance = a + b * max(0.0, top - self.manners) / top
        for fac in self.world.facilities:
            if fac.group != "warm" or fac.broken:
                continue
            if self.rng.random() >= chance * const.STOVE[fac.stove]["breaks"]:
                continue
            cost = round(const.STOVE_REPAIR["cost"] * fa.area_ratio(fac.kind, fac.w, fac.d))
            self.funds -= cost
            self.month_repairs += cost
            fac.broken = const.STOVE_REPAIR["ticks"]
            self.events.append(("stove", fac.id, 0, cost))

    def _update_reach(self):
        """月末: SNS の話題は冷め、映える部屋とたまのバズで温まる。常連は満足した客の割合に近づく。"""
        photo = sum(const.BUZZ_PHOTO.get(k, 0.0) for k in self.kinds)
        walking_ads = const.GOODS_BUZZ * self.goods_sold  # 売れたグッズは歩く広告
        self.goods_sold = 0
        self.buzz = self.buzz * const.BUZZ_DECAY + photo + walking_ads
        if self.rng.random() < const.VIRAL["chance"]:
            self.buzz += const.VIRAL["gain"]
            if self.stage["channels"]["sns"] >= 0.3:  # SNS 頼みのステージでだけ知らせる
                self.events.append(("viral", 0, 0, 0))
        self.buzz = max(0.0, min(const.BUZZ_MAX, self.buzz))
        if self.month_served:
            target = const.REGULARS_MAX * self.month_happy / self.month_served
            rate = const.REGULARS_RATE * self.stage.get("regular_rate", 1.0)
            self.regulars += (target - self.regulars) * min(1.0, rate)
        self.month_served = self.month_happy = 0
        self.guest_stats_last, self.guest_stats = self.guest_stats, self._new_guest_stats()

    # --- 口コミのまとめ（経営メニュー用）------------------------------
    def latest_comment(self):
        """(★, 一言のキー)。まだなければ None。"""
        return (self.reviews[-1], self.review_keys[-1]) if self.reviews else None

    def top_complaint(self):
        """直近の口コミでいちばん多い不満のキー。なければ None。"""
        counts = {}
        for key in self.review_keys:
            if key in review.NEGATIVE:
                counts[key] = counts.get(key, 0) + 1
        return max(counts, key=counts.get) if counts else None

    # --- セーブ -------------------------------------------------------
    # 店内の客は保存しない。再開すると店は空で、客はまた入ってくる。
    _SAVED = ("tick", "month", "funds", "rooms", "next_id", "price", "sauna_temp", "water_temp",
              "bath_temp", "loyly", "reviews", "review_keys", "sales", "history", "staff",
              "candidates", "loan", "dirt", "debt_months", "location", "has_2f", "rank",
              "season_served", "season_happy", "goal", "won", "event_wait")
    # 版 6（M9）で足したもの。版 5 のセーブはこれらを初期値で読む
    _SAVED_V6 = ("judgments", "visits", "fame", "ending", "inspections", "inspector_tick")
    # 版 7（ステージ）で足したもの。なければ初期値
    _SAVED_V7 = ("preopen", "buzz", "regulars", "month_served", "month_happy", "hours", "rules", "manners",
                 "brand", "goods_sold", "rival_bonus", "pressure", "month_repairs", "inspection_order",
                 "lot_width", "shop_name", "store_id", "ads", "month_ads", "unlocked", "items", "shark", "styles", "fans",
                 "theme", "facade", "decor", "incident_wait", "incident_log", "year_stats", "quotes", "ever_loan", "guided", "shikishi",
                 "month_goods", "goods_month", "goods_last", "goods_missed", "goods_missed_last", "goods_total", "sameshi",
                 "goods_history", "stock", "stock_new", "goods_auto", "goods_wanted", "goods_wanted_last", "guest_stats", "guest_stats_last",
                 "goods_fill", "ever_tv_cm", "tv_cm_streak", "tv_cm_year", "water_temps")
    _BOOSTS = ("aufguss", "cold_wave", "tv", "snow", "rival") + incidents.BOOST_NAMES

    @staticmethod
    def _rename_goods(data):
        """前のセーブの品の名前（ドリンク）を、いまの名前（ステッカー）に直す。在庫や売れた数はそのまま引きつぐ。"""
        def fix(d):
            if not isinstance(d, dict) or not any(old in d for old in const.GOODS_RENAMED):
                return d
            return {const.GOODS_RENAMED.get(k, k): v for k, v in d.items()}
        out = dict(data)
        for name in ("stock", "goods_auto", "goods_month", "goods_last", "goods_total", "goods_wanted",
                     "goods_wanted_last", "shelf"):
            if name in out:
                out[name] = fix(out[name])
        if isinstance(out.get("goods_history"), list):
            out["goods_history"] = [fix(m) for m in out["goods_history"]]
        return out

    @staticmethod
    def _read_goods(game, data):
        """グッズの在庫・毎月の発注を確かめる（おかしければ初期値）。

        在庫を持たなかったころ（棚に置くだけ）のセーブは、棚の品をふつうの量だけ持たせて、先月と同じ数の毎月の発注を入れる。
        限定品があったころのセーブは、売れ残りを作った値段で戻す。
        """
        items = const.GOODS_ORDER
        if not (isinstance(game.stock, dict) and set(game.stock) == set(items)
                and all(type(v) is int and 0 <= v <= const.STOCK_MAX for v in game.stock.values())):
            game.stock = dict.fromkeys(items, 0)
        if not (isinstance(game.stock_new, dict) and set(game.stock_new) == set(const.GOODS_SEASONAL)
                and all(type(n) is int and 0 <= n <= game.stock[k] for k, n in game.stock_new.items())):
            game.stock_new = dict.fromkeys(const.GOODS_SEASONAL, 0)
        modes = ("",) + tuple(row[0] for row in const.GOODS_AUTO)
        if not (isinstance(game.goods_auto, dict) and set(game.goods_auto) == set(items)
                and all(type(v) is str and v in modes for v in game.goods_auto.values())):
            game.goods_auto = dict.fromkeys(items, "")
        shelf = data.get("shelf")  # 棚に置くだけだったころのセーブ
        if "stock" not in data and isinstance(shelf, dict):
            for item in items:
                if shelf.get(item) is True:
                    game.stock[item] = const.GOODS[item]["lot"]
                    game.goods_auto[item] = "same"
        lim = data.get("limited")  # 限定品があったころのセーブ: 残りは 1 個 1,500 円（作った値段）で戻す
        if isinstance(lim, dict) and type(lim.get("left")) is int and 0 < lim["left"] <= 4_000:
            game.funds += lim["left"] * 1_500

    @staticmethod
    def _read_candidates(saved):
        """応募者の一覧を読む。前の形（役職ごとに 1 人か None）と、こわれた値も受ける。"""
        out = {}
        for role in const.STAFF_ROLES:
            cands = saved.get(role) if isinstance(saved, dict) else None
            cands = [cands] if isinstance(cands, dict) else (cands if isinstance(cands, list) else [])
            good = []
            for cand in cands[:const.CANDIDATES_MAX]:
                if not isinstance(cand, dict) or type(cand.get("level")) is not int or type(cand.get("ask")) is not int:
                    continue
                if not (1 <= cand["level"] <= const.STAFF_MAX_LEVEL and cand["ask"] > 0):
                    continue
                trait = cand.get("trait")
                who = cand.get("who")
                faces = len(const.MASTER_TRAITS) if role == "aufguss" else const.STAFF_FACES
                named = type(who) is int and not isinstance(who, bool) and 0 <= who < faces
                good.append({"level": cand["level"], "ask": cand["ask"],
                             **({"trait": trait} if trait in const.STAFF_TRAITS[role] else {}),
                             **({"who": who} if named else {})})
            out[role] = good
        return out

    @classmethod
    def _valid_boost(cls, boost):
        if boost is None:
            return True
        try:
            return (boost["name"] in cls._BOOSTS and type(boost["ticks"]) is int
                    and 0 < boost["ticks"] <= const.EVENT_TICKS
                    and 0 < float(boost["arrival"]) <= 3 and 0 <= float(boost["quality"]) <= 1
                    and set(boost) == {"name", "ticks", "arrival", "quality"})
        except (TypeError, KeyError, ValueError):
            return False

    @staticmethod
    def _valid_judging(game):
        try:
            for r in game.judgments:
                if set(r) - {"rivals", "panel", "rank", "selected", "report"} != {"year", "scores", "total", "hats", "awards", "visits"}:
                    return False
                if not set(r["scores"]) <= set(judging.ASPECTS) or not 0 <= r["hats"] <= 3:
                    return False  # 観点が 5 つだったころの結果も読む
                if not set(r["awards"]) <= set(judging.AWARDS):
                    return False
            for v in game.visits:
                if not set(v) - {"judge", "seen"} <= set(judging.VISIT_ASPECTS):
                    return False
                if not set(v.get("seen", [])) <= set(judging.VISIT_ASPECTS):
                    return False
            return (all(type(m) is int and 0 <= m < 12 for m in game.inspections)
                    and type(game.inspector_tick) is int and 0.5 <= game.fame <= 3
                    and game.ending in ("",) + judging.ENDINGS)
        except (TypeError, KeyError, AttributeError):
            return False

    _ROOM_KEYS = {"id", "kind", "floor", "x", "y", "w", "d", "level", "stove", "temp", "wear"}
    _OLD_LOT = (4, 3, 3)  # 区画 1 つを置きかえる部屋: 左端の列のずれ、幅、奥行き（いちばん狭い東京にも収まる）

    @staticmethod
    def _add_room_options(rooms, sauna_temp):
        """ストーブと温度のない部屋に足す（サウナ室は電気ストーブと店の温度、ほかはなし）。"""
        for r in rooms:
            if not isinstance(r, dict) or r.get("kind") not in fa.FACILITIES:
                continue
            warm = fa.FACILITIES[r["kind"]]["group"] == "warm"
            r.setdefault("stove", "electric" if warm else None)
            r.setdefault("temp", sauna_temp if warm else None)
            r.setdefault("wear", 0.0)

    def _valid_decor(self):
        try:
            seen = set()
            for d in self.decor:
                if set(d) != {"kind", "floor", "x", "side"} or d["kind"] not in const.DECOR or d["side"] not in const.ZONES:
                    return False
                key = (d["floor"], d["x"], d["side"])
                if key in seen or type(d["x"]) is not int or not 0 <= d["x"] < self.width:
                    return False
                seen.add(key)
                y = self.place_y(d["side"], const.ROOM_D)
                if any(r["floor"] == d["floor"] and r["x"] <= d["x"] < r["x"] + r["w"] and r["y"] == y
                       for r in self.rooms):
                    return False
        except (TypeError, KeyError):
            return False
        return True

    def _valid_rooms(self):
        try:
            ids = [r["id"] for r in self.rooms]
            if len(set(ids)) != len(ids) or any(i >= self.next_id for i in ids):
                return False
            if any(sum(r["kind"] == k and r["floor"] == 0 for r in self.rooms) != 1 for k in ("reception", "locker")):
                return False
            for r in self.rooms:
                if set(r) != self._ROOM_KEYS or r["kind"] not in fa.FACILITIES:
                    return False
                if not all(type(r[k]) is int for k in self._ROOM_KEYS - {"kind", "stove", "temp", "wear"}):
                    return False
                if type(r["wear"]) not in (int, float) or not 0 <= r["wear"] <= 100:
                    return False
                if fa.FACILITIES[r["kind"]]["group"] == "warm":
                    low, high, _ = const.SAUNA_RANGE
                    fixed = fa.fixed_temp(r["kind"])
                    if fixed is not None:  # スチーム・塩: 温度もボイラーも決まっている
                        if r["stove"] != "boiler" or r["temp"] != fixed:
                            return False
                    elif r["stove"] not in const.STOVES or type(r["temp"]) is not int or not low <= r["temp"] <= high:
                        return False
                elif r["stove"] is not None or r["temp"] is not None:
                    return False
                if not 1 <= r["level"] <= fa.MAX_LEVEL:
                    return False
                side = room_side(r)
                if r["y"] != self.place_y(side, r["d"]):
                    return False
                if not self.can_place(r["kind"], r["floor"], r["x"], side, r["w"], r["d"], ignore=r["id"]):
                    return False
        except (TypeError, KeyError):
            return False
        return True

    def to_dict(self):
        data = {name: getattr(self, name) for name in self._SAVED + self._SAVED_V6 + self._SAVED_V7}
        data["boost"] = dict(self.boost) if self.boost else None  # 開催中のイベントと残り時間
        data["version"] = const.SAVE_VERSION
        data["goal_set"] = goals.SET  # 目標の並びの版（並びを変えたときに、番号を直せるように）
        return data

    @classmethod
    def from_dict(cls, data, seed=None):
        """壊れたデータや古い版のデータなら None を返す（版 9 でステージの形が変わったので、前の版は読まない）。"""
        if not isinstance(data, dict) or data.get("version") != const.SAVE_VERSION:
            return None
        game = cls(seed)
        data = cls._rename_goods(data)
        if isinstance(data.get("rooms"), list):  # 版 7 のはじめのセーブには、ストーブと温度がない
            data = dict(data)
            data["rooms"] = [dict(r) if isinstance(r, dict) else r for r in data["rooms"]]
            cls._add_room_options(data["rooms"], data.get("sauna_temp", const.START_SAUNA_TEMP))
        try:
            for name in cls._SAVED + cls._SAVED_V6 + cls._SAVED_V7:
                default = getattr(game, name)
                if name in cls._SAVED_V7 and name not in data:
                    continue
                value = data[name]
                if type(value) is not type(default):
                    if not (isinstance(default, float) and type(value) is int):
                        return None
                setattr(game, name, value)
            game.reviews = [int(s) for s in game.reviews]
        except (KeyError, TypeError, ValueError):
            return None
        boost = data.get("boost")  # この項目がない古いセーブは「イベントなし」として読む
        if not cls._valid_boost(boost):
            return None
        game.boost = dict(boost) if boost else None
        if not isinstance(game.goal, int) or isinstance(game.goal, bool):
            return None
        game.goal = goals.migrate(game.goal, data.get("goal_set"))  # この項目がない古いセーブは、前の並び
        if game.location not in loc.STAGES or not 0 <= game.goal <= len(goals.GOALS):
            return None
        if "lot_width" not in data:  # 増築ができる前のセーブは、建物がステージの幅いっぱい
            game.lot_width = game.stage["width"]
        if not 0 < game.lot_width <= game.stage["width"]:
            return None
        if game.clean_name(game.shop_name) != game.shop_name:
            return None
        if not (isinstance(game.store_id, str) and 0 < len(game.store_id) <= 16):
            return None
        if not all(k in const.ADS and type(m) is int and 0 < m <= 3 for k, m in game.ads.items()):
            return None
        if "unlocked" not in data:  # 評判の解放ができる前のセーブは、ぜんぶ解放しておく（建てられなくならないように）
            game.unlocked = list(const.UNLOCK_RATING)
        if not all(k in const.UNLOCK_RATING for k in game.unlocked):
            return None
        if not all(k in const.ITEMS for k in game.items) or len(set(game.items)) != len(game.items):
            return None
        if type(game.shark) is not int or not 0 <= game.shark <= const.SHARK["limit"]:
            return None
        try:
            ok = all(type(k) is str and all(p in const.STYLES and o in const.STYLES[p] for p, o in v.items())
                     for k, v in game.styles.items())
        except AttributeError:
            ok = False
        if not ok or type(game.fans) not in (int, float) or not 0 <= game.fans <= const.FANS["cap"]:
            return None
        game.fans = float(game.fans)
        try:
            log_ok = (type(game.incident_wait) is int and 0 <= game.incident_wait <= 12 and len(game.incident_log) <= 60
                      and all(k in incidents.INCIDENTS and r in ("a", "b", "a_lucky", "b_lucky")
                              for k, r in game.incident_log))
        except (TypeError, ValueError):
            log_ok = False
        if not log_ok:
            return None
        game.incident_log = [list(e) for e in game.incident_log]
        try:
            ok = len(game.quotes) <= quotes.KEEP and all(k in quotes.KEYS and type(s) is int and 1 <= s <= 5
                                                         for k, s in game.quotes)
        except (TypeError, ValueError):
            ok = False
        game.quotes = [list(q) for q in game.quotes] if ok else []
        valid = set(const.SHIKISHI_GUESTS.values()) | {j["key"] for j in judging.JUDGES}  # 色紙（古いセーブにはない: なし）
        if not isinstance(game.shikishi, list) or len(set(map(str, game.shikishi))) != len(game.shikishi) \
                or not all(k in valid for k in game.shikishi):
            return None
        game.shikishi = list(game.shikishi)
        game.ever_loan = bool(game.ever_loan) or game.loan > 0 or game.shark > 0 if "ever_loan" in data else True
        low, high, _ = const.WATER_RANGE  # 部屋ごとの水温: いまある水風呂のぶんだけ。形がおかしければ、店の水温にそろえる
        water_ids = {str(r["id"]) for r in game.rooms if r["kind"] == "water"}
        temps = game.water_temps
        if not (isinstance(temps, dict) and all(k in water_ids and type(v) is int and low <= v <= high for k, v in temps.items())):
            game.water_temps = {}
        for name in ("goods_month", "goods_last", "goods_total", "goods_wanted", "goods_wanted_last"):  # 品ごとの売れた数: 形がおかしければ 0 から
            v = getattr(game, name)
            if not (set(v) == set(const.GOODS_ORDER) and all(type(n) is int and n >= 0 for n in v.values())):
                setattr(game, name, dict.fromkeys(const.GOODS_ORDER, 0))
        cls._read_goods(game, data)
        try:  # 月ごとの売れた数: 形がおかしければ空から
            ok = (len(game.goods_history) <= const.GOODS_HISTORY
                  and all(set(m) == set(const.GOODS_ORDER) and all(type(n) is int and n >= 0 for n in m.values())
                          for m in game.goods_history))
        except (TypeError, AttributeError):
            ok = False
        if not ok:
            game.goods_history = []
        game.goods_missed, game.goods_missed_last = max(0, game.goods_missed), max(0, game.goods_missed_last)
        fill = game.goods_fill  # 今年度の品切れの少なさ: 形がおかしければ 0 から
        if not (isinstance(fill, list) and len(fill) == 2 and all(type(n) is int for n in fill) and 0 <= fill[1] <= fill[0]):
            game.goods_fill = [0, 0]
        for name in ("guest_stats", "guest_stats_last"):  # 客の内わけ: 形がおかしければ 0 から
            v = getattr(game, name)
            if not (isinstance(v, dict) and set(v) == set(cls.GUEST_KEYS)
                    and all(isinstance(e, list) and len(e) == 3 and all(type(n) is int and n >= 0 for n in e) for e in v.values())):
                setattr(game, name, cls._new_guest_stats())
        fresh = cls._new_year_stats()
        ys = game.year_stats
        if not (isinstance(ys, dict) and set(ys) == set(fresh) and isinstance(ys["rooms"], dict)
                and all(type(ys[k]) is int for k in fresh if k != "rooms")
                and all(k in fa.FACILITIES and type(v) is int for k, v in ys["rooms"].items())):
            game.year_stats = fresh
        if game.theme not in const.THEMES or game.facade not in const.FACADES or not game._valid_decor():
            return None
        if not game._valid_rooms():
            return None
        game.candidates = cls._read_candidates(game.candidates)
        for role, s in game.staff.items():  # 知らない特徴は「特徴なし」として読む
            if isinstance(s, dict) and s.get("trait") not in const.STAFF_TRAITS.get(role, ()):
                s.pop("trait", None)
        if isinstance(game.sales, dict):  # サ飯ができる前のセーブには、サ飯の売上の行がない
            game.sales.setdefault("sameshi", 0)
        game.sameshi = [d for d in game.sameshi if sameshi.valid(d)][:2]  # 形がおかしい品は捨てる
        if set(game.staff) != set(const.STAFF_ROLES) or set(game.sales) != set(SALES_KEYS):
            return None
        if not 0 <= game.loyly < len(const.LOYLY_MINUTES) or len(game.reviews) != len(game.review_keys):
            return None
        if not cls._valid_judging(game):
            return None
        try:
            brand_ok = (set(game.brand) == set(const.START_BRAND)
                        and all(type(v) is int and 0 <= v < cls._BRAND_SIZES[k] for k, v in game.brand.items()))
        except (TypeError, AttributeError):
            brand_ok = False
        if not brand_ok:
            return None
        if "rival_bonus" not in data or len(game.rival_bonus) != len(rivals.roster(game.location)):
            game.rival_bonus = rivals.start_state(game.location)  # 古いセーブ・ステージの置きかえ
        for bonus in game.rival_bonus:  # 観点が 4 つだったころのセーブ
            for key in judging.VISIT_ASPECTS:
                bonus.setdefault(key, 0)
        if sorted(game.inspection_order) != sorted(judging.JUDGE_KEYS):
            return None
        try:
            rivals_ok = (all(set(b) == set(judging.VISIT_ASPECTS) and all(type(v) is int for v in b.values())
                             for b in game.rival_bonus)
                         and rivals.PRESSURE_MIN <= game.pressure <= 1.0)
        except (TypeError, AttributeError):
            rivals_ok = False
        if not rivals_ok:
            return None
        if not (0 <= game.hours < len(const.HOURS)
                and set(game.rules) == set(const.RULES) and all(type(v) is bool for v in game.rules.values())
                and 0 <= game.manners <= 100):
            return None
        game._reset_runtime()
        return game
