"""紹介動画 第 2 弾「経営編」: 店づくりの絵が中心の第 1 弾（make_pv.py）に対して、数字と人で悩むところを短いカットで見せる。

使い方（リポジトリの直下で）: SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_pv2.py 出力.mp4
撮るしくみ（1 コマずつ撮って ffmpeg へ）は make_pv.py のものをそのまま使う。台本だけがこのファイル。
"""
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = open(os.path.join(_HERE, "make_pv.py"), encoding="utf-8").read()
exec(compile(_SRC[:_SRC.index("# 1) タイトル")], "make_pv.py", "exec"))  # 撮るための道具（台本の手前まで）

from sim import goals  # noqa: E402

goals.is_open = lambda game, key: True   # 撮影では、目標で開く機能を最初から使う

# 0) タイトル
CAP0 = "THE SAUNA　PV 第2弾「経営は、悩ましい」"
frames(40, CAP0)
a.draw(); title_frame = grab().copy()
b = a.scene._buttons()["new"]; click((b[0] + 5) * 2, (b[1] + 5) * 2, CAP0, 8)
st = a.scene._start(); click((st[0] + 5) * 2, (st[1] + 5) * 2, CAP0, 6)
bx = a.scene._buttons()["start"]; click((bx[0] + 5) * 2, (bx[1] + 5) * 2, CAP0, 2)
v = a.scene; v.tutorial = None; g = a.game

# 育った店を用意する（ここは撮らない）
g.funds += 600_000_000
while g.extend():
    pass
for kind, w in (("loyly", 4), ("bath", 4), ("restaurant", 4), ("shop", 3)):
    put(g, kind, w)
for room in list(g.rooms):
    g.upgrade(room["id"])
for role, lv in (("aufguss", 2), ("clean", 3)):
    g.candidates[role] = [{"level": lv, "ask": 1500}]; g.hire(role)
for role in ("front", "clean"):
    while g.train(role):
        pass
for role in ("front", "clean", "aufguss"):
    g.staff[role]["wage"] = g.staff[role]["ask"]
g.loyly, g.rules["sign"] = 3, True
for item in ("hat", "drink"):
    g.order(item)
g.fame, g.fans, g.funds = 0.55, 180.0, 38_000_000   # 混みすぎると絵が団子になるので、来店はひかえめに
v.speed_index = 1
run_quiet(700)
g.goods_last.update(hat=140, drink=520)

# 1) にぎわう店。でも…
play(60, "お客は来た。でも、満足している？")

# 2) ひとりひとりの いやし と イライラ
CAP = "ひとりひとりに「いやし」と「イライラ」"
for want in ("wait", "use"):
    cu = next((x for x in g.customers if x.state == want and x.floor == 0), None)
    if cu:
        v.focus.select(cu)
        frames(38, CAP, update=False)
v.focus.close()

# 3) 料金と温度
CAP = "入浴料はいくら？ サウナは何℃？"
tapc(v.lay.btn_manage, CAP, 10)
tapc(v.manage._tab_rect(0), CAP, 8)
for _ in range(3):
    tapc(v.manage._stepper(0)[1], CAP, 4)   # 入浴料を上げる
for _ in range(4):
    tapc(v.manage._stepper(1)[1], CAP, 4)   # サウナを熱く
for _ in range(2):
    tapc(v.manage._stepper(2)[0], CAP, 4)   # 水風呂を冷たく
frames(14, CAP)

# 4) だれを雇う？
CAP = "だれを雇う？ 人件費は、毎月かかる"
tapc(v.manage._tab_rect(t.TABS.index("スタッフ")), CAP, 14)
row = c.STAFF_ROLES.index("cook")
if not g.candidates.get("cook"):
    g._refresh_candidates()
if g.candidates.get("cook"):
    tapc(v.manage._staff_buttons(row)["hire"], CAP, 40)
    tapc(v.manage._pick_buttons()["hire"][0], CAP, 22)
else:
    frames(40, CAP)

# 5) 月末の資金
CAP = "月末の資金は、足りるか"
tapc(v.manage._tab_rect(t.TABS.index("損益")), CAP, 50)

# 6) グッズ: 仕入れる量と毎月の発注、季節の限定品
CAP = "グッズは、どれだけ仕入れるかの読み"
tapc(v.manage._tab_rect(t.TABS.index("ブランド")), CAP, 12)
g._offer_limited("winter")
tapc(v.manage._goods_open_button(), CAP, 16)
gb = v.manage._goods_buttons()
tapc(gb["lots"][2], CAP, 12)
tapc(gb["order"][c.GOODS_ORDER.index("towel")], CAP, 8)
tapc(gb["order"][c.GOODS_ORDER.index("towel")], CAP, 12)
tapc(gb["auto"][c.GOODS_ORDER.index("hat")], CAP, 14)
CAP = "季節の限定品は、数を決める賭け"
tapc(gb["limited"][1], CAP, 12)
tapc(gb["limited"][1], CAP, 36)
tapc(v.manage._close_rect(), CAP, 4)

# 7) 熱波師とファン
CAP = "熱波師を育てれば、ファンがつく"
lid = next(r["id"] for r in g.rooms if r["kind"] == "loyly")
room = g.room(lid)
isov.LOYLY_CYCLE = 170
zoom_to(3.0, v.iso.p(room["x"] + room["w"] - 1, room["y"] + 1.5, 14), 20, CAP)
play(70, CAP)
isov.LOYLY_CYCLE = 360
zoom_to(2.0, v._focus_point(), 1, CAP)
v.zoom_free, v.center = None, None

# 8) 2 階を建てる
CAP = "かせいだら、2階を建てる"
g.funds = max(g.funds, c.SECOND_FLOOR_COST + 20_000_000)
tapc(v.lay.btn_floor, CAP, 14)
tapc(v.lay.btn_floor, CAP, 4)
play(70, CAP)
if v.floor:
    tapc(v.lay.btn_floor, CAP, 6)

# 9) ムシュランの発表まで進める（撮らない）→ お祝い
for room in list(g.rooms):
    g.upgrade(room["id"])
while g.train("aufguss"):
    pass
g.staff["aufguss"]["wage"] = g.staff["aufguss"]["ask"]
v.speed_index = 2
for _ in range(40000):
    a.update()
    if v.overlay in ("trophy", "ceremony") and (g.judgments[-1]["hats"] >= 1 or len(g.judgments) >= 5):
        break
    skip_overlays()
print("ceremony", g.year, [(r["total"], r["hats"], r["awards"]) for r in g.judgments])
CAP = "11月11日。ムシュランの発表"
if v.overlay == "trophy":
    frames(105, CAP, update=False)
    tapc(v._overlay_button(), "ほめられたのは、どこ？", 55)
    if v.overlay == "awards":
        tapc(v._overlay_button(), "10の観点で、採点される", 45)
else:
    frames(70, CAP, update=False)
for cap, hold in (("審査員は、クセが強い", 45), ("ライバルも、手ごわい", 40), ("1年のまとめ。あなたの店は、何位？", 70)):
    if v.overlay:
        tapc(v._overlay_button(), cap, hold)

# 10) しめ
for _ in range(60):
    emit(title_frame, "THE SAUNA　サウナ経営シミュレーション")
ff.stdin.close(); ff.wait()
print("frames", count, "seconds", count / 30)
