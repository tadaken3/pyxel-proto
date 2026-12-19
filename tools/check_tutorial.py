"""研修を、タップだけで最初から最後まで通せるかを確かめる（画面つき。xvfb の下で動く）。

    SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/check_tutorial.py

見るもの: はじめての人が都心で受ける／とばす、ほかのステージや育った店での「経営 → その他 → 研修」のやり直し。
枠（押すところ）の真ん中をタップし続けて、章が進まなくなったら失敗（終了コード 1）。tests から呼ばれる。
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sauna_inc")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pyxel  # noqa: E402

pyxel.run = lambda update, draw: None
import device  # noqa: E402

META = {"best_rank": 100, "cleared": [], "bgm": False, "se": False, "tutorial": None, "achievements": [],
        "review": [], "awake": False, "guide": False, "slot": 0}
device.screen_size = lambda: (640, 288)
device.load = lambda key=device.SAVE_KEY: None
device.save = lambda data, key=device.SAVE_KEY: None
device.load_meta = lambda: dict(META, cleared=[])
device.save_meta = lambda meta: None
device.is_touch = lambda: True
device.is_dev = lambda: False  # 製品版と同じ条件
import app as appmod  # noqa: E402
from sim import goals, location  # noqa: E402
from sim.game import Game  # noqa: E402
from view import tutorial as tv  # noqa: E402

a = appmod.App()
os.chdir(ROOT)


def step(n=4):
    for _ in range(n):
        a.update()
        a.draw()


def tap(rect):
    x, y, w, h = rect
    a.scene.tap((x + w / 2) * 2, (y + h / 2) * 2)
    step()


def play(choice="yes"):
    """研修を進める。通った章の並びと、止まった理由（なければ None）を返す。"""
    v, g = a.scene, a.game
    tut, seen, last, same = v.tutorial, [], None, 0
    for _ in range(900):
        if tut.done:
            return seen, None
        key = tut.key
        if not seen or seen[-1] != key:
            seen.append(key)
        if v.overlay:  # 知らせの窓: 閉じる
            tap(v._overlay_button())
            continue
        if key == "guest" and not g.customers:  # 客が来るまで待つ
            step(30)
            continue
        buttons = tut._buttons(v)
        target = buttons.get(choice) if key == "ask" else buttons.get("next") or tut._target(v)
        if target is None:
            step(10)
            continue
        if key == "water" and v.panel.place:  # 枠はそのまま（置けるところに出ているはず）で「建てる」
            if not v.panel.ghost()[4]:
                return seen, "水風呂の枠が、置けないところに出た"
            target = v.panel._place_buttons()["build"]
        if key == "staff" and v.manage.pick is not None:  # 応募者の 1 人めを「やとう」
            target = v.manage._pick_buttons()["hire"][0]
        state = (key, tuple(round(n) for n in target), v.panel.is_open, v.manage.is_open, v.manage.tab, v.manage.pick)
        same = same + 1 if state == last else 0
        last = state
        if same >= 12:
            return seen, f"「{key}」の章で、枠 {state[1]} を押しても進まない（{v.message}）"
        tap(target)
    return seen, "終わらない"


def open_shop(stage, cleared, tutorial, new=True, grown=False):
    a.meta = dict(META, cleared=list(cleared), tutorial=tutorial)
    game = Game(7, stage)
    game.guided = goals.first_shop(stage, a.meta["cleared"], a.meta["guide"])
    a._play(game, new=new)
    if grown:  # 育った店: 休憩所を広げて、清掃もやとってある
        game.funds = 50_000_000
        room = next(r for r in game.rooms if r["kind"] in goals.REST)
        assert game.expand(room["id"], "w") and game.hire("clean")
    return a.scene, game


def main():
    failed = []

    def check(name, ok, detail=""):
        print("OK  " if ok else "NG  ", name, detail)
        if not ok:
            failed.append(name)

    first = location.ORDER[0]
    # はじめての人: 都心で研修を受ける。9 章ぜんぶ通って、目標 2 つ（イス・清掃）も達成になっている
    v, g = open_shop(first, [], None)
    check("はじめての店は案内つきで、研修を聞く", g.guided and v.tutorial is not None and v.tutorial.key == "ask")
    seen, why = play("yes")
    check("はじめての人が、研修を最後まで通せる", why is None and seen == list(tv.KEYS), why or seen)
    check("研修を終えたら、水風呂・清掃スタッフがあり、目標は 2 つ達成",
          tv._has_water(g) and g.staff["clean"] is not None and g.goal == 2, f"goal={g.goal}")
    check("研修で使った機能（スタッフ）が開いている", goals.is_open(g, "staff") and goals.is_open(g, "items"))
    # とばす: 水風呂はもとの場所にもどって、ふつうの店で始まる
    v, g = open_shop(first, [], None)
    seen, why = play("skip")
    check("研修をとばしても、水風呂のある店で始まる", why is None and tv._has_water(g), why or "")
    # 研修を終えた人の 2 回目: もう聞かない。受賞した人: 案内なしで、ほかのステージも聞かない
    v, g = open_shop(first, [], "done")
    check("研修を終えた人には、もう聞かない（案内つきのまま）", v.tutorial is None and g.guided)
    for stage in location.ORDER:
        v, g = open_shop(stage, [first], "done")
        check(f"受賞した人の {stage}: 研修を聞かず、ぜんぶ開いている",
              v.tutorial is None and not g.guided and all(goals.is_open(g, f) for f, _ in goals.FEATURES))
    # やり直し（経営 → その他 → 研修）: どのステージでも、開いたばかりの店でも育った店でも、最後まで通る
    for stage in location.ORDER:
        for grown in (False, True):
            v, g = open_shop(stage, [first], "done", new=False, grown=grown)
            step(200)  # 少し時間を進める（客が来ている）
            v.overlay = v.overlay_data = None
            v.start_tutorial(1, replay=True)
            seen, why = play()
            want = [k for k in tv.KEYS[1:] if k != "water" and not (grown and k in ("expand", "staff"))]
            check(f"{stage} の{'育った' if grown else '開いたばかりの'}店で、研修をやり直せる", why is None and seen == want, why or seen)
    print("ぜんぶ通った" if not failed else f"{len(failed)} 件の失敗")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
