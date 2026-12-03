"""紹介動画を作る: ゲームを自動で動かして 1 コマずつ撮り、ffmpeg で mp4 にする。

使い方（リポジトリの直下で）: SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_pv.py 出力.mp4
numpy・Pillow・ffmpeg が要る。台本（場面と字幕）はこのファイルの下のほう。
"""
import ctypes, os, subprocess, sys
import numpy as np
ROOT = os.path.abspath("sauna_inc"); sys.path.insert(0, ROOT); os.chdir(ROOT)
import pyxel
from PIL import Image, ImageDraw
OUT = sys.argv[1]
MAXF = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
captured = {}
pyxel.run = lambda u, d: captured.update(u=u, d=d)
tap = {"on": False}
real_btnp = pyxel.btnp
pyxel.btnp = lambda k, *a, **kw: tap["on"] if k == pyxel.MOUSE_BUTTON_LEFT else real_btnp(k, *a, **kw)
import device
device.load = lambda key=device.SAVE_KEY: None
device.save = lambda data, key=device.SAVE_KEY: None
device.load_meta = lambda: {"best_rank": 100, "cleared": ["tokyo", "city"], "bgm": False, "se": False}
device.save_meta = lambda m: None
device.clear_save = lambda: None
device.save_archive = lambda a: None
device.load_archive = lambda: []
import app as appmod
a = appmod.App()
os.chdir(ROOT)
import const as c
import text_ja as t
from view import iso as isov
from view.palette import C
W, H, K = pyxel.width, pyxel.height, 3
VW, VH = 1920, 1080
GX, GY = (VW - W * K) // 2, 70
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", "30",
                       "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
font = pyxel.Font("assets/umplus_j12r.bdf")
count = 0
marks = []  # タップの印 [x, y, 残りコマ]


def grab():
    pal = np.array([[v >> 16 & 255, v >> 8 & 255, v & 255] for v in pyxel.colors], dtype=np.uint8)
    buf = np.ctypeslib.as_array(ctypes.cast(pyxel.screen.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(H, W))
    return pal[buf]


_caps = {}


def caption_img(text):
    if text not in _caps:
        pyxel.cls(0)
        tw = font.text_width(text)
        pyxel.text((W - tw) // 2, 2, text, C["text"], font)
        strip = grab()[:16, 16:496].copy()
        _caps[text] = np.repeat(np.repeat(strip, 4, axis=0), 4, axis=1)
    return _caps[text]


BG = np.array([0x15, 0x18, 0x1e], dtype=np.uint8)


def emit(frame_rgb, caption):
    global count
    if count >= MAXF:
        return
    canvas = np.empty((VH, VW, 3), dtype=np.uint8); canvas[:] = BG
    big = np.repeat(np.repeat(frame_rgb, K, axis=0), K, axis=1)
    canvas[GY:GY + H * K, GX:GX + W * K] = big
    if marks:
        img = Image.fromarray(canvas); d = ImageDraw.Draw(img)
        for m in marks:
            r = 16 + (10 - m[2]) * 4
            cx, cy = GX + m[0] * K, GY + m[1] * K
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 210, 90), width=5)
            m[2] -= 1
        marks[:] = [m for m in marks if m[2] > 0]
        canvas = np.asarray(img)
    if caption:
        cap = caption_img(caption)
        ch, cw = cap.shape[:2]
        x0, y0 = (VW - cw) // 2, GY + H * K + 40
        region = canvas[y0:y0 + ch, x0:x0 + cw].copy()
        mask = cap.sum(axis=2) > 0
        region[mask] = cap[mask]
        canvas = canvas.copy(); canvas[y0:y0 + ch, x0:x0 + cw] = region
    ff.stdin.write(canvas.tobytes())
    count += 1


def frames(n, caption, update=True):
    for _ in range(n):
        if update:
            a.update()
        a.draw()
        shot = grab().copy()
        emit(shot, caption)


def click(x, y, caption, hold=6):
    pyxel.mouse_x, pyxel.mouse_y = x, y
    marks.append([x, y, 10])
    tap["on"] = True; a.update(); tap["on"] = False
    a.update()  # 離す
    a.draw(); emit(grab().copy(), caption)
    frames(hold, caption)


