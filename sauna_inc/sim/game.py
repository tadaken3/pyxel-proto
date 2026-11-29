"""店 1 つぶんの状態と、1 ティックの進行。Pyxel には依存しない。"""

import random

import const
from sim import business as biz
from sim import facilities as fa
from sim.customer import Customer
from sim.world import World


class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.tick = 0            # 今月に入ってからのティック数
        self.month = 0           # 開業からの通算月（0 = 1 年目 春の 1 か月目）
        self.funds = const.START_FUNDS
        self.lots = list(const.START_LOTS)
        self.levels = [1 if k else 0 for k in self.lots]
        self.price = const.START_PRICE
        self.sauna_temp = const.START_SAUNA_TEMP
        self.water_temp = const.START_WATER_TEMP
        self.reviews = []        # 直近の口コミ（★の数）
        self.month_sales = 0
        self.sales_history = []  # 過去の月の売上（新しいものが後ろ）
        self._reset_runtime()

    def _reset_runtime(self):
        """セーブしない部分（店内の客など）を作り直す。"""
        self.world = World(self.lots, self.levels)
        self.customers = []
        self.events = []         # このティックに起きたこと。画面の演出用
        self.stats = dict.fromkeys(("arrived", "served", "totonou", "skips") + biz.TYPES, 0)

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
        n = const.REVIEW_PRIOR
        return (const.START_RATING * n + sum(self.reviews)) / (n + len(self.reviews))

    @property
    def business(self):
        return biz.business(self.lots)

    def demand(self):
        return biz.demand(self.lots, self.levels, self.price)

    def arrival_rate(self):
        a, b = const.RATING_ARRIVAL
        rate = const.ARRIVAL_PER_TICK * (a + b * self.rating) * sum(self.demand().values())
        return rate * const.SEASON_FACTOR[self.season]

    def extra_price(self, fac):
        return fa.FACILITIES[fac.kind]["price"]

    def pay(self, amount, x, y):
        self.funds += amount
        self.month_sales += amount
        self.events.append(("pay", x, y, amount))

    def admit_next(self, fac):
        """空いた席に、行列の先頭を入れる。"""
        while fac.queue:
            spot = fac.free_spot()
            if spot is None:
                return
            fac.queue.pop(0).enter(fac, spot)
            for position, waiting in enumerate(fac.queue):  # 行列を前に詰める
                waiting.move_in_queue(position)

    # --- 建設・増設・とりこわし ---------------------------------------
    def build_cost(self, kind):
        return fa.FACILITIES[kind]["cost"]

    def upgrade_cost(self, lot):
        kind = self.lots[lot]
        return fa.upgrade_cost(kind, self.levels[lot]) if kind else None

    def build(self, lot, kind):
        cost = self.build_cost(kind)
        if self.lots[lot] is not None or kind not in fa.BUILDABLE or self.funds < cost:
            return False
        self.funds -= cost
        self.lots[lot], self.levels[lot] = kind, 1
        self._lots_changed()
        return True

    def upgrade(self, lot):
        cost = self.upgrade_cost(lot)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.levels[lot] += 1
        self._lots_changed()
        self.admit_next(self.world.by_lot[lot])  # 増えた席に、待っている客を入れる
        return True

    def demolish(self, lot):
        if self.lots[lot] is None or lot == const.RECEPTION_LOT:
            return False
        self.lots[lot], self.levels[lot] = None, 0
        self._lots_changed()
        return True

    def _lots_changed(self):
        before = getattr(self, "_business", None) or self.business
        for fac in self.world.sync(self.lots, self.levels):
            for cu in self.customers:
                if cu.facility is fac:
                    cu.evict(self)
        self._business = self.business
        if self._business != before:
            self.events.append(("business", 0, 0, self._business))

    # --- 進行 ---------------------------------------------------------
    def step(self):
        """1 ティック進める。月が替わったら True を返す。"""
        self.events.clear()
        if len(self.customers) < const.MAX_GUESTS and self.rng.random() < self.arrival_rate():
            self._arrive()
        for customer in self.customers:
            customer.update(self)
        if any(cu.done for cu in self.customers):
            for cu in self.customers:
                if cu.done:
                    self._review(cu)
            self.customers = [cu for cu in self.customers if not cu.done]

        self.tick += 1
        if self.tick < const.TICKS_PER_MONTH:
            return False
        self.tick = 0
        self.month += 1
        self.sales_history = (self.sales_history + [self.month_sales])[-const.SALES_HISTORY:]
        self.month_sales = 0
        return True

    def _arrive(self):
        demand = self.demand()
        ctype = self.rng.choices(biz.TYPES, [demand[t] for t in biz.TYPES])[0]
        customer = Customer(self.rng, ctype, self.world.kinds())
        self.customers.append(customer)
        self.stats["arrived"] += 1
        self.stats[ctype] += 1
        customer.next_step(self)

    def _review(self, customer):
        self.stats["served"] += 1
        fair = biz.fair_price(self.lots, self.levels, customer.ctype)
        self.reviews = (self.reviews + [customer.stars(self.price, fair)])[-const.REVIEW_WINDOW:]

    # --- セーブ -------------------------------------------------------
    # 店内の客は保存しない。再開すると店は空で、客はまた入ってくる。
    def to_dict(self):
        return {
            "version": const.SAVE_VERSION,
            "tick": self.tick,
            "month": self.month,
            "funds": self.funds,
            "lots": self.lots,
            "levels": self.levels,
            "price": self.price,
            "sauna_temp": self.sauna_temp,
            "water_temp": self.water_temp,
            "reviews": self.reviews,
            "month_sales": self.month_sales,
            "sales_history": self.sales_history,
        }

    @classmethod
    def from_dict(cls, data, seed=None):
        """壊れたデータや古い版のデータなら None を返す。"""
        if not isinstance(data, dict) or data.get("version") != const.SAVE_VERSION:
            return None
        game = cls(seed)
        try:
            game.tick = int(data["tick"])
            game.month = int(data["month"])
            game.funds = int(data["funds"])
            game.price = int(data["price"])
            game.sauna_temp = int(data["sauna_temp"])
            game.water_temp = int(data["water_temp"])
            game.month_sales = int(data["month_sales"])
            game.reviews = [int(s) for s in data["reviews"]]
            game.sales_history = [int(s) for s in data["sales_history"]]
            lots = list(data["lots"])
            levels = [int(v) for v in data["levels"]]
        except (KeyError, TypeError, ValueError):
            return None
        n = len(const.START_LOTS)
        if len(lots) != n or len(levels) != n or lots[const.RECEPTION_LOT] != "reception":
            return None
        for kind, level in zip(lots, levels):
            if kind is None and level != 0:
                return None
            if kind is not None and (kind not in fa.FACILITIES or not 1 <= level <= fa.MAX_LEVEL):
                return None
        game.lots, game.levels = lots, levels
        game._reset_runtime()
        return game
