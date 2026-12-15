"""紹介動画を作る: ゲームを自動で動かして 1 コマずつ撮り、ffmpeg で mp4 にする。

使い方（リポジトリの直下で）: SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_pv.py 出力.mp4
numpy・Pillow・ffmpeg が要る。台本（場面と字幕）はこのファイルの下のほう。

App Store のプレビュー動画（iPhone 6.1 / 6.3 インチの枠: 1920×886・30 秒まで・音つき）は、同じ台本から作る:
  PREVIEW=1 SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_pv.py store/previews/iphone63.mp4
  ・ゲームの画面を 640×288 にして 3 倍（1920×864）で画面いっぱいに置き、字幕はいちばん上の帯（HUD）に重ねる
  ・場面ごとに早回しして、ぜんぶで PREVIEW_SECONDS に収める（場面ごとの長さは PREVIEW_CUTS）
  ・音はゲームの BGM を書き出して付ける（プレビュー動画は音の入った形でないと受けつけられない）

GIF（Pyxel のギャラリーなどに出す。3 MB まで）は、出力の名前を .gif にする:
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_pv.py store/previews/the_sauna.gif
  ・プレビュー動画と同じ台本と場面の長さで、ゲームの画面そのまま（640×288・拡大なし・圧縮のにじみなし）
  ・コマ数を GIF_FPS に落とし、色はゲームのパレットのまま。音はなし
"""
import ctypes, os, subprocess, sys
import numpy as np
FINAL = os.path.abspath(sys.argv[1])   # 作業フォルダを sauna_inc に移す前に、出力の場所を決めておく
ROOT = os.path.abspath("sauna_inc"); sys.path.insert(0, ROOT); os.chdir(ROOT)
import pyxel
from PIL import Image, ImageDraw
OUT = sys.argv[1]
GIF = FINAL.lower().endswith(".gif")
PREVIEW = os.environ.get("PREVIEW") == "1" or GIF   # GIF はプレビュー動画と同じ作り（台本・場面の長さ・字幕の場所）
GIF_FPS = 15
if PREVIEW:  # いったん全部を撮ってから、場面ごとに早回しして仕上げる
    OUT = FINAL + ".raw.mp4"
MAXF = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
captured = {}
pyxel.run = lambda u, d: captured.update(u=u, d=d)
tap = {"on": False}
real_btnp = pyxel.btnp
pyxel.btnp = lambda k, *a, **kw: tap["on"] if k == pyxel.MOUSE_BUTTON_LEFT else real_btnp(k, *a, **kw)
import device
if PREVIEW:
    device.screen_size = lambda: (640, 288)
device.load = lambda key=device.SAVE_KEY: None
device.save = lambda data, key=device.SAVE_KEY: None
device.load_meta = lambda: {"best_rank": 100, "cleared": ["tokyo", "city"], "bgm": False, "se": False,
                            "tutorial": "done", "achievements": []}
device.is_touch = lambda: True   # 実機と同じ見た目（拡大のボタンを出さない）
device.save_meta = lambda m: None
device.clear_save = lambda slot=0: None
device.save_archive = lambda a: None
device.load_archive = lambda: []
import app as appmod
a = appmod.App()
os.chdir(ROOT)
import const as c
import text_ja as t
from view import iso as isov
from view.palette import C
W, H, K = pyxel.width, pyxel.height, (1 if GIF else 3)
VW, VH = (W, H) if GIF else ((1920, 886) if PREVIEW else (1920, 1080))
GX, GY = ((VW - W * K) // 2, (VH - H * K) // 2) if PREVIEW else ((VW - W * K) // 2, 70)
CAP_K = 1 if GIF else (3 if PREVIEW else 4)
# GIF のときは、途中の動画を圧縮しない（色がにじむと GIF が大きくなる）
codec = ["-c:v", "libx264rgb", "-crf", "0", "-preset", "ultrafast"] if GIF else \
        ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart"]
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", "30",
                       "-i", "-"] + codec + [OUT], stdin=subprocess.PIPE)
