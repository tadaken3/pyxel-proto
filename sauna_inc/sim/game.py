"""店 1 つぶんの状態と、1 ティックの進行。Pyxel には依存しない。"""

import const


class Game:
    def __init__(self):
        self.tick = 0            # 今月に入ってからのティック数
        self.month = 0           # 開業からの通算月（0 = 1 年目 春の 1 か月目）
        self.funds = const.START_FUNDS
        self.rating = const.START_RATING
        self.guests = 0          # いま店内にいる客の数
        self.lots = list(const.START_LOTS)

    # --- 暦 -----------------------------------------------------------
    @property
    def year(self):
        return self.month // 12 + 1

    @property
    def season(self):
        return (self.month % 12) // const.MONTHS_PER_SEASON

    def step(self):
        """1 ティック進める。月が替わったら True を返す。"""
        self.tick += 1
        if self.tick < const.TICKS_PER_MONTH:
            return False
        self.tick = 0
        self.month += 1
        return True

    # --- セーブ -------------------------------------------------------
    def to_dict(self):
        return {
            "version": const.SAVE_VERSION,
            "tick": self.tick,
            "month": self.month,
            "funds": self.funds,
            "rating": self.rating,
            "lots": self.lots,
        }

    @classmethod
    def from_dict(cls, data):
        """壊れたデータや古い版のデータなら None を返す。"""
        if not isinstance(data, dict) or data.get("version") != const.SAVE_VERSION:
            return None
        game = cls()
        try:
            game.tick = int(data["tick"])
            game.month = int(data["month"])
            game.funds = int(data["funds"])
            game.rating = float(data["rating"])
            lots = list(data["lots"])
        except (KeyError, TypeError, ValueError):
            return None
        if len(lots) != len(const.START_LOTS):
            return None
        game.lots = lots
        return game
