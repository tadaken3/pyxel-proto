#!/usr/bin/env python3
"""tests/saves/ に、いまのセーブを固定したファイルを作る（古いセーブが読めるかのテストに使う）。

使い方: python3 tools/make_save_fixtures.py
ステージごとに、balance.py の上手な遊び方（pro）で 2 年回したところを to_dict で書き出す。
ここで作ったファイルは、あとでコードを変えても作り直さない（作り直すと、古いセーブを読めるかの確かめにならない）。
SAVE_VERSION を上げるなど、わざと互換を切るときだけ、人が決めて足す。今あるファイルは消さない。
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import balance  # noqa: E402
import const  # noqa: E402
from sim.location import STAGES  # noqa: E402

YEARS, SEED, STYLE = 2, 1, "pro"


def main():
    made = []

    class Capture(balance.Game):  # simulate の中で作られた店をつかまえる
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

    balance.Game = Capture
    out = ROOT / "tests" / "saves"
    out.mkdir(parents=True, exist_ok=True)
    for stage in STAGES:
        if STAGES[stage].get("pack"):
            continue
        made.clear()
        balance.simulate(YEARS, SEED, STYLE, stage, out=lambda *a, **k: None)
        path = out / f"v{const.SAVE_VERSION}_{stage}_{STYLE}_{YEARS}y.json"
        if path.exists():
            print(f"そのまま: {path.relative_to(ROOT)}（作り直さない）")
            continue
        path.write_text(json.dumps(made[-1].to_dict(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"作った: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
