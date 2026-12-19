"""客 1 人の状態機械。

入店 → 受付 → 更衣室 → 客層ごとの行き先（サウナのセット / 湯めぐり など）→ 更衣室 → 食事・売店 → 退店 → 口コミ
（食堂・休憩所が 2 階にあれば、着替える前に湯着のまま寄る）
"""

import const as c
from sim import world as w
from sim import facilities as fa
from sim.facilities import BATH_KINDS, REST_KINDS, WARM_KINDS, WATER_KINDS

APPROACH, WALK, USE, WAIT, LEAVE = "approach", "walk", "use", "wait", "leave"
SET_STEPS = ("warm", "water", "rest")
_STEP_KINDS = {"warm": WARM_KINDS, "water": WATER_KINDS, "rest": REST_KINDS}  # 行き先の名前 → 候補の施設。ほかは名前がそのまま施設


def _quality(temp, pref, span):
    return max(c.MIN_QUALITY, 1 - abs(temp - pref) / span)


def _water_pref(game, fac, skill):
    """(その水風呂の温度, 好む温度, 幅)。シングル水風呂はいつも 9℃ で、好みもちがう。"""
    if fac.kind == "single":
        return c.SINGLE_TEMP, c.PREF_SINGLE[skill], c.TEMP_SPAN_WATER
    return game.water_temp_of(fac.id), c.PREF_WATER[skill], c.TEMP_SPAN_WATER


def water_quality(game, fac, skill):
    """その水風呂の、温度の合い方（MIN_QUALITY〜1）。ガチ勢は、好みより冷たくても下がらない。"""
    if fac.kind == "pier":  # 湖: だれにでも気持ちいい
        return 1.0
    temp, pref, span = _water_pref(game, fac, skill)
    if skill >= c.COLD_OK_SKILL and temp <= pref:
        return 1.0
    return _quality(temp, pref, span)


def _plan(rng, ctype, kinds, inner=(), meal_draw=1.0):
    """来店時に、店にある施設を見て行き先を決める。inner: 更衣室の先（2 階）にもある食堂・休憩所。
    meal_draw: 食事処に寄る確率の倍率（相性のよいサ飯があると上がる）。"""
    prof = c.CUSTOMER[ctype]
    steps = ["reception"]
    baths = [k for k in BATH_KINDS if k in kinds]
    rng.shuffle(baths)
    if ctype == "sauner":
        steps += list(SET_STEPS) * rng.choices((1, 2, 3), c.SETS_WEIGHTS)[0]
    elif ctype == "bather":
        steps += baths[:c.MAX_BATHS[ctype]]
        steps += [k for k, need in (("water", WATER_KINDS), ("rest", REST_KINDS))
                  if set(need) & set(kinds)]  # 最後に水風呂と外気浴でしめる
    elif ctype == "family":
        baths.sort(key=lambda k: k not in ("jet", "bath"))     # ジェットバスと内湯が好き
        steps += baths[:rng.randint(1, c.MAX_BATHS[ctype])]
    elif baths:                                                # 仕事帰り: お風呂 1 つだけ
        steps += baths[:1]
    else:                                                      # お風呂がなければサウナ 1 セット
        steps += list(SET_STEPS)
    extras = []
    for kind, p in (("lounge", "p_lounge"), ("restaurant", "p_meal"), ("shop", "p_shop")):
        if kind in kinds and rng.random() < prof[p] * (meal_draw if kind == "restaurant" else 1.0):
            extras.append(kind)
    return _with_locker(steps, kinds, extras, inner)


def _with_locker(steps, kinds, extras=(), inner=()):
    """更衣室があれば、受付のあとと帰る前に着替える。洗い場があれば、入る前に体を洗う。
    食事・売店・休憩所（extras）は、着替えたあとにロビーで。2 階にもある種類（inner）は、着替える前に湯着で寄る。"""
    first = (["locker"] if "locker" in kinds else []) + (["wash"] if "wash" in kinds else [])
    last = ["locker"] if "locker" in kinds else []
    before = [k for k in extras if k in inner or not last]
    after = [k for k in extras if k not in before]
    return steps[:1] + first + steps[1:] + before + last + after


