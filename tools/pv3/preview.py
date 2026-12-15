"""App Store の App プレビュー（iPhone 横 1920×886・30 秒以内）。実際のアプリ（app.py）を動かして、その画面だけを撮る。
ふつうは make.py から呼ぶ。直接のとき: python3 tools/pv3/preview.py 出力.mp4 | --stills 10,20 フォルダ"""
import ctypes, json, math, os, subprocess, sys
import numpy as np, cv2
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sauna_inc"))
ARGV = [a if a.startswith("--") or a.replace(",", "").isdigit() else os.path.abspath(a) for a in sys.argv[1:]]
WORK = os.path.abspath(os.environ.get("PV_WORK", "."))  # 音のもと（効果音の時刻）を書き出す場所
sys.path.insert(0, SRC); import pyxel
_init = pyxel.init; pyxel.init = lambda *a, **k: (_init(*a, **k, headless=True), os.chdir(SRC))
os.chdir(SRC); pyxel.run = lambda u, d: None
tap = {"hit": False, "down": False}; _b, _bp = pyxel.btn, pyxel.btnp
pyxel.btnp = lambda k, *a, **kw: tap["hit"] if k == pyxel.MOUSE_BUTTON_LEFT else False
pyxel.btn = lambda k: tap["down"] if k == pyxel.MOUSE_BUTTON_LEFT else False
import device
device.screen_size = lambda: (626, 288)   # 6.9 インチの iPhone（2868×1320）と同じ幅
device.load = lambda key=None: None; device.save = lambda d, key=None: None
device.load_meta = lambda: {"best_rank": 100, "cleared": ["tokyo", "city", "mountain"], "bgm": True, "se": True, "tutorial": "done", "achievements": []}
device.save_meta = lambda m: None; device.clear_save = lambda slot=0: None; device.save_archive = lambda a: None; device.load_archive = lambda: []
device.is_touch = lambda: True
import audio
N = [0]; EV = []; rec = [False]
audio.play = lambda n: EV.append((N[0], n)) if rec[0] else None
audio.update_bgm = lambda: None
import random; random.seed(5)
import app as A
a = A.App(); import const as c, text_ja as t
from sim.game import Game
from sim import goals
goals.is_open = lambda game, key: True
from view.palette import C
W, H = pyxel.width, pyxel.height; VW, VH = 1920, 886
FONT = pyxel.Font("assets/umplus_j12r.bdf")
PAL = np.array([[v >> 16 & 255, v >> 8 & 255, v & 255] for v in pyxel.colors], np.uint8)
BUF = np.ctypeslib.as_array(ctypes.cast(pyxel.screen.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(H, W))
pyxel.frame_count = 0
TOTAL = 885
stills = None
if ARGV[0] == "--stills": stills = {int(x) for x in ARGV[1].split(",")}; os.makedirs(ARGV[2], exist_ok=True)
else:
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
        "-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-level", "4.0", "-b:v", "11M", "-minrate", "11M", "-maxrate", "11M", "-bufsize", "11M", "-x264-params", "nal-hrd=cbr", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", ARGV[0]], stdin=subprocess.PIPE)
marks = []; prev = [None]; fade = [0]; cap = ["", 0]; _c = {}

def cap_img(s):
    if s not in _c:
        keep = BUF.copy(); w = FONT.text_width(s) + 20
        pyxel.rect(0, 0, w, 20, C["ui0"]); pyxel.rectb(0, 0, w, 20, C["ui3"]); pyxel.text(10, 4, s, C["text"], FONT)
        _c[s] = PAL[BUF[0:20, 0:w]].copy(); BUF[:] = keep
    return _c[s]

def emit():
    big = cv2.resize(PAL[BUF], (W * 4, H * 4), interpolation=cv2.INTER_NEAREST); fr = cv2.resize(big, (VW, VH), interpolation=cv2.INTER_AREA)
    raw = fr.copy()
    if fade[0] > 0: fr = cv2.addWeighted(prev[0], fade[0] / 10, fr, 1 - fade[0] / 10, 0); fade[0] -= 1
    else: prev[0] = raw
    s = VW / W
    for m in marks:   # さわった所の印
        k = 12 - m[2]; cv2.circle(fr, (int(m[0] * s), int(m[1] * s)), int(22 + k * 5), (255, 210, 90), max(2, 9 - k // 2), cv2.LINE_AA); m[2] -= 1
    marks[:] = [m for m in marks if m[2] > 0]
    if cap[0]:
        im = cv2.resize(cap_img(cap[0]), None, fx=5, fy=5, interpolation=cv2.INTER_NEAREST); u = min(1, cap[1] / 8); cap[1] += 1
        x, y = (VW - im.shape[1]) // 2, int(cap[2] + (1 - (1 - (1 - u) ** 3)) * 26); r = fr[y:y + im.shape[0], x:x + im.shape[1]]; im = im[:r.shape[0]]; r[:] = cv2.addWeighted(im, u, r, 1 - u, 0)
    if stills is None: ff.stdin.write(fr.tobytes())
    elif N[0] in stills: cv2.imwrite(f"{ARGV[2]}/{N[0]:04d}.jpg", fr[..., ::-1])
    N[0] += 1

def caption(s, y=0): cap[:] = [s, 0, VH - 102]
def clean():
    v, g = a.scene, a.game
    if v.overlay: g.incident = None; v.overlay = v.overlay_data = None; v.overlay_queue.clear()
    v.notice = None; v.notice_queue.clear()
    if v.message and "完成" not in v.message: v.message = None
def play(n, keep=False, upd=True):
    for _ in range(n):
        if upd: a.update()
        if not keep: clean()
        a.draw(); emit(); pyxel.frame_count += 1
def quiet(n, keep=False):
    r, rec[0] = rec[0], False
    for _ in range(n):
        a.update(); pyxel.frame_count += 1
        if not keep: clean()
    rec[0] = r
def touch(x, y, hold=8, keep=False):
    pyxel.mouse_x, pyxel.mouse_y = int(x), int(y); marks.append([x, y, 12])
    tap.update(hit=True, down=True); play(1, keep); tap.update(hit=False); play(2, keep); tap.update(down=False); play(1, keep); play(hold, keep)
def tapc(r, hold=8, keep=False): touch((r[0] + r[2] / 2) * 2, (r[1] + r[3] / 2) * 2, hold, keep)
def cut(): fade[0] = 10
def put(g, kind, w=None):
    p = g.find_space(kind, w=w); return g.build(kind, 0, p[0], p[1], w) if p else None

# ---- 店の用意（撮らない）
a._play(Game(7, "tokyo"), new=True); v, g = a.scene, a.game; v.tutorial = None
g.funds = 400_000_000
while g.width < 19: g.extend()
lid = put(g, "loyly", 4); put(g, "bath", 3); put(g, "restaurant", 4)
for role, lv in (("aufguss", 3), ("clean", 3), ("cook", 2)): g.candidates[role] = [{"level": lv, "ask": 1500}]; g.hire(role)
for r in list(g.rooms): g.upgrade(r["id"]); g.upgrade(r["id"])
for role in ("front", "clean", "aufguss", "cook"):
    while g.train(role): pass
    g.staff[role]["wage"] = g.staff[role]["ask"]
g.loyly = 3; g.rules["sign"] = True; g.set_theme("wa"); g.set_facade("neon"); g.set_style(lid, "move", "fan")
sid = next(r["id"] for r in g.rooms if r["kind"] == "sauna"); wid = next(r["id"] for r in g.rooms if r["kind"] == "water")
g.set_style(wid, "flow", "kakenagashi"); g.set_style(sid, "sound", "tv"); g.set_style(sid, "light", "window")
g.unlocked = list(c.UNLOCK_RATING); g.fame, g.fans, g.month, g.funds = .75, 340., 13, 48_400_000
v.speed_index = 1; quiet(520); g.extend(); quiet(20); v.reset_zoom()
v.speed_index = 0
import copy, pickle
other = Game(3, "mountain")
rec[0] = True
# 1) にぎわう店
caption("自分だけのサウナを、つくる"); play(78)
# 2) 建てる
cap[0] = ""; tapc(v.lay.btn_build, 4); caption("指で置いて、建てる"); play(12); cards = v.panel._cards(); i = cards.index(("build", "open_bath"))
for k in range(12): v.panel.scroll_by(-max(0, i - 2) * 52 / 12); play(1)
tapc(v.panel._pick_rect(i), 2)
pl = v.panel.place; tgt = v.iso.p(pl["x"] + 1.5, 2.6, 0); z0, c0 = v.zoom, v._focus_point()
for k in range(1, 15):
    u = k / 14; u = u * u * (3 - 2 * u); v.zoom_free = z0 + (1.7 - z0) * u; v.center = (c0[0] + (tgt[0] - c0[0]) * u, c0[1] + (tgt[1] - c0[1]) * u); play(1)
play(16)
b = v.panel._place_buttons(); tapc(b["build"], 8)
if v.panel.place: tapc(v.panel._place_buttons()["build"], 8)
v._close_panels(); play(46)
# 3) 内装をえらぶ
v.message = None; cut(); v.zoom_free = None; v.center = None; v.reset_zoom(); caption("内装も、好きなように")
tapc(v.lay.btn_build, 2); i = v.panel._cards().index(("theme", "theme")); v.panel.scroll = 0; v.panel.scroll_by(-max(0, i - 2) * 52); play(8)
tapc(v.panel._pick_rect(i), 1); x0, y0 = v._focus_point(); v.zoom_free = 1.45; v.center = (x0 - 4, y0 + 40); play(16)
for _ in range(3): tapc(v.panel._look_buttons()["next"], 22)
g.funds = max(g.funds, 30_000_000); tapc(v.panel._look_buttons()["ok"], 8)
if v.panel.is_open and v.panel.preview(): tapc(v.panel._look_buttons()["ok"], 8)
v._close_panels(); v.center = v.zoom_free = None; play(20); print("theme", g.theme)
# 4) お客さん
cut(); caption("お客さんを、ととのえる", 190)
v.center = None; v.zoom_free = None; quiet(4)
def pick():
    for want in ("rest", "water", "warm"):
        for cu in g.customers:
            if cu.state == "use" and cu.facility and cu.facility.group == want and not cu.path and cu.floor == 0 and cu.timer > 60: return cu
for _ in range(600):
    cu = pick()
    if cu and cu.facility.group == "rest": break
    quiet(1)
x, y = v.iso.plan(cu.x + 4, cu.y + 7); v.center = (x + 6, y - 34); v.zoom_free = 2.2; play(20)
sx, sy = v.to_screen(x, y - 10); marks.append([sx, sy, 12]); v.focus.select(cu); EV.append((N[0], "tap")); play(80)
v.focus.close()
# 5) 珍客
cut(); v.center = None; v.zoom_free = None; v.reset_zoom(); caption("珍客、あらわる。どうする？")
g.incident = "gaman"; v._show_overlay("incident", {"key": "gaman"}); play(62, True)
bt = v._incident_buttons(); bt = list(bt.values()) if isinstance(bt, dict) else list(bt); tapc(bt[0], 34, True); clean()
# 6) 山あい
keep = (a.scene, a.game); a._play(other, new=True); v2, g2 = a.scene, a.game; v2.tutorial = None
g2.funds = 300_000_000; put(g2, "tent", 3); g2.set_stove(next(r["id"] for r in g2.rooms if r["kind"] == "sauna"), "wood")
g2.candidates["clean"] = [{"level": 2, "ask": 1200}]; g2.hire("clean"); g2.fame, g2.month, g2.funds = 2., 21, 12_600_000
v2.speed_index = 1; quiet(420); v2.speed_index = 0; cut(); caption("街なかでも、湖のほとりでも"); play(96)
# 7) ムシュラン
a.scene, a.game = keep; v, g = keep; v.speed_index = 2; rec[0] = False
for _ in range(60000):
    a.update(); pyxel.frame_count += 1
    if v.overlay == "incident": g.resolve_incident(0); v.overlay = v.overlay_data = None
    elif v.overlay in ("trophy", "ceremony") and (g.judgments[-1]["hats"] >= 1 or len(g.judgments) >= 5): break
    elif v.overlay: v.overlay, v.overlay_data = v.overlay_queue.pop(0) if v.overlay_queue else (None, None)
print("overlay", v.overlay, g.year, [(r["total"], r["hats"]) for r in g.judgments]); rec[0] = True
cut(); caption("めざせ、3ハットの名店"); v.overlay_age = 0; v.confetti.clear(); play(112, True)
v.overlay = None; v.overlay_queue.clear(); v.confetti.clear(); v.speed_index = 0; v.reset_zoom(); cut(); play(max(40, TOTAL - N[0]))
print("frames", N[0], N[0] / 30)
json.dump(EV, open(f"{WORK}/preview_ev.json", "w")); json.dump(N[0], open(f"{WORK}/preview_n.json", "w"))
if stills is None: ff.stdin.close(); assert ff.wait() == 0
