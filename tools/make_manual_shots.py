"""遊び方の説明書（docs/manual.md）に入れる画面を撮る: ゲームを自動で動かして、説明する画面を 1 枚ずつ。

使い方（リポジトリの直下で）:
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_manual_shots.py
出力: docs/images/manual/*.png（512×288 を 2 倍にしたもの）。numpy と Pillow が要る。
画面を変えたら撮り直す。店の作り方は tools/make_store_shots.py と同じ。
"""
import ctypes
import os
import sys

import numpy as np

ROOT = os.path.abspath("sauna_inc")
OUT = os.path.abspath(os.path.join("docs", "images", "manual"))
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pyxel  # noqa: E402
from PIL import Image  # noqa: E402

pyxel.run = lambda u, d: None
tap = {"on": False}
real_btnp = pyxel.btnp
pyxel.btnp = lambda k, *a, **kw: tap["on"] if k == pyxel.MOUSE_BUTTON_LEFT else real_btnp(k, *a, **kw)
import device  # noqa: E402

device.screen_size = lambda: (512, 288)
device.load = lambda key=device.SAVE_KEY: None
device.save = lambda data, key=device.SAVE_KEY: None
device.load_meta = lambda: {"best_rank": 100, "cleared": ["tokyo", "city"], "bgm": False, "se": False,
                            "tutorial": "done", "achievements": []}
device.save_meta = lambda m: None
device.clear_save = lambda slot=0: None
device.save_archive = lambda a: None
device.load_archive = lambda: []
device.is_touch = lambda: True
import app as appmod  # noqa: E402

a = appmod.App()
os.chdir(ROOT)
import const as c  # noqa: E402
import text_ja as t  # noqa: E402
from sim.game import Game  # noqa: E402

W, H = pyxel.width, pyxel.height


def save(name, keep_effects=False):
    """いまの画面を docs/images/manual/<name>.png に残す。"""
    v = a.scene
    v.message = None
    if not keep_effects:
        v.confetti.clear()
    a.draw()
    pal = np.array([[x >> 16 & 255, x >> 8 & 255, x & 255] for x in pyxel.colors], dtype=np.uint8)
    buf = np.ctypeslib.as_array(ctypes.cast(pyxel.screen.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(H, W))
    Image.fromarray(pal[buf].copy()).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, name + ".png"))
    print(name)


def click(x, y):
    pyxel.mouse_x, pyxel.mouse_y = x, y
    tap["on"] = True
    a.update()
    tap["on"] = False
    a.update()


def tapc(rect):
    click((rect[0] + rect[2] // 2) * 2, (rect[1] + rect[3] // 2) * 2)


def run(n):
    v, g = a.scene, a.game
    for _ in range(n):
        a.update()
        if v.overlay == "incident":
            g.incident = None
            v.overlay = v.overlay_data = None


def put(game, kind, w=None):
    """置ける場所を左から探して建てる。なければ、建物を右へ広げてから。"""
    while game.find_space(kind, w=w) is None and game.extend():
        pass
    x, side = game.find_space(kind, w=w)
    return game.build(kind, 0, x, side, w)


# --- にぎわう店を作る ---------------------------------------------------------
a._play(Game(7, "tokyo"), new=True)
v, g = a.scene, a.game
v.tutorial = None
g.funds = 400_000_000
while g.width < 19:
    g.extend()
put(g, "shop")        # 売店は 1 階のロビーにしか置けないので、先に建てる
lid = put(g, "loyly", 4)
put(g, "bath", 3)
put(g, "restaurant", 4)
for role, lv in (("aufguss", 3), ("clean", 3), ("cook", 2)):
    g.candidates[role] = [{"level": lv, "ask": 1500}]
    g.hire(role)
for room in list(g.rooms):
    g.upgrade(room["id"])
    g.upgrade(room["id"])
for role in ("front", "clean", "aufguss", "cook"):
    while g.train(role):
        pass
    g.staff[role]["wage"] = g.staff[role]["ask"]
g.loyly = 3
g.set_theme("wa")
g.set_facade("neon")
sid = next(r["id"] for r in g.rooms if r["kind"] == "sauna")
for part, opt in (("wood", "hinoki"), ("sound", "tv"), ("light", "window"), ("aroma", "birch")):
    g.set_style(sid, part, opt)
g.set_style(lid, "wood", "kelo")
g.set_style(lid, "move", "fan")
for item, mode in (("hat", "high"), ("tshirt", "same"), ("towel", "same"), ("sticker", "same")):
    g.order(item)
    g.set_goods_auto(item, mode)
g.fame, g.fans, g.month, g.funds = 1.3, 340.0, 13, 28_400_000
v.speed_index = 1
run(c.TICKS_PER_MONTH * 2 + 200)
save("main")

# --- 建てる ----------------------------------------------------------------
g.funds += 30_000_000
g.extend()
g.funds = 31_200_000
tapc(v.lay.btn_build)
cards = v.panel._cards()
i = cards.index(("build", "open_bath"))
v.panel.scroll = 0
v.panel.scroll_by(-max(0, i - 2) * 52)
a.update()
tapc(v.panel._pick_rect(i))
a.update()
if v.panel.place:
    v.center = v.iso.p(v.panel.place["x"] - 1, 4.5, 12)
save("build")
v._close_panels()
v.center = None

# --- 部屋のこだわり ---------------------------------------------------------
v.panel.open_room(sid)
v.selected = sid
cards = v.panel._cards()
first = next(k for k, cd in enumerate(cards) if cd[0].startswith("style:"))
v.panel.scroll_by(-first * 74)
a.update()
save("room")
v._close_panels()

# --- 経営メニュー -----------------------------------------------------------
for name, tab in (("manage_settings", "料金・温度"), ("manage_policy", "方針"), ("manage_staff", "スタッフ"),
                  ("manage_money", "損益"), ("manage_brand", "ブランド")):
    v.manage.open()
    v.manage.tab = t.TABS.index(tab)
    a.update()
    save(name)
    if tab == "方針":
        v.manage.guests = True
        a.update()
        save("manage_guests")
        v.manage.guests = False
    if tab == "ブランド":
        v.manage.goods = True
        a.update()
        save("manage_goods")
        v.manage.goods = False
    v.manage.close()

# --- 宣伝・評価カード・珍客 ---------------------------------------------------
v.ads.open()
save("ads")
v.ads.close()
v.scorecard.open()
a.update()
save("scorecard")
v.scorecard.is_open = False
g.incident = "gaman"
v._show_overlay("incident", {"key": "gaman"})
save("incident")
g.incident = None
v.overlay = v.overlay_data = None

# --- ムシュランの発表と、5 年目の結末 -------------------------------------------
v.speed_index = 2
for _ in range(30000):
    a.update()
    if v.overlay == "incident":
        g.resolve_incident(0)
        v.overlay = v.overlay_data = None
    elif v.overlay == "ceremony":
        break
    elif v.overlay in ("trophy", "awards") and v.overlay_queue:  # 発表の前のお祝い: 次の画面へ送る
        v.overlay, v.overlay_data = v.overlay_queue.pop(0)
    elif v.overlay:
        v.overlay, v.overlay_data = None, None
        v.overlay_queue.clear()
save("ceremony")
v.overlay_queue.clear()
first = g.judgments[-1]
g.judgments = [dict(first, year=n + 1) for n in range(5)]  # 結末の画面のために、同じ年を 5 回ならべる
v.overlay, v.overlay_data, v.overlay_key = "ending", "listed" if first.get("selected") else "local", None
for _ in range(150):
    a.draw()
    pyxel.flip()
save("ending", keep_effects=True)