def _judge_route(route, kinds, inner=()):
    """審査員の順路。店にない施設は飛ばされ、その観点は 0 点になる。"""
    steps = ["reception"]
    baths = [k for k in BATH_KINDS if k in kinds]
    one = baths[:1] if baths else list(SET_STEPS)  # まずひと風呂（なければサウナ 1 セット）
    if route == "sauna":
        steps += list(SET_STEPS) * c.INSPECTOR_SETS
    elif route == "bath":  # 全部のお風呂を回って、水風呂と外気浴でしめる
        steps += baths + ["water", "rest"]
    extras = []
    if route == "food":
        steps += one
        extras = ["restaurant"]
    elif route == "goods":
        steps += one
        extras = ["lounge", "shop"]
    return _with_locker(steps, kinds, extras, inner)


class Customer:
    def __init__(self, rng, ctype, kinds, inspector=False, stairs_x=0, skill_weights=c.SKILL_WEIGHTS, inner=(), meal_draw=1.0):
        self.ctype = ctype
        self.counter = None  # 入った部屋を数える先（game.year_stats["rooms"]）
        self.profile = c.CUSTOMER[ctype]
        self.skill = rng.choices((0, 1, 2), skill_weights)[0]
        self.inspector = inspector  # ムシュランの覆面調査員（見た目はふつうの客）
        self.stairs_x = stairs_x    # 廊下の右端の階段（ステージの建物の幅で決まる）
        self.look = rng.randrange(1 << 16)  # 見た目（髪と服の色）の種
        self.lane_y = rng.uniform(*c.LANE_Y)
        self.x, self.y = float(c.ENTRANCE_X), self.lane_y
        self.steps = _plan(rng, ctype, kinds, inner, meal_draw)
        if inspector:  # ムシュランの審査員: 専門ごとに決まった慣れと順路で回る
            from sim import judging
            spec = judging.judge_spec(inspector)
            self.skill = spec["skill"]
            self.steps = _judge_route(spec["route"], kinds, inner)
        self.changed = "locker" not in self.steps  # 着替えたか（更衣室がない店では、はじめから湯着のまま）
        self.washed = False    # 洗い場で体を洗ったか
        self.step = 0
        self.state = WALK
        self.path = []
        self.facility = None   # いま使っている、または向かっている施設
        self.spot = None
        self.lot = None        # いま中にいる部屋（Facility。廊下なら None）
        self.floor = 0
        self.timer = 0
        self.patience = 0
        self.paid = False
        self.satisfaction = 0.0  # サウナーにとっては「ととのい度」
        self.unhappy = 0.0
        self.repeat = False    # リピーター（前にも来た客）。来たときに Game が決める
        self.q_warm = self.q_water = 0.0
        self.came = None       # このセットで直前に使った部屋（サウナ・お風呂・水風呂）。次の部屋までの動線を見る
        self.far = False       # 水風呂か外気浴が遠くて、質が大きく下がった（口コミ用）
        self.sets_log = []     # 終えたセットごとの (あたため, ひやし, やすみ) の質（審査用）
        self.bath_log = []     # 入ったお風呂ごとの湯の質（審査用）
        self.meal_quality = 0.0  # 食べた料理の質（審査用。食べなければ 0）
        self.bought = None     # 売店で買ったグッズ（帰りに手に持つ。見た目用）
        self.shopped = None    # 売店の品ぞろえ（0〜1。寄らなければ None。審査用）
        self.fun = 0.0         # 楽しかったこと（0〜1。アウフグース・イベント・休憩処。審査用）
        self.bathed = set()    # 入ったお風呂の種類
        self.liked = set()     # 口コミでほめる候補（sim/review.py）
        self.wait_ticks = 0
        self.gave_up = False
        self.used_warm = self.used_water = False
        self.warm_temp = c.START_SAUNA_TEMP
        self.done = False      # 店を出た

    @property
    def kind(self):
        return self.steps[self.step]

    # --- 毎ティック ---------------------------------------------------
    def update(self, game):
        self._move()
        if self.state == WAIT:
            self.unhappy += c.UNHAPPY_PER_WAIT_TICK
            self.wait_ticks += 1
            self.patience -= 1
            if self.patience <= 0:
                self.facility.queue.remove(self)
                self.gave_up = True
                self._skip(game)
        elif self.path:
            return
        elif self.state == APPROACH:
            self._request()
        elif self.state == WALK:
            self.state, self.timer = USE, game.use_ticks(self.facility)
        elif self.state == USE:
            self.timer -= 1
            if self.timer <= 0:
                self._finish(game)
        elif self.state == LEAVE:
            self.done = True

    def _move(self):
        if not self.path:
            return
        if self.path[0][0] == "floor":  # 階段で階を移る
            self.floor = self.path.pop(0)[1]
            return
        tx, ty = self.path[0]
        dx, dy = tx - self.x, ty - self.y
        dist = (dx * dx + dy * dy) ** 0.5
        if dist <= c.WALK_SPEED:
            self.x, self.y = float(tx), float(ty)
            self.path.pop(0)
        else:
            self.x += dx / dist * c.WALK_SPEED
            self.y += dy / dist * c.WALK_SPEED

    def _go(self, to_fac, dest, floor):
        """dest へ向かう。to_fac は入る部屋（廊下なら None）、floor は目的地の階。"""
        from_floor = self.floor if self.lot is None else self.lot.floor
        self.path = w.path(self.lot, self.lane_y, to_fac, dest, from_floor, floor, self.stairs_x)
        self.lot = to_fac

    # --- 次の行き先を決める -------------------------------------------
    def next_step(self, game):
        if self.step >= len(self.steps):
            return self._leave()
        score = None
        if self.kind == "warm":  # サウナは、好みの温度に近くて質の良い部屋をえらぶ
            score = lambda f: game.warm_quality(f) * game.warm_match(f, self.skill)  # noqa: E731
        elif self.kind == "water":  # 水風呂も、好みの冷たさに近いほう（ガチ勢はシングルへ）
            score = lambda f: f.quality * water_quality(game, f, self.skill)  # noqa: E731
        where = None
        if fa.FACILITIES.get(self.kind, {}).get("upstairs"):  # 食堂・休憩所: 着替える前は 2 階、着替えたあとはロビー
            upstairs = "locker" in self.steps[self.step:]
            where = lambda f: (f.floor > 0) == upstairs  # noqa: E731
        if self.kind in ("water", "rest") and self.came is not None:  # 同じ種類がいくつもあれば、近いほうが良く見える
            base = score or (lambda f: f.quality)
            score = lambda f: base(f) * self._flow(f)  # noqa: E731
        picky = c.WARM_PICKY if self.kind == "warm" else 0.0  # 合わないサウナ室には、空いていても入らない
        fac = game.world.pick(_STEP_KINDS.get(self.kind, (self.kind,)), score, where, picky)
        if fac is None:
            return self._skip(game)
        # まず出入口の前まで歩く。席を取るのは着いてから（歩いている間に席をふさがない）
        self.facility, self.state = fac, APPROACH
        self._go(None, (fac.door_x, self.lane_y), fac.floor)

    def _flow(self, fac):
        """直前の部屋から fac までの動線の良さ（world.flow）。"""
        return w.flow(self.came, fac, self.stairs_x)

    def _request(self):
        fac = self.facility
        spot = fac.free_spot()
        if spot is not None and not fac.queue:
            return self.enter(fac, spot)
        fac.queue.append(self)
        self.state, self.patience = WAIT, c.PATIENCE_TICKS * (c.JUDGE_PATIENCE if self.inspector else 1)
        self.move_in_queue(len(fac.queue) - 1)

    def move_in_queue(self, position):
        point = self.facility.wait_point(position, self.lane_y, self.stairs_x, leaving=self.changed)
        self._go(None, point, self.facility.floor)

    def enter(self, fac, spot):
        if self.counter is not None:  # 年間レポート用: どの部屋が何回使われたか
            self.counter[fac.kind] = self.counter.get(fac.kind, 0) + 1
        fac.occupants[spot] = self
        self.facility, self.spot, self.state = fac, spot, WALK
        self._go(fac, fac.spots[spot], fac.floor)

    def _leave(self):
        self.state, self.facility = LEAVE, None
        self._go(None, (c.ENTRANCE_X, self.lane_y), 0)

    def evict(self, game):
        """向かっていた・使っていた施設がとりこわされた。不満なしで次へ進む。"""
        self.facility = self.spot = None
        if self.state != LEAVE:
            self.step += 1
            self.next_step(game)

    # --- 施設を使い終えた / あきらめた ---------------------------------
    def _finish(self, game):
        fac, prof = self.facility, self.profile
        fac.occupants[self.spot] = None
        fac.uses += 1
        self.spot = None
        game.admit_next(fac)
        if fac.group == "reception":
            self.paid = True
            game.pay(game.price * c.GROUP, self.x, self.y, "bath", game.price)  # 資金にはグループの人数ぶん、画面には 1 人ぶん
        elif fac.group == "warm":
            match = game.warm_match(fac, self.skill)
            self.q_warm = (game.warm_quality(fac) + game.boost_value("quality")) * match
            self.used_warm = True
            self.came = fac
            self.warm_temp = None if fa.fixed_temp(fac.kind) is not None else fac.temp  # 口コミの一言用
            if fac.kind == "salt":  # 塩をぬるのが楽しい
                self.fun = max(self.fun, c.FUN_SALT)
            if self.skill == 0:  # ガスストーブのカラカラの熱さは、ビギナーにはきつい
                self.unhappy += c.STOVE[fac.stove]["beginner"]
            if self.skill == 2:  # ガチ勢: おしゃべりが気になる。セルフロウリュができないと物足りない
                limit, per = c.CHATTER_UNHAPPY
                self.unhappy += max(0.0, limit - game.manners) / per
                if fac.kind == "loyly" and not game.rules["self_loyly"]:
                    self.unhappy += c.NO_SELF_LOYLY_UNHAPPY
            self._react_to_style(game, fac)  # サウナ室のこだわり（テレビ・暗め・香りなど）が合うか
            if game.boost_value("quality") and game.boost and game.boost["name"] == "aufguss":
                self.fun = max(self.fun, c.FUN_EVENT)
            if fac.kind == "theater":  # 音と光とオートロウリュ。熱波師がいれば、アウフグースのぶんまで盛り上がる
                self.fun = max(self.fun, c.FUN_THEATER, game.aufguss_show())
                self.liked.add("loyly")
            elif fac.kind == "loyly" and game.loyly_bonus() * c.STOVE[fac.stove]["loyly"] > 0:
                self.fun = max(self.fun, game.aufguss_show())
                self.liked.add("loyly")
            elif match >= 0.9:
                self.liked.add("sauna_hot")
        elif fac.group == "bath":
            repeat = c.BATH_REPEAT if fac.kind in self.bathed else 1
            q = fac.quality * _quality(game.bath_temp, c.PREF_BATH[self.skill], c.TEMP_SPAN_BATH)
            self.satisfaction += prof["bath"] * q * repeat
            self.bath_log.append(q)
            self.bathed.add(fac.kind)
            # 湯ぶねがいくつもある部屋（名物の大浴場）は、そのぶん種類を回ったことになる
            self.bathed.update(f"{fac.kind}:{k}" for k in range(1, fa.FACILITIES[fac.kind].get("tubs", 1)))
            self.q_warm = c.BATH_WARM_QUALITY * q
            self.came = None  # お風呂からの距離は見ない
        elif fac.group == "water":
            self.q_water = min(1.0, water_quality(game, fac, self.skill) + game.style_quality(fac)
                               + game.stage["water"]  # 山あいの天然水
                               + (c.OUTDOOR_WATER if fac.outdoor else 0.0))  # 川の水
            self.used_water = True
            self.water_temp = None if fac.kind == "single" else game.water_temp_of(fac.id)  # 口コミの一言用（入った水風呂の温度）
            self._react_to_style(game, fac)
            if fac.kind == "pier":  # 湖に飛びこむ
                self.fun = max(self.fun, c.FUN_PIER)
            if self.q_water >= 0.9:
                self.liked.add("water_cold")
            self.q_water *= self._arrive(fac)  # サウナから遠いと、着くまでに汗が冷える
        elif fac.group == "rest":
            self._react_to_style(game, fac)
            self._end_set(game, (fac.quality + game.style_quality(fac)) * self._arrive(fac))  # 水風呂から遠いと、体が温まり直す
        elif fac.group == "lounge":
            self.satisfaction += prof["lounge"]
            if game.hours == 2:  # 24 時間営業: 仮眠していく
                game.pay(c.NIGHT_STAY * c.GROUP, self.x, self.y, "bath", c.NIGHT_STAY)
            self.liked.add("lounge")
            self.fun = max(self.fun, c.FUN_LOUNGE)
            self.unhappy = max(0.0, self.unhappy - c.LOUNGE_RELIEF)
        elif fac.group == "restaurant":
            dish = game.serve_sameshi(self)  # サ飯を頼むか（頼まなければ通常メニュー）
            gain = game.sameshi_gain(dish, self.ctype) if dish else 1.0
            self.satisfaction += prof["meal"] * game.meal_factor() * gain
            self.meal_quality = game.meal_factor() * fac.quality * (game.sameshi_judge(dish, self.ctype) if dish else 1.0)
            self.liked.add("sameshi" if dish else "meal")
            price = game.sameshi_price(dish, fac) if dish else game.extra_price(fac)
            game.pay(price * c.GROUP, self.x, self.y, "sameshi" if dish else "meal", price)
        elif fac.group == "locker":  # 着替える（来たときは湯着に、帰るときは服に）
            self.changed = not self.changed
        elif fac.group == "wash":  # 体を洗う
            self.washed = True
        elif fac.group == "shop":  # 棚のグッズ（か限定品）を 1 つ買う。何もなければ見るだけ
            self.satisfaction += c.SHOP_GAIN
            self.shopped = len(game.in_stock()) / len(c.GOODS_ORDER)
            self.bought = game.sell_goods(self)
            if self.bought:
                self.liked.add("goods")
        self.step += 1
        self.next_step(game)

    def _arrive(self, fac):
        """水風呂・外気浴に着いた: 直前の部屋からの動線の良さを返し、ここを次の起点にする。"""
        factor = self._flow(fac)
        if factor < c.FLOW_COMPLAINT:
            self.far = True
        self.came = fac if fac.group == "water" else None
        return factor

    def _react_to_style(self, game, fac):
        """部屋のこだわりが、このお客さんに合うか（満足・不満・楽しさ）。"""
        if fac.kind not in c.STYLE_ROOMS:
            return
        gain, pain, fun = game.style_reaction(fac.id, self)
        self.satisfaction += gain
        self.unhappy += pain
        self.fun = max(self.fun, fun)

    def _skip(self, game):
        """いまの工程に入れなかった（満員であきらめた / その施設がない）。"""
        kind = self.kind
        game.stats["skips"] += 1
        if kind == "reception":
            self.unhappy += c.UNHAPPY_PER_SKIP
            return self._leave()          # 受付できなければ帰る
        if kind == "locker":  # 更衣室がいっぱい: すみで着替える（少し不満）
            self.changed = not self.changed
            self.unhappy += c.UNHAPPY_PER_SKIP_EXTRA
        elif kind in ("lounge", "restaurant", "shop"):
            self.unhappy += c.UNHAPPY_PER_SKIP_EXTRA
        else:
            self.unhappy += c.UNHAPPY_PER_SKIP
        if kind == "warm":
            self.step += len(SET_STEPS)   # あたたまれないので、このセットは丸ごとなし
        else:
            if kind == "water":
                self.q_water = c.SKIP_QUALITY
            elif kind == "rest":
                self._end_set(game, c.SKIP_QUALITY)
            self.step += 1
        self.next_step(game)

    def _end_set(self, game, q_rest):
        """あたためる → ひやす → やすむ の 1 セットが終わった。"""
        q_water = self.q_water or c.SKIP_QUALITY  # 水風呂に入らずに休んだ
        self.sets_log.append((self.q_warm, q_water, q_rest))
        before = self.satisfaction
        self.satisfaction += (c.TOTONOI_PER_SET * self.profile["set"]
                              * self.q_warm * q_water * q_rest)
        self.q_warm = self.q_water = 0.0
        self.came = None
        if before < c.TOTONOU_AT <= self.satisfaction:
            game.stats["totonou"] += 1
            game.year_stats["totonou"] += 1
            game.events.append(("totonou", self.x, self.y, 0))

    # --- 口コミ -------------------------------------------------------
    def stars(self, price, fair_price):
        if not self.paid:
            return c.UNPAID_STARS  # 受付に入れずに帰った
        tw = c.REVIEW_TOTONOI_WEIGHT
        score = tw * min(self.satisfaction, 100) / 100
        score += (1 - tw) * max(0.0, 1 - self.unhappy / c.UNHAPPY_LIMIT)
        score -= max(0.0, price / fair_price - 1) * c.REVIEW_PRICE_PENALTY
        return max(1, min(5, round(1 + 4 * score)))
