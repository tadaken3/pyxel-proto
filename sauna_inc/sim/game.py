"""店 1 つぶんの状態と、1 ティックの進行。Pyxel には依存しない。"""

import random

import const
from sim.customer import Customer
from sim.world import World


class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.tick = 0            # 今月に入ってからのティック数
        self.month = 0           # 開業からの通算月（0 = 1 年目 春の 1 か月目）
        self.funds = const.START_FUNDS
        self.lots = list(const.START_LOTS)
        self.price = const.START_PRICE
        self.sauna_temp = const.START_SAUNA_TEMP
        self.water_temp = const.START_WATER_TEMP
        self.reviews = []        # 直近の口コミ（★の数）
        self.month_sales = 0
        self.sales_history = []  # 過去の月の売上（新しいものが後ろ）
        self._reset_runtime()

    def _reset_runtime(self):
        """セーブしない部分（店内の客など）を作り直す。"""
        self.world = World(self.lots)
        self.customers = []
        self.events = []         # このティックに起きたこと。画面の演出用
        self.stats = {"arrived": 0, "served": 0, "totonou": 0, "skips": 0}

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

    def arrival_rate(self):
        a, b = const.RATING_ARRIVAL
        rate = const.ARRIVAL_PER_TICK * (a + b * self.rating)
        rate *= (const.FAIR_PRICE / self.price) ** const.PRICE_ELASTICITY
        return rate * const.SEASON_FACTOR[self.season]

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

    # --- 進行 ---------------------------------------------------------
    def step(self):
        """1 ティック進める。月が替わったら True を返す。"""
        self.events.clear()
        if len(self.customers) < const.MAX_GUESTS and self.rng.random() < self.arrival_rate():
            customer = Customer(self.rng)
            self.customers.append(customer)
            self.stats["arrived"] += 1
            customer.next_step(self)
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

    def _review(self, customer):
        self.stats["served"] += 1
        self.reviews = (self.reviews + [customer.stars(self.price)])[-const.REVIEW_WINDOW:]

    # --- セーブ -------------------------------------------------------
    # 店内の客は保存しない。再開すると店は空で、客はまた入ってくる。
    def to_dict(self):
        return {
            "version": const.SAVE_VERSION,
            "tick": self.tick,
            "month": self.month,
            "funds": self.funds,
            "lots": self.lots,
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
        except (KeyError, TypeError, ValueError):
            return None
        if len(lots) != len(const.START_LOTS) or any(k and k not in const.SPOTS for k in lots):
            return None
        game.lots = lots
        game._reset_runtime()
        return game
