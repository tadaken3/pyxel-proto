"""客 1 人の状態機械。

入店 → 受付 → [サウナ → 水風呂 → 外気浴] × 希望セット数 → 退店 → 口コミ
"""

import const as c
from sim import world as w

APPROACH, WALK, USE, WAIT, LEAVE = "approach", "walk", "use", "wait", "leave"
SET_STEPS = ("sauna", "water", "rest")


def _quality(temp, pref, span):
    return max(c.MIN_QUALITY, 1 - abs(temp - pref) / span)


class Customer:
    def __init__(self, rng):
        self.sets = rng.choices((1, 2, 3), c.SETS_WEIGHTS)[0]
        self.skill = rng.choices((0, 1, 2), c.SKILL_WEIGHTS)[0]
        self.look = rng.randrange(1 << 16)  # 見た目（髪と服の色）の種
        self.lane_y = rng.uniform(*c.LANE_Y)
        self.x, self.y = float(c.ENTRANCE_X), self.lane_y
        self.steps = ["reception"] + list(SET_STEPS) * self.sets
        self.step = 0
        self.state = WALK
        self.path = []
        self.facility = None   # いま使っている、または向かっている施設
        self.spot = None
        self.lot = None        # いま中にいる区画（廊下なら None）
        self.timer = 0
        self.patience = 0
        self.paid = False
        self.totonoi = 0.0
        self.unhappy = 0.0
        self.q_sauna = self.q_water = 0.0
        self.done = False      # 店を出た

    @property
    def kind(self):
        return self.steps[self.step]

    # --- 毎ティック ---------------------------------------------------
    def update(self, game):
        self._move()
        if self.state == WAIT:
            self.unhappy += c.UNHAPPY_PER_WAIT_TICK
            self.patience -= 1
            if self.patience <= 0:
                self._give_up(game)
        elif self.path:
            return
        elif self.state == APPROACH:
            self._request(game)
        elif self.state == WALK:
            self.state, self.timer = USE, c.USE_TICKS[self.kind]
        elif self.state == USE:
            self.timer -= 1
            if self.timer <= 0:
                self._finish(game)
        elif self.state == LEAVE:
            self.done = True

    def _move(self):
        if not self.path:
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

    def _go(self, to_lot, dest):
        self.path = w.path(self.lot, self.lane_y, to_lot, dest)
        self.lot = to_lot

    # --- 次の行き先を決める -------------------------------------------
    def next_step(self, game):
        if self.step >= len(self.steps):
            return self._leave()
        fac = game.world.pick(self.kind)
        if fac is None:
            return self._skip(game)
        # まず出入口の前まで歩く。席を取るのは着いてから（歩いている間に席をふさがない）
        self.facility, self.state = fac, APPROACH
        self._go(None, (w.door_x(fac.lot), self.lane_y))

    def _request(self, game):
        fac = self.facility
        spot = fac.free_spot()
        if spot is not None and not fac.queue:
            return self.enter(fac, spot)
        fac.queue.append(self)
        self.state, self.patience = WAIT, c.PATIENCE_TICKS
        self._go(None, fac.wait_point(len(fac.queue) - 1, self.lane_y))

    def move_in_queue(self, position):
        self._go(None, self.facility.wait_point(position, self.lane_y))

    def enter(self, fac, spot):
        fac.occupants[spot] = self
        self.facility, self.spot, self.state = fac, spot, WALK
        self._go(fac.lot, fac.spots[spot])

    def _leave(self):
        self.state, self.facility = LEAVE, None
        self._go(None, (c.ENTRANCE_X, self.lane_y))

    # --- 施設を使い終えた / あきらめた ---------------------------------
    def _finish(self, game):
        fac, kind = self.facility, self.kind
        fac.occupants[self.spot] = None
        self.spot = None
        game.admit_next(fac)
        if kind == "reception":
            self.paid = True
            game.pay(game.price, self.x, self.y)
        elif kind == "sauna":
            self.q_sauna = c.BASE_QUALITY["sauna"] * _quality(
                game.sauna_temp, c.PREF_SAUNA[self.skill], c.TEMP_SPAN_SAUNA)
        elif kind == "water":
            self.q_water = _quality(game.water_temp, c.PREF_WATER[self.skill], c.TEMP_SPAN_WATER)
        elif kind == "rest":
            self._end_set(game, c.BASE_QUALITY["rest"])
        self.step += 1
        self.next_step(game)

    def _give_up(self, game):
        self.facility.queue.remove(self)
        self._skip(game)

    def _skip(self, game):
        """いまの工程に入れなかった。"""
        kind = self.kind
        self.unhappy += c.UNHAPPY_PER_SKIP
        game.stats["skips"] += 1
        if kind == "reception":
            return self._leave()          # 受付できなければ帰る
        if kind == "sauna":
            self.step += len(SET_STEPS)   # あたたまれないので、このセットは丸ごとなし
        else:
            if kind == "water":
                self.q_water = c.SKIP_QUALITY
            else:
                self._end_set(game, c.SKIP_QUALITY)
            self.step += 1
        self.next_step(game)

    def _end_set(self, game, q_rest):
        before = self.totonoi
        self.totonoi += c.TOTONOI_PER_SET * self.q_sauna * self.q_water * q_rest
        self.q_sauna = self.q_water = 0.0
        if before < 100 <= self.totonoi:
            game.stats["totonou"] += 1
            game.events.append(("totonou", self.x, self.y, 0))

    # --- 口コミ -------------------------------------------------------
    def stars(self, price):
        if not self.paid:
            return 1
        tw = c.REVIEW_TOTONOI_WEIGHT
        score = tw * min(self.totonoi, 100) / 100
        score += (1 - tw) * max(0.0, 1 - self.unhappy / c.UNHAPPY_LIMIT)
        score -= max(0.0, price / c.FAIR_PRICE - 1) * c.REVIEW_PRICE_PENALTY
        return max(1, min(5, round(1 + 4 * score)))
