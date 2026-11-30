"""立地: 家賃・客層・季節の波・広さがちがう。新しく始めるときにえらぶ。"""

from sim.business import TYPES

# mix: 客層ごとの来店の倍率（TYPES の順）。season: 春夏秋冬の来店の倍率
# unlock: これまでの最高順位がこの順位以内なら、えらべる
LOCATIONS = {
    "lake": dict(rent=800, mix=(1.2, 1.0, 1.0, 1.0), season=(1.0, 0.8, 1.0, 1.3),
                 second_floor=False, unlock=100),
    "station": dict(rent=3_000, mix=(1.2, 1.0, 0.5, 3.0), season=(1.0, 1.0, 1.0, 1.1),
                    second_floor=False, unlock=50),
    "town": dict(rent=1_500, mix=(0.9, 1.4, 1.4, 1.0), season=(1.0, 0.9, 1.0, 1.1),
                 second_floor=False, unlock=30),
    "roadside": dict(rent=2_500, mix=(0.9, 1.3, 1.7, 0.8), season=(1.0, 1.0, 1.0, 1.1),
                     second_floor=True, unlock=10),
}
ORDER = tuple(LOCATIONS)


def mix(location):
    return dict(zip(TYPES, LOCATIONS[location]["mix"]))


def unlocked(location, best_rank):
    return best_rank <= LOCATIONS[location]["unlock"]