font = pyxel.Font("assets/umplus_j12r.bdf")
count = 0
title_frame = None
cuts = []   # 字幕ごとの場面 [字幕, はじめのコマ, おわりのコマ]（プレビュー動画の早回しに使う）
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
        strip = grab()[:16, (W - 480) // 2:(W + 480) // 2].copy()
        _caps[text] = np.repeat(np.repeat(strip, CAP_K, axis=0), CAP_K, axis=1)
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
    if caption and not (PREVIEW and frame_rgb is title_frame):   # しめのタイトルは、ロゴが字幕の帯に隠れるので帯なし
        cap = caption_img(caption)
        ch, cw = cap.shape[:2]
        x0, y0 = (VW - cw) // 2, GY + H * K + 40
        mask = cap.sum(axis=2) > 0
        canvas = canvas.copy()
        if PREVIEW:  # 字幕の場所がないので、いちばん上の帯（日付と資金の HUD）に重ねる。下はボタンが多いので隠さない
            band = GY + c.HUD_H * c.UI_SCALE * K
            canvas[:band] = BG
            y0 = (band - ch) // 2 + 2
        region = canvas[y0:y0 + ch, x0:x0 + cw].copy()
        region[mask] = cap[mask]
        canvas[y0:y0 + ch, x0:x0 + cw] = region
    ff.stdin.write(canvas.tobytes())
    if not cuts or cuts[-1][0] != caption:
        cuts.append([caption, count, count])
    cuts[-1][2] = count + 1
    count += 1


def frames(n, caption, update=True):
    for _ in range(n):
        if update:
            a.update()
        a.draw()
        shot = grab().copy()
        emit(shot, caption)
        pyxel.flip()   # コマ数を進める（歩く・蒸気・花びら・紙ふぶきが動く）


def click(x, y, caption, hold=6):
    pyxel.mouse_x, pyxel.mouse_y = x, y
    marks.append([x, y, 10])
    tap["on"] = True; a.update(); tap["on"] = False
    a.update()  # 離す
    a.draw(); emit(grab().copy(), caption); pyxel.flip()
    frames(hold, caption)


def tapc(rect, caption, hold=6):
    click((rect[0] + rect[2] // 2) * 2, (rect[1] + rect[3] // 2) * 2, caption, hold)


from sim.game import Game  # noqa: E402


def skip_overlays():
    v, g = a.scene, a.game
    if getattr(v, "overlay", None):
        if v.overlay == "incident":
            g.incident = None
        v.overlay = v.overlay_data = None
        v.overlay_queue.clear()


def run_quiet(n):
    """撮らずに進める（知らせは閉じる）。"""
    for _ in range(n):
        a.update()
        skip_overlays()


def play(n, caption):
    """撮りながら進める（知らせは閉じる）。"""
    for _ in range(n):
        a.update()
        skip_overlays()
        a.scene.message = None if getattr(a.scene, "message", None) and "実績" in a.scene.message else a.scene.message
        a.draw()
        emit(grab().copy(), caption)
        pyxel.flip()


def put(game, kind, w=None):
    """置ける場所（ロビー / 浴場の屋内 / 屋外）を左から探して建てる。"""
    for width in ([w, w - 1, w - 2] if w else [None]):  # 入らなければ、少しせまくして置く
        place = game.find_space(kind, w=width)
        if place:
            return game.build(kind, 0, place[0], place[1], width)
    return None


def zoom_to(z, center, n, caption):
    """n コマかけて、拡大と見るところをなめらかに動かす。"""
    v = a.scene
    z0, c0 = v.zoom, v._focus_point()
    for k in range(1, n + 1):
        u = k / n
        u = u * u * (3 - 2 * u)
        v.zoom_free = z0 + (z - z0) * u
        v.center = (c0[0] + (center[0] - c0[0]) * u, c0[1] + (center[1] - c0[1]) * u)
        play(1, caption)


# 1) タイトル
CAP1 = "THE SAUNA　サウナ経営シミュレーション"
# プレビュー動画での、場面（字幕）ごとの長さ（秒）。下の台本の字幕と同じ文で書く。0 は入れない場面
PREVIEW_CUTS = {
    # Apple の手引き（App Store asset best practices）に合わせる: はじめの数秒で見せ場を出す・短すぎるカットと
    # 速すぎる動きを避ける・くり返し再生でつながる。早回しは 1.7 倍まで、1 場面は 1.6 秒以上にしてある
    CAP1: 1.6, "舞台をえらんで": 0, "名前をつけて、開店！": 0,
    "小さなサウナ小屋から、はじめよう": 2.6, "指で置いて、建てる": 3.2, "内装も、こだわりも、自分好みに": 4.0,
    "ロウリュの蒸気。熱波師にはファンがつく": 3.6, "サウナー、風呂好き、家族連れ、仕事帰り": 0,
    "珍客とハプニング。どう対応する？": 3.0, "小江戸の町で、銭湯を継ぐ": 2.0, "湖畔の森の丸太小屋。冬は雪": 2.0,
    "めざせ、ムシュラン「今行くべき11施設」": 3.0, "部門賞は、何がほめられたのかも分かる": 0, "10の観点で採点される": 0,
    "クセの強い審査員たち": 2.0, "ライバルと比べ合う": 0, "1年のまとめと、店の称号をシェア": 2.0,
}
frames(55, CAP1)
a.draw(); title_frame = grab().copy()
b = a.scene._buttons()["new"]; click((b[0] + 5) * 2, (b[1] + 5) * 2, CAP1, 16)
st = a.scene._start(); click((st[0] + 5) * 2, (st[1] + 5) * 2, "舞台をえらんで", 12)
bx = a.scene._buttons()["start"]; click((bx[0] + 5) * 2, (bx[1] + 5) * 2, "名前をつけて、開店！", 4)
v = a.scene; v.tutorial = None; g = a.game
from sim import goals
goals.is_open = lambda game, key: True   # 撮影では、目標で開く機能（内装・こだわり・飾りなど）を最初から使う

# 2) 開店: 小さな店に、お客さんが来る
CAP2 = "小さなサウナ小屋から、はじめよう"
g.fame = 1.2
v.speed_index = 1
run_quiet(260)
play(100, CAP2)

# 3) 建てる
CAP3 = "指で置いて、建てる"
g.funds += 400_000_000
while g.extend():  # 舞台いっぱいまで広げておく
    pass
tapc(v.lay.btn_build, CAP3, 10)
cards = v.panel._cards(); i = cards.index(("build", "loyly"))
for _ in range(10):
    v.panel.scroll_by(-(i - 1) * 52 / 10); frames(1, CAP3)
tapc(v.panel._pick_rect(i), CAP3, 16)
tapc(v.panel._place_buttons()["plus"] if "plus" in v.panel._place_buttons() else v.panel._place_buttons()["w+"], CAP3, 10)
tapc(v.panel._place_buttons()["build"], CAP3, 6)
tapc(v.panel._place_buttons()["build"], CAP3, 24)
lid = next(r["id"] for r in g.rooms if r["kind"] == "loyly")
put(g, "bath", 4)
put(g, "restaurant", 4)
play(30, CAP3)

# 4) 内装とこだわり
CAP4 = "内装も、こだわりも、自分好みに"
tapc(v.lay.btn_build, CAP4, 8)
cards = v.panel._cards(); i = cards.index(("theme", "theme"))   # 内装のテーマ
v.panel.scroll = 0
for _ in range(8):
    v.panel.scroll_by(-(i - 1) * 52 / 8); frames(1, CAP4)
tapc(v.panel._pick_rect(i), CAP4, 12)
for _ in range(4):
    tapc(v.panel._look_buttons()["next"], CAP4, 14)
for _ in range(4):
    tapc(v.panel._look_buttons()["prev"], CAP4, 7)   # 和モダンにもどる
tapc(v.panel._look_buttons()["ok"], CAP4, 6)
tapc(v.panel._look_buttons()["ok"], CAP4, 16)
g.set_facade("neon")
sid = next(r["id"] for r in g.rooms if r["kind"] == "sauna")
for part, opt in (("wood", "hinoki"), ("sound", "tv"), ("light", "window"), ("aroma", "birch")):
    g.set_style(sid, part, opt); play(8, CAP4)
wid = next(r["id"] for r in g.rooms if r["kind"] == "water")
for part, opt in (("source", "well"), ("flow", "kakenagashi")):
    g.set_style(wid, part, opt); play(6, CAP4)
for kind, x in (("lantern", g.width - 2), ("plant", g.width - 1)):
    g.add_decor(kind, 0, x, "down"); play(8, CAP4)

# ちゃんと回る店にする（グレード・スタッフ）。ここは撮らない
for room in list(g.rooms):
    g.upgrade(room["id"]); g.upgrade(room["id"])
for role, lv in (("aufguss", 3), ("clean", 3), ("cook", 2)):
    g.candidates[role] = [{"level": lv, "ask": 1500}]; g.hire(role)
for role in ("front", "clean", "aufguss", "cook"):
    while g.train(role):
        pass
    g.staff[role]["wage"] = g.staff[role]["ask"]
g.loyly, g.rules["sign"] = 3, True
g.set_style(lid, "wood", "kelo"); g.set_style(lid, "move", "fan")
g.fame, g.fans, g.funds = 0.9, 340.0, 46_000_000
run_quiet(500)

# 5) ロウリュ: 熱波師のいるサウナ室に寄る
CAP5 = "ロウリュの蒸気。熱波師にはファンがつく"
room = g.room(lid)
isov.LOYLY_CYCLE = 170           # 撮影のあいだは、蒸気をこまめに立てる（ゲームでは 12 秒ごと）
target = v.iso.p(room["x"] + room["w"] - 1, room["y"] + 1.5, 14)
zoom_to(3.0, target, 30, CAP5)
play(130, CAP5)
isov.LOYLY_CYCLE = 360
zoom_to(2.0, v._focus_point(), 1, CAP5)
v.zoom_free, v.center = None, None

# 6) お客さん: 客層で見た目がちがう
CAP6 = "サウナー、風呂好き、家族連れ、仕事帰り"
target = v.iso.p(5, 4, 6)
zoom_to(3.0, target, 24, CAP6)
play(80, CAP6)
v.zoom_free, v.center = None, None

# 7) 珍客
CAP7 = "珍客とハプニング。どう対応する？"
g.incident = "gaman"
v._show_overlay("incident", {"key": "gaman"})
frames(55, CAP7, update=False)
tapc(v._incident_buttons()[1], CAP7, 60)
if v.overlay:
    tapc(v._overlay_button(), CAP7, 6)

# 8) ほかの舞台
keep = g
a._play(Game(5, "city"), new=True)
a.scene.tutorial = None; a.game.fame = 1.8; a.scene.speed_index = 1
run_quiet(300)
play(70, "小江戸の町で、銭湯を継ぐ")
a._play(Game(3, "mountain"), new=True)
a.scene.tutorial = None; a.game.fame = 2.0; a.game.month = 21; a.scene.speed_index = 1
a.game.funds = 10 ** 8; put(a.game, "tent", 3)
run_quiet(300)
play(75, "湖畔の森の丸太小屋。冬は雪")

# 9) ムシュラン
a._play(keep, new=False)
v = a.scene; v.tutorial = None; g = a.game
v.speed_index = 2
for _ in range(30000):   # ハットを取る年の発表まで進める
    a.update()
    if v.overlay in ("trophy", "ceremony") and (g.judgments[-1]["hats"] >= 1 or len(g.judgments) >= 5):
        break
    skip_overlays()
print("ceremony", g.year, [(r["total"], r["hats"]) for r in g.judgments])
if v.overlay == "trophy":  # 受賞のお祝い（ハットが 1 つずつ飛びこむ）
    frames(110, "めざせ、ムシュラン「今行くべき11施設」", update=False)
    tapc(v._overlay_button(), "部門賞は、何がほめられたのかも分かる", 60)
    if v.overlay == "awards":
        tapc(v._overlay_button(), "10の観点で採点される", 50)
else:
    frames(80, "めざせ、ムシュラン「今行くべき11施設」", update=False)
tapc(v._overlay_button(), "クセの強い審査員たち", 75)
tapc(v._overlay_button(), "ライバルと比べ合う", 50)
tapc(v._overlay_button(), "1年のまとめと、店の称号をシェア", 75)

# 10) しめ
for _ in range(60):
    emit(title_frame, CAP1 if PREVIEW else "THE SAUNA　iPhone 向けに開発中")
ff.stdin.close(); ff.wait()
print("frames", count, "seconds", count / 30)
for cap, a0, b0 in cuts:
    print(f"  {b0 - a0:5d} コマ  {cap}")

if PREVIEW:
    # 場面ごとの長さ（秒）。ここにない場面は PREVIEW_REST 秒。もとより短くはしない（早回しだけ）
    PREVIEW_SECONDS = 29.0
    PREVIEW_REST = 1.2
    cuts = [x for x in cuts if PREVIEW_CUTS.get(x[0], PREVIEW_REST) > 0]
    if cuts and cuts[0][0] == CAP1:   # はじめのタイトルは入れない（お店の場面から始める。タイトルは最後に出る）
        cuts = cuts[1:]
    total = sum(min((b0 - a0) / 30, PREVIEW_CUTS.get(cap, PREVIEW_REST)) for cap, a0, b0 in cuts)
    scale = min(1.0, PREVIEW_SECONDS / total)   # それでも長ければ、全体をもう少し早回し
    parts, names = [], []
    for i, (cap, a0, b0) in enumerate(cuts):
        want = min((b0 - a0) / 30, PREVIEW_CUTS.get(cap, PREVIEW_REST)) * scale
        speed = want / ((b0 - a0) / 30)
        parts.append(f"[0:v]trim=start_frame={a0}:end_frame={b0},setpts=(PTS-STARTPTS)*{speed:.5f}[v{i}]")
        names.append(f"[v{i}]")
    graph = ";".join(parts) + ";" + "".join(names) + f"concat=n={len(cuts)}:v=1:a=0,fps=30[v]"
    if GIF:  # 音なし。コマを落として、ゲームのパレット（16 色）のまま GIF に
        pal = FINAL + ".pal.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", OUT, "-filter_complex",
                        graph + f";[v]fps={GIF_FPS},palettegen=max_colors=32:stats_mode=full[p]", "-map", "[p]", pal], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", OUT, "-i", pal, "-filter_complex",
                        graph + f";[v]fps={GIF_FPS}[g];[g][1:v]paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", FINAL],
                       check=True)
        os.remove(OUT)
        os.remove(pal)
        print("gif", FINAL, os.path.getsize(FINAL) // 1024, "KB")
        sys.exit(0)
    wav = FINAL + ".bgm.wav"
    import audio
    audio.setup()
    pyxel.musics[0].save(wav, 40)   # ゲームの BGM を 40 秒ぶん書き出す（動画の長さで切る。書き出しは音が小さいので上げる）
    wav = wav if os.path.exists(wav) else wav + ".wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", OUT, "-i", wav, "-filter_complex", graph,
                    "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0",
                    "-pix_fmt", "yuv420p", "-crf", "17", "-r", "30", "-c:a", "aac", "-b:a", "256k", "-ar", "44100",
                    "-ac", "2", "-af", "volume=15dB,afade=t=out:st=27.5:d=1.5", "-shortest", "-t", "30",
                    "-movflags", "+faststart", FINAL], check=True)
    os.remove(OUT)
    os.remove(wav)
    print("preview", FINAL)