def tapc(rect, caption, hold=6):
    click((rect[0] + rect[2] // 2) * 2, (rect[1] + rect[3] // 2) * 2, caption, hold)


# 1) タイトル
CAP1 = "THE SAUNA　サウナ経営シミュレーション"
frames(60, CAP1)
title_frame = None
a.draw(); title_frame = grab().copy()
b = a.scene._buttons()["new"]; click((b[0] + 5) * 2, (b[1] + 5) * 2, CAP1, 20)
st = a.scene._start(); click((st[0] + 5) * 2, (st[1] + 5) * 2, "立地をえらんで", 14)
bx = a.scene._buttons()["start"]; click((bx[0] + 5) * 2, (bx[1] + 5) * 2, "名前をつけて、開店！", 4)
v = a.scene; v.tutorial = None; g = a.game
v.zoom_buttons = False
# 2) 開店
v.speed_index = 1
CAP2 = "小さなサウナ小屋から、はじめよう"
g.fame = 1.8
for _ in range(240):  # お客さんが入るまで少し進めておく（撮らない）
    a.update()
frames(110, CAP2)
# 3) 建てる
CAP3 = "指で置いて、建てる"
g.funds += 400_000_000
tapc(v.lay.btn_build, CAP3, 12)
for _ in range(12):
    v.panel.scroll_by(-8); frames(1, CAP3)
cards = v.panel._cards(); i = cards.index(("build", "loyly"))
tapc(v.panel._pick_rect(i), CAP3, 16)
tapc(v.panel._place_buttons()["fit"], CAP3, 14)
tapc(v.panel._place_buttons()["build"], CAP3, 6)
tapc(v.panel._place_buttons()["build"], CAP3, 30)
g.build("bath", 0, 6, "down", 4)
g.add_decor("lantern", 0, 10, "down"); g.add_decor("plant", 0, 11, "down")
frames(24, CAP3)
# 4) 内装とこだわり
CAP4 = "内装も、こだわりも、自分好みに"
tapc(v.lay.btn_build, CAP4, 8)
tapc(v.panel._pick_rect(0), CAP4, 14)
for _ in range(4):
    tapc(v.panel._look_buttons()["next"], CAP4, 16)
tapc(v.panel._look_buttons()["prev"], CAP4, 10)
tapc(v.panel._look_buttons()["prev"], CAP4, 10)
tapc(v.panel._look_buttons()["prev"], CAP4, 10)   # 和モダン
tapc(v.panel._look_buttons()["ok"], CAP4, 6)
tapc(v.panel._look_buttons()["ok"], CAP4, 20)
g.set_facade("neon")
sid = next(r["id"] for r in g.rooms if r["kind"] == "sauna")
for part, opt in (("wood", "hinoki"), ("sound", "tv"), ("light", "window"), ("aroma", "birch")):
    g.set_style(sid, part, opt); frames(10, CAP4)
wid = next(r["id"] for r in g.rooms if r["kind"] == "water")
for part, opt in (("source", "well"), ("flow", "kakenagashi")):
    g.set_style(wid, part, opt); frames(8, CAP4)
# 5) にぎわう
CAP5 = "熱波師が盛り上げ、ファンがつく"
g.candidates["aufguss"] = {"level": 3, "ask": 1600}; g.hire("aufguss")
g.candidates["clean"] = {"level": 3, "ask": 1500}; g.hire("clean")
lid = next(r["id"] for r in g.rooms if r["kind"] == "loyly")
g.set_style(lid, "move", "fan")
g.fame = 2.2; g.fans = 320.0
v.speed_index = 1
frames(150, CAP5)
# 6) 3 つのステージ（絵だけ）
from sim.game import Game
def stage_shot(stage, month, caption, n, theme=None):
    gg = Game(3, stage); gg.month = month
    if theme: gg.theme = theme
    iso = isov.Iso(W, gw=gg.width)
    for k in range(n):
        isov.LABELS = None
        isov.draw_building(iso, gg, 0, font)
        isov.scenery(iso, gg, 0)
        pyxel.frame_count  # noqa
        emit(grab().copy(), caption)
        a.update() if False else None
stage_shot("city", 0, "小江戸の町で、銭湯を継ぐ", 55)
stage_shot("mountain", 3, "湖畔の森で、丸太小屋のサウナ", 50)
stage_shot("mountain", 9, "冬は雪。薪ストーブが恋しい", 45)
# 7) ムシュラン
CAP7 = "めざせ、ムシュラン「今行くべき11施設」"
v.speed_index = 2
for _ in range(6000):
    a.update()
    if v.overlay:
        break
print("overlay", v.overlay, g.year, g.month)
frames(70, CAP7, update=False)
for _ in range(2):
    if v.overlay:
        tapc(v._overlay_button(), CAP7, 70)
# 8) しめ
for _ in range(60):
    emit(title_frame, "THE SAUNA　iPhone 向けに開発中")
ff.stdin.close(); ff.wait()
print("frames", count, "seconds", count / 30)
