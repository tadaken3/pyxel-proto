"""App Store 用のスクリーンショットを作る: ゲームを自動で動かして見せ場を撮り、字幕をつける。

使い方（リポジトリの直下で）:
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_store_shots.py iphone
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_store_shots.py iphone65
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_store_shots.py iphone63
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_store_shots.py ipad
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_store_shots.py art     （商品ページのヘッダーと、検索結果用の画像）
出力: store/creative/header.png（3840×1646）・search.png（3840×2560）、store/screenshots/iphone69/（2868×1320）、iphone65/（2778×1284）、iphone63/（2622×1206）、ipad13/（2752×2064）
numpy と Pillow が要る。ゲームの画面は整数倍に拡大する（ドットがにじまない）。場面と字幕は下の SHOTS。
"""
import ctypes
import os
import sys

import numpy as np

DEVICE = sys.argv[1] if len(sys.argv) > 1 else "iphone"
# 端末: (出力の幅, 高さ, ゲームの画面の幅, 拡大の倍率, 出力のフォルダ)
# 字幕の倍率も端末ごと。App Store Connect が受けつける大きさは、端末の枠ごとに決まっている:
#   iphone   … 6.9 インチ（Dynamic Island・大）  2868×1320
#   iphone65 … 6.5 インチ（Face ID・大）         2778×1284
#   iphone63 … 6.3 インチ（Dynamic Island・中）  2622×1206
SPEC = {"iphone": (2868, 1320, 640, 4, "iphone69", 7), "iphone65": (2778, 1284, 640, 4, "iphone65", 5),
        "iphone63": (2622, 1206, 640, 3, "iphone63", 8), "ipad": (2752, 2064, 512, 5, "ipad13", 9),
        "art": (0, 0, 640, 1, "../creative", 1)}[DEVICE]   # art: ヘッダーと検索結果用の画像（下の ART）
VW, VH, GAME_W, K, FOLDER, CAP_SCALE = SPEC
PHONE = DEVICE.startswith("iphone")
ROOT = os.path.abspath("sauna_inc")
OUT = os.path.abspath(os.path.join("store", "screenshots", FOLDER))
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

device.screen_size = lambda: (GAME_W, 288)
device.load = lambda key=device.SAVE_KEY: None
device.save = lambda data, key=device.SAVE_KEY: None
device.load_meta = lambda: {"best_rank": 100, "cleared": ["tokyo", "city"], "bgm": False, "se": False,
                            "tutorial": "done", "achievements": []}
device.save_meta = lambda m: None
device.clear_save = lambda slot=0: None
device.save_archive = lambda a: None
device.load_archive = lambda: []
device.is_touch = lambda: True   # 実機と同じ見た目（拡大のボタンを出さない）
import app as appmod  # noqa: E402

a = appmod.App()
os.chdir(ROOT)
import const as c  # noqa: E402
from sim import goals  # noqa: E402
from sim.game import Game  # noqa: E402
from view.palette import C  # noqa: E402

W, H = pyxel.width, pyxel.height
font = pyxel.Font("assets/umplus_j12r.bdf")
PAL = None


def grab():
    pal = np.array([[v >> 16 & 255, v >> 8 & 255, v & 255] for v in pyxel.colors], dtype=np.uint8)
    buf = np.ctypeslib.as_array(ctypes.cast(pyxel.screen.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(H, W))
    return pal[buf].copy()


def rgb(name):
    v = pyxel.colors[C[name]]
    return (v >> 16 & 255, v >> 8 & 255, v & 255)


def caption_image(text, scale):
    """字幕（ゲームのフォントを整数倍に）。"""
    pyxel.cls(0)
    tw = font.text_width(text)
    pyxel.text(2, 2, text, C["text"], font)
    strip = grab()[:16, :tw + 4]
    big = np.repeat(np.repeat(strip, scale, axis=0), scale, axis=1)
    return big, big.sum(axis=2) > 0


def save(index, caption, frame):
    """図面の紙（紺の方眼）の上に、字幕とゲームの画面を置く。"""
    canvas = np.empty((VH, VW, 3), dtype=np.uint8)
    canvas[:] = rgb("bp0")
    for x in range(0, VW, 48):
        canvas[:, x:x + 2] = rgb("bp1")
    for y in range(0, VH, 48):
        canvas[y:y + 2, :] = rgb("bp1")
    for x in range(0, VW, 240):
        canvas[:, x:x + 3] = rgb("bp2")
    for y in range(0, VH, 240):
        canvas[y:y + 3, :] = rgb("bp2")
    gw, gh = W * K, H * K
    cap, mask = caption_image(caption, CAP_SCALE)
    cap_h = cap.shape[0]
    space = VH - gh
    if space >= cap_h + 30:          # 上に字幕、下にゲーム
        cy = (space - cap_h) // 2 if PHONE else space // 2 - cap_h
        gy = space if PHONE else space // 2 + 60
        if PHONE and space > cap_h * 2:   # 余白が大きい端末: 字幕とゲームを、たてにまとめて真ん中へ
            cy = (space - cap_h - 40) // 2
            gy = cy + cap_h + 40
    else:
        cy, gy = 10, VH - gh
    gx = (VW - gw) // 2
    gy = min(gy, VH - gh)
    canvas[gy - 6:gy + gh + 6, gx - 6:gx + gw + 6] = rgb("bpline")       # 白い枠
    canvas[gy:gy + gh, gx:gx + gw] = np.repeat(np.repeat(frame, K, axis=0), K, axis=1)
    cx = (VW - cap.shape[1]) // 2
    region = canvas[cy:cy + cap_h, cx:cx + cap.shape[1]]
    region[mask] = rgb("bpline")
    path = os.path.join(OUT, f"{index:02d}.png")
    Image.fromarray(canvas).save(path, optimize=True)
    print(path, f"{VW}x{VH}")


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


def shot():
    a.scene.message = None   # 知らせの帯は写さない
    a.scene.confetti.clear()
    a.draw()
    return grab()


def put(game, kind, w=None):
    """置ける場所（ロビー / 浴場の屋内 / 屋外）を左から探して建てる。"""
    x, side = game.find_space(kind, w=w)
    return game.build(kind, 0, x, side, w)


# --- 1. にぎわう店 -----------------------------------------------------------
a._play(Game(7, "tokyo"), new=True)
v, g = a.scene, a.game
v.tutorial = None
g.funds = 400_000_000
while g.width < 19:
    g.extend()
lid = put(g, "loyly", 4)
put(g, "bath", 3)
put(g, "restaurant", 4)
for role, lv in (("aufguss", 3), ("clean", 3), ("cook", 2)):
    g.candidates[role] = [{"level": lv, "ask": 1500}]
    g.hire(role)
for room in list(g.rooms):          # ちゃんと回る店にする: グレードを上げ、受付を速くし、スタッフを育てる
    g.upgrade(room["id"])
    g.upgrade(room["id"])
for role in ("front", "clean", "aufguss", "cook"):
    while g.train(role):
        pass
    g.staff[role]["wage"] = g.staff[role]["ask"]   # 希望どおり払う（低いと、やる気が下がって辞める）
g.loyly = 3
g.rules["sign"] = True
g.set_theme("wa")
g.set_facade("neon")
sid = next(r["id"] for r in g.rooms if r["kind"] == "sauna")
for part, opt in (("wood", "hinoki"), ("sound", "tv"), ("light", "window"), ("aroma", "birch")):
    g.set_style(sid, part, opt)
wid = next(r["id"] for r in g.rooms if r["kind"] == "water")
for part, opt in (("source", "well"), ("flow", "kakenagashi")):
    g.set_style(wid, part, opt)
g.set_style(lid, "wood", "kelo")
g.set_style(lid, "move", "fan")
g.add_decor("lantern", 0, g.width - 1, "down")
g.fame, g.fans, g.month, g.funds = 1.3, 340.0, 13, 28_400_000
g.goal = len(goals.GOALS)   # 育った店: 序盤の目標はぜんぶ済んでいる（下の帯に、最初の目標を出さない）
v.speed_index = 1
run(520)
v.reset_zoom()            # 建てたときに見る場所が動いている。店の正面（入口の側）にもどす

# --- ヘッダーと検索結果用の画像（App Store の「クリエイティブアセット」）-----------------
# お店の絵だけ（HUD もボタンも字もなし）を整数倍にして、画像いっぱいに敷く。
# どちらも、大事なものは真ん中の「セーフエリア」に入れる決まり（端は端末によって切れる・字が重なる）:
#   ヘッダー   3840×1646（21:9）  セーフエリア 1646×661（左上 1097, 493）
#   検索結果   3840×2560（3:2）   セーフエリア 2168×1030（左上 836, 765）
# 真ん中に来るのは、サウナ室と水風呂のあたり（見る場所の真ん中 = 画像の真ん中）。
ART = {"header": (3840, 1646, 6), "search": (3840, 2560, 9)}   # 名前: (幅, 高さ, 拡大の倍率)
# ロゴを入れた版（header_logo.png・search_logo.png）: セーフエリアの上のほうに、タイトル画面と同じ点のロゴと
# ひとことを、図面の紙の札にのせて置く。お店は、そのぶん下へずらす。
# 名前: (セーフエリアの左上 x, y, 幅, ロゴの 1 点の大きさ, ひとことの倍率, お店を下へずらす量（ゲームの px）)
ART_LOGO = {"header": (1097, 493, 1646, 18, 5, 46), "search": (836, 765, 2168, 26, 7, 40)}


def logo_plate(dot, cap_scale):
    """ロゴ（5×7 の点の字）とひとことを、紺の札にのせた絵。"""
    import text_ja as t
    from view.title import _GLYPHS, LOGO
    cap, mask = caption_image(t.TITLE_SUB, cap_scale)
    lw = (len(LOGO) * 6 - 1) * dot
    pad = dot * 2
    w = max(lw, cap.shape[1]) + pad * 2
    h = pad + 7 * dot + dot + cap.shape[0] + pad // 2
    plate = np.empty((h, w, 3), dtype=np.uint8)
    plate[:] = rgb("bp0")
    edge = max(4, dot // 4)
    for sl in (np.s_[:edge, :], np.s_[-edge:, :], np.s_[:, :edge], np.s_[:, -edge:]):
        plate[sl] = rgb("bpline")
    x0 = (w - lw) // 2
    for i, ch in enumerate(LOGO):
        for row, line in enumerate(_GLYPHS[ch]):
            for col, bit in enumerate(line):
                if bit == "1":
                    px0, py0 = x0 + (i * 6 + col) * dot, pad + row * dot
                    plate[py0:py0 + dot - dot // 5, px0:px0 + dot - dot // 5] = rgb("bpline")
    cx, cy = (w - cap.shape[1]) // 2, pad + 8 * dot
    region = plate[cy:cy + cap.shape[0], cx:cx + cap.shape[1]]
    region[mask] = rgb("bpdim")
    return plate


def clean_scene(zoom, focus):
    """UI のない、お店の絵（客・湯気・看板つき）。view/main_view.py の _share と同じ描き方。"""
    from view import iso as isov
    v._draw_scene()
    isov.steam(v.iso, g, v.floor)
    isov.LABELS = []          # 「待ち 22」の札は絵に入れない（集めて捨てる）
    v._draw_guests(solid=True)
    isov.scenery(v.iso, g, v.floor)
    isov.LABELS = None
    keep = (v.zoom_free, v.center)
    v.zoom_free, v.center = zoom, focus
    v._present_world()
    for fn, x, y, args in v.scene_labels:
        sx, sy = v.to_screen(x, y)
        fn(round(sx), round(sy), *args)
    v.zoom_free, v.center = keep
    return grab(), v._anchor()   # 絵と、見る場所の真ん中が写っている点（画面の px）


if DEVICE == "art":
    room = next(r for r in g.rooms if r["kind"] == "sauna")
    focus = v.iso.p(room["x"] + room["w"] / 2 + 1.5, room["y"] + room["d"] / 2, 8)   # サウナ室と水風呂のあいだ
    for name, (aw, ah, k) in ART.items():
        frame, (ax, ay) = clean_scene(1.0, focus)
        big = np.repeat(np.repeat(frame, k, axis=0), k, axis=1)
        # 見る場所の真ん中を、画像の真ん中へ（はみ出すぶんは、絵のある範囲に収める）
        x0 = max(0, min(big.shape[1] - aw, round(ax * k) - aw // 2))
        y0 = max(0, min(big.shape[0] - ah, round(ay * k) - ah // 2))
        assert big.shape[0] >= ah and big.shape[1] >= aw, (name, big.shape)
        path = os.path.join(OUT, name + ".png")
        Image.fromarray(big[y0:y0 + ah, x0:x0 + aw]).save(path, optimize=True)
        print(path, f"{aw}x{ah}")
        # ロゴを入れた版: お店を下へずらして撮りなおし、セーフエリアの上に札を置く
        sx, sy, sw, dot, cap_scale, down = ART_LOGO[name]
        frame, (ax, ay) = clean_scene(1.0, (focus[0], focus[1] - down))
        art = np.repeat(np.repeat(frame, k, axis=0), k, axis=1)[y0:y0 + ah, x0:x0 + aw].copy()
        plate = logo_plate(dot, cap_scale)
        assert plate.shape[1] <= sw, (name, plate.shape)
        px0, py0 = sx + (sw - plate.shape[1]) // 2, sy + 8
        art[py0:py0 + plate.shape[0], px0:px0 + plate.shape[1]] = plate
        path = os.path.join(OUT, name + "_logo.png")
        Image.fromarray(art).save(path, optimize=True)
        print(path, f"{aw}x{ah}")
    sys.exit(0)
save(1, "自分だけのサウナを作って、ととのえよう", shot())

# --- 2. 建てる --------------------------------------------------------------
g.funds += 30_000_000
g.extend()                # 右に 2 列ぶん増築して、空きを作る
g.funds = 31_200_000
tapc(v.lay.btn_build)
cards = v.panel._cards()
i = cards.index(("build", "jet"))   # 都心の 1 階に屋外はない（露天風呂は屋上）。屋内に置けるお風呂で見せる
v.panel.scroll = 0
v.panel.scroll_by(-max(0, i - 2) * 52)
a.update()
tapc(v.panel._pick_rect(i))   # ジェットバスをえらぶ → 空いている所に枠が出る
a.update()
assert v.panel.place, "建てる枠が出ていない"
p_ = v.panel.place                      # 枠が画面に入るように、見るところを右へ
v.center = v.iso.p(p_["x"] - 1, 4.5, 12)
save(2, "指で置いて、建てる。配置も広さも自由", shot())
v._close_panels()
v.center = None

# --- 3. こだわり（部屋のパネル）-----------------------------------------------
v.panel.open_room(sid)
v.selected = sid
cards = v.panel._cards()
first = next(k for k, cd in enumerate(cards) if cd[0].startswith("style:"))
v.panel.scroll_by(-first * 74)
a.update()
save(3, "木も、テレビも、香りも。こだわりは自分しだい", shot())
v._close_panels()

# --- 4. 珍客 ----------------------------------------------------------------
g.incident = "gaman"
v._show_overlay("incident", {"key": "gaman"})
save(4, "珍客とハプニング。どう対応する？", shot())
g.incident = None
v.overlay = v.overlay_data = None

# --- 5. 山あいの冬 -----------------------------------------------------------
keep_game = g
a._play(Game(3, "mountain"), new=True)
v2, g2 = a.scene, a.game
v2.tutorial = None
g2.funds = 300_000_000
put(g2, "tent", 3)
g2.set_stove(next(r["id"] for r in g2.rooms if r["kind"] == "sauna"), "wood")
g2.candidates["clean"] = [{"level": 2, "ask": 1200}]
g2.hire("clean")
g2.fame, g2.month, g2.funds = 2.0, 21, 12_600_000
g2.goal = len(goals.GOALS)
v2.speed_index = 1
for _ in range(420):
    a.update()
    if v2.overlay:
        g2.incident = None
        v2.overlay = v2.overlay_data = None
save(5, "都心・小江戸・湖畔の森。3つの舞台", shot())

# --- 6. ムシュランの発表と、年間レポート ----------------------------------------
a._play(keep_game, new=False)
v, g = a.scene, a.game
v.tutorial = None
v.speed_index = 2
for _ in range(30000):   # ハットを取る年の発表まで進める（取れなければ 5 年目まで）
    a.update()
    if v.overlay == "incident":
        g.resolve_incident(0)
        v.overlay = v.overlay_data = None
    elif v.overlay == "ceremony" and (g.judgments[-1]["hats"] >= 1 or len(g.judgments) >= 5):
        break
    elif v.overlay:  # ほかの知らせ（スタッフが辞めた、など）は閉じて、次に並んでいるものへ
        v.overlay, v.overlay_data = v.overlay_queue.pop(0) if v.overlay_queue else (None, None)
print("overlay", v.overlay, g.year, [(r["total"], r["hats"]) for r in g.judgments])
save(6, "めざせムシュラン「今行くべき11施設」", shot())
for _ in range(4):
    if v.overlay and v.overlay != "report":
        tapc(v._overlay_button())
if v.overlay == "report":
    save(7, "1年のまとめと、店の称号をシェア", shot())
