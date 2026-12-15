"""THE SAUNA PV 第3弾「一滴」。ゲームの描画コード（view/）をそのまま呼んで、自前のカメラで撮る。

ふつうは make.py から呼ぶ。直接のとき: python3 tools/pv3/pv3.py 出力.mp4 / --stills 20,100 出力フォルダ（コマ番号の静止画）
版は環境変数で切り替える（どれもなければ横長 1920×1080）:
  VERT=1 縦長 / LIVE=1 最後の枠が「配信中」/ STORE=1 App プレビュー / SPV=1 検索結果（PV の流用）/ SEARCH=1 search.py が使う
台本は「# 台本」の下のコマ番号（30fps・1 拍 = 18 コマ）と、world_frame・target・hero。音（sound.py）も同じ番号を見る。
"""
import ctypes, math, os, random, subprocess, sys
import numpy as np, cv2
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sauna_inc"))
sys.path.insert(0, SRC); ARGV = [a if a.startswith("--") or a.replace(",", "").isdigit() else os.path.abspath(a) for a in sys.argv[1:]]; os.chdir(SRC)
import pyxel
VERT = bool(os.environ.get('VERT'))  # 縦長（1080×1920）
W, H = 640, (480 if VERT or os.environ.get('SEARCH') or os.environ.get('SPV') else 288)
pyxel.init(W, H, fps=30, headless=True)
pyxel.frame_count = 0; os.chdir(SRC)
import const as c, text_ja as t
from view import gfx, palette, iso as isov, blueprint as bp, uikit, title as titlemod
from view.palette import C, PALETTE
palette.setup()
from view.main_view import MainView
from sim.game import Game
from sim import goals
goals.is_open = lambda game, key: True
FONT = pyxel.Font("assets/umplus_j12r.bdf"); SMALL = pyxel.Font("assets/umplus_j10r.bdf"); UI = gfx.UIFont(FONT)
LIVE = bool(os.environ.get('LIVE'))  # 配信開始後の版
SEARCH = bool(os.environ.get('SEARCH'))  # App Store の検索結果（3:2）
STORE = bool(os.environ.get('STORE'))  # App プレビュー（2340×1080 で描いて 1920×886 に縮める。30 秒以内・日付なし）
SPV = bool(os.environ.get('SPV'))  # 検索結果（3:2）の PV 流用版。1920×1280 で描いて 2 倍。最後が冒頭につながる
VW, VH, B = (1920, 1280, 18) if SPV else (2340, 1080, 18) if STORE else (3840, 2560, 18) if SEARCH else (1080, 1920, 18) if VERT else (1920, 1080, 18)
OY4 = 25 if SPV else 0
GX, GY = VW // 4, VH // 4            # 図面の画面（4 倍して使う）
CX, CY = VW / 2, (640 if SPV else 1300 if SEARCH else 880 if VERT else 540)  # 店の絵を見せる真ん中
BGH = 420 if VERT or SEARCH or SPV else 288
KEY = 0
PAL = np.array([[v >> 16 & 255, v >> 8 & 255, v & 255] for v in pyxel.colors], np.uint8)
rgb = lambda n: tuple(int(v) for v in ((PALETTE[n] >> 16) & 255, (PALETTE[n] >> 8) & 255, PALETTE[n] & 255))
BUF = np.ctypeslib.as_array(ctypes.cast(pyxel.screen.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(H, W))
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
def seg(f, a, b): return clamp((f - a) / (b - a))
def ease(u): return u * u * (3 - 2 * u)
def out(u): return 1 - (1 - u) ** 3
def back(u, s=1.9): u -= 1; return 1 + u * u * ((s + 1) * u + s)
def mix(a, b, u): return a + (b - a) * u
def ring(k, amp=1., tau=5., w=.85): return 0. if k < 0 else amp * math.exp(-k / tau) * math.cos(k * w)

def grab(x=0, y=0, w=W, h=H, key=KEY):
    """RGBA（key 色は透明）"""
    b = BUF[y:y + h, x:x + w]
    o = np.empty(b.shape + (4,), np.uint8); o[..., :3] = PAL[b]; o[..., 3] = np.where(b == key, 0, 255) if key is not None else 255
    return o

def place(dst, img, sx, sy, ox, oy, alpha=1., dark=0.):
    """img(RGBA) を、ピクセルのふちを保ったまま拡大して (ox,oy)=左上 に重ねる"""
    h, w = img.shape[:2]
    if min(sx, sy) < .05: return dst
    x0 = max(0, int(math.floor(-ox / sx))); x1 = min(w, int(math.ceil((VW - ox) / sx)) + 1)
    y0 = max(0, int(math.floor(-oy / sy))); y1 = min(h, int(math.ceil((VH - oy) / sy)) + 1)
    if x1 <= x0 or y1 <= y0: return dst
    crop = img[y0:y1, x0:x1]
    X0, Y0 = ox + x0 * sx, oy + y0 * sy
    bx0, by0 = max(0, int(X0)), max(0, int(Y0)); bx1, by1 = min(VW, int(X0 + (x1 - x0) * sx) + 2), min(VH, int(Y0 + (y1 - y0) * sy) + 2)
    if bx1 <= bx0 or by1 <= by0: return dst
    n = max(1, int(math.ceil(max(sx, sy))))
    pm = crop.copy(); pm[pm[..., 3] == 0] = 0
    big = cv2.resize(pm, None, fx=n, fy=n, interpolation=cv2.INTER_NEAREST)
    M = np.float32([[sx / n, 0, X0 - bx0], [0, sy / n, Y0 - by0]])
    wimg = cv2.warpAffine(big, M, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR)
    if alpha < 1: wimg = cv2.convertScaleAbs(wimg, alpha=alpha)
    roi = dst[by0:by1, bx0:bx1]
    inv = cv2.cvtColor(255 - wimg[..., 3], cv2.COLOR_GRAY2BGR)
    roi[:] = cv2.add(wimg[..., :3], cv2.multiply(roi, inv, scale=1 / 255))
    return dst

_tc = {}
def text_img(s, col="text", font=FONT, edge="line"):
    k = (s, col, edge, font is FONT)
    if k not in _tc:
        pyxel.cls(KEY); w = font.text_width(s) + 4
        for dx in (-1, 0, 1, 2) if len(s) > 1 else (-1, 0, 1):
            for dy in (-1, 0, 1, 2):
                pyxel.text(2 + dx, 2 + dy, s, C[edge], font)
        pyxel.text(2, 2, s, C[col], font)
        _tc[k] = grab(0, 0, w, 18)
    return _tc[k]

def caption(dst, f, a, b, s, y=None, scale=8, parts=None, v=None):
    """1 文字ずつ、ポンと出て、下へ抜ける。v: 縦長のときの改行つきの文"""
    if not a <= f < b: return
    if VERT: s, scale = v or s, 9
    lines = s.split("\n")
    if SPV: scale = min(scale, int(1084 / max(sum(FONT.text_width(ch) for ch in l) for l in lines)))   # 安全範囲の幅に収める
    y = y or (1400 if VERT else 800 if SPV else 915); i = -1
    for li, line in enumerate(lines):
        tot = sum(FONT.text_width(ch) for ch in line); x = VW / 2 - tot * scale / 2; yy = y + (li - (len(lines) - 1) / 2) * 15 * scale
        for ch in line:
            i += 1; cw = FONT.text_width(ch); k = f - a - i * 1.2
            for j, d in (parts or ()):
                if i >= j: k = f - a - d - (i - j) * 1.2
            if k >= 0:
                u = clamp(k / 7); dy = (1 - back(u, 2.6)) * 60
                if f > b - 7: q = (f - (b - 7)) / 7; dy += q * q * (700 if VERT else 190)
                place(dst, text_img(ch), scale, scale, x - 2 * scale, yy + dy - 2 * scale, clamp(k / 3 + .3) * (clamp((b - f) / 5) if VERT else 1))
            x += cw * scale

# ---------------------------------------------------------------- 図面の部屋
class Dr(bp.Drawing):
    def __init__(s, ox, oy, ax, ay, zh): super().__init__(ox, oy, ax, ax / 2, zh); s.ax, s.ay = ax, ay
    def p(s, x, y, z=0): return round(s.ox + x * s.ax - y * s.ay), round(s.oy + (x * s.ax + y * s.ay) / 2 - z * s.zh)

_stones = ((1.1, 1.1, 2.6), (2.2, 1.0, 2.6), (1.0, 2.2, 2.6), (2.2, 2.2, 2.6), (1.6, 1.6, 3.4), (1.1, 1.8, 3.2), (2.0, 1.4, 3.3), (1.6, 1.6, 4.1))
_rs = bp.sauna_room
def bp_room(dr, f, squash=0., hot=0.):
    """ゲームのタイトル画面と同じ部屋。石だけ、つぶれ（squash）と赤み（hot）をつけて描き直す"""
    _rs(dr, f)
    if squash: stove(dr, f, squash, hot)

def stove(dr, f, squash=0., hot=0.):
    """図面のストーブだけ。石は下からの熱で赤く、しずくが落ちるとつぶれる"""
    dr.box(.6, .6, 0, 3., 3., 2.4)
    dr.face(((1., 3., .6), (2.6, 3., .6), (2.6, 3., 1.6), (1., 3., 1.6)), C["fire1"] if (f // 5) % 4 else C["fire0"])
    dr.face(((1.35, 3., .6), (2.25, 3., .6), (2.05, 3., 1.05 + .25 * math.sin(f * .9)), (1.6, 3., 1.25 + .2 * math.sin(f * 1.3))), C["glow"], False)
    r = max(2, round(dr.tw * .5))
    for i, (x, y, z) in enumerate(_stones):
        sx, sy = dr.p(x, y, 2.6 + (z - 2.6) * (1 - squash * .55))
        rx, ry = round(r * (1 + squash * .22)), round(r * .8 * (1 - squash * .3))
        pyxel.elli(sx - rx, sy - ry, rx * 2, ry * 2, C["fire0"] if r > 8 else dr.paper)
        if r > 8:
            pyxel.elli(sx - rx * .97, sy - ry * 1.0, rx * 1.94, ry * 1.74, C["bp2"]); pyxel.elli(sx - rx * .86, sy - ry * .98, rx * 1.6, ry * 1.4, C["bp1"])
            pyxel.ellib(sx - rx + 1, sy - ry + 1, rx * 2 - 2, ry * 2 - 2, dr.ink)
            pyxel.line(sx - rx // 2, sy - ry // 2, sx - rx // 4, sy - ry * 2 // 3, dr.ink); pyxel.line(sx - rx // 2, sy - ry // 2 + 1, sx - rx // 4, sy - ry * 2 // 3 + 1, dr.ink)
        pyxel.ellib(sx - rx, sy - ry, rx * 2, ry * 2, dr.ink)

def drop(x, y, r, st=1.):
    r = max(1, r); h = r * 2.1 * st
    pyxel.tri(x - r * .86, y - r * .4, x + r * .86, y - r * .4, x, y - h, C["water2"]); pyxel.circ(x, y, r, C["water2"])
    pyxel.circ(x + r * .25, y + r * .25, max(1, r * .6), C["water1"]); pyxel.circ(x - r * .35, y - r * .1, max(1, r * .28), C["towel0"])

class Puffs:
    """もくもく（ベタ塗りの丸。大きさだけで消える）"""
    def __init__(s, seed): s.r = random.Random(seed); s.p = []
    def add(s, x, y, vx, vy, r, life, grow=.5, delay=0): s.p.append([x, y, vx, vy, r, life, grow, -delay])
    def step(s, drag=.94):
        for p in s.p:
            p[7] += 1
            if p[7] > 0: p[0] += p[2]; p[1] += p[3]; p[2] *= drag; p[3] *= drag
        s.p = [p for p in s.p if p[7] < p[5]]
    def draw(s, hi="bpline", lo="bpdim", to=None):
        q = []
        for x, y, _, _, r, life, grow, age in s.p:
            if age <= 0: continue
            u = age / life; R = r * (out(min(1, u * 5)) + grow * u) * (1 if u < .6 else 1 - ((u - .6) / .4) ** 2)
            if to: x, y = to(x, y)
            if R >= .6: q.append((x, y, R))
        for x, y, R in q: pyxel.circ(x + max(1, R * .1), y + max(1, R * .14), R, C[lo])
        for x, y, R in q: pyxel.circ(x, y, R * .92, C[hi])

# ---------------------------------------------------------------- 店
OX, OY = 210, 84
ISO = isov.Iso(W, ox=OX, oy=OY)
P = ISO.p
g = Game(location="tokyo", seed=11); g.funds = 900_000_000; g.unlocked = list(c.UNLOCK_RATING)
v = MainView(g, W, UI, SMALL); v.iso = ISO
rid = {r["kind"]: r["id"] for r in g.rooms}
rid["bath"] = g.build("bath", 0, 12, "up", 4)
g.customers.clear()
g.room(rid["sauna"])["temp"] = 90; g.world.sync(g.rooms)
BASE_KINDS = ["reception", "locker", "sauna", "water", "bath", "rest"]
_static = {}
def static(hide=(), loc=None):
    """動かない建物の絵と、札。hide の部屋は描かない"""
    loc = loc or g.location
    key = (tuple(tuple(sorted(r.items())) for r in g.rooms), tuple(hide), loc, g.facade, g.theme, g.water_temp, g.width,
           tuple(sorted(g.water_temps.items())), g.staff["aufguss"] is not None, tuple(sorted((k, tuple(sorted(x.items()))) for k, x in g.styles.items())), len(g.decor))
    if key not in _static:
        rooms, l0, th = g.rooms, g.location, g.theme
        g.rooms = [r for r in rooms if r["id"] not in hide]; g.location = loc
        if loc == "mountain": g.theme = "cabin"
        out_ = []
        for fac in g.world.facilities:
            out_.append((fac, fac.outdoor)); fac.outdoor = loc == "mountain" and fac.open
        isov.LABELS = []
        isov.draw_building(ISO, g, 0, SMALL, clear=KEY)
        labels, isov.LABELS = isov.LABELS, None
        im = pyxel.Image(W, H); im.blt(0, 0, pyxel.screen, 0, 0, W, H)
        g.rooms, g.location, g.theme = rooms, l0, th
        for fac, o in out_: fac.outdoor = o
        if len(_static) > 60: _static.clear()
        _static[key] = (im, labels)
    return _static[key]

def room_layer(id_):
    """その部屋だけ（落ちてくる絵）"""
    pyxel.cls(KEY); isov.LABELS = []
    room = g.room(id_); isov._room(ISO, g, room, g.world.by_id[id_], SMALL); isov.LABELS = None
    x0, y0, x1, y1 = room["x"], room["y"], room["x"] + room["w"], room["y"] + room["d"]
    ISO.quad(P(x0, y1), P(x1, y1), P(x1, y1, -5), P(x0, y1, -5), C["wall0"]); ISO.quad(P(x1, y0), P(x1, y1), P(x1, y1, -5), P(x1, y0, -5), C["wall1"])
    return grab()

_bg = {}
def bgimg(loc):
    if loc not in _bg:
        isov.background(ISO, loc, BGH, False); _bg[loc] = grab(0, 0, W, BGH, None)
    return _bg[loc]

class Cam:
    x, y, z = float(P(8, 1.5)[0]), float(P(8, 1.5)[1]) - 8, 8.
    sx = sy = 0.; squash = 0.
    def to(s, x, y, z, k=.14): s.x += (x - s.x) * k; s.y += (y - s.y) * k; s.z *= (z / s.z) ** k
    def scr(s, wx, wy):
        gy = BASEY
        return CX + s.sx + (wx - s.x) * s.z, CY + s.sy + (gy + (wy - gy) * (1 - s.squash) - s.y) * s.z
BASEY = P(8, 8)[1]
cam = Cam()

def put_world(dst, img, dy=0., alpha=1.):
    ox, oy = cam.scr(0, 0); place(dst, img, cam.z, cam.z * (1 - cam.squash), ox, oy + dy * cam.z, alpha)
def put_bg(dst, loc, x0=0, x1=VW):
    z = (4.75 if VERT else 4.05) * (max(cam.z, 4.9 if VERT else 0) / 5.) ** .4
    cx, cy = mix(330, cam.x, .55), mix(150, cam.y, .62)
    cx = clamp(cx, CX / z + 1, W - CX / z - 1); cy = clamp(cy, CY / z + 1, BGH - (VH - CY) / z - 1)
    place(dst, bgimg(loc), z, z, CX - cx * z + cam.sx * .4, CY - cy * z + cam.sy * .4)

# ---------------------------------------------------------------- 主役のお客さん
HERO = 0b0000_0000_0000_1000  # 色白・茶髪
OWN = {"hat": C["hatred"], "towel": C["gold"]}
fsa, fwa, fre = g.world.by_id[rid["sauna"]], g.world.by_id[rid["water"]], g.world.by_id[rid["rest"]]
mid = sorted({h for h in fsa.heights})[1]
si = [i for i, h in enumerate(fsa.heights) if h == mid][1]
SEAT = (fsa.spots[si][0] + 4, fsa.spots[si][1] + 7, mid)
POOL = (110, 16, 4)
ch = sorted(fre.spots, key=lambda s: (s[1], s[0]))[0]; CHAIR = (ch[0] + 4, ch[1] + 7, 4)
def route(pts, f):
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if a <= f <= b: u = (f - a) / max(1, b - a); return [mix(m, n, u) for m, n in zip(p, q)], q[0] - p[0]
    return list(pts[-1][1]), 0
def hero(f):
    """(平面x, 平面y, 高さ, pose, mood, 服, 向き, 帽子)"""
    if f < 216: return None
    if f < 286:
        (x, y), d = route([(216, (-30, 42)), (276, (80, 42)), (286, (80, 27))], f); return x, y, 0, "walk", None, x < 50, 1, True
    if f < 296:
        u = (f - 286) / 10; return mix(80, SEAT[0], u), mix(27, SEAT[1], u), SEAT[2] * u + 12 * math.sin(math.pi * u), "stand", None, False, 1, True
    if f < 394:
        x = SEAT[0] + (.5 if f > 368 and f % 4 < 2 else 0) * (1 if f < 394 else 0)
        return x, SEAT[1], SEAT[2], "sit", "sweat" if f > 318 else None, False, 1, True
    if f < 400:
        u = (f - 394) / 6; return mix(SEAT[0], 80, u), mix(SEAT[1], 28, u), mix(SEAT[2], 0, u) + 10 * math.sin(math.pi * u), "walk", "sweat", False, 1, True
    if f < 420:
        (x, y), d = route([(400, (80, 28)), (404, (80, 42)), (414, (110, 42)), (420, (110, 34))], f); return x, y, 0, "walk", "sweat", False, 1, True
    if f < 432:
        u = (f - 420) / 12; return 110, mix(34, POOL[1], u), mix(0, 4, u) + 27 * math.sin(math.pi * u), "stand", None, False, 1, u < .5
    if f < 504:
        k = f - 432; bob = -3 * math.exp(-k / 5) * math.cos(k * .5)
        shiver = (1 if (f // 2) % 2 else -1) * (1.1 if f > 486 else .5 if f > 462 else 0)
        return 110 + shiver, 16, 4 + bob, "bath", "cold", False, -1, False
    if f < 512:
        u = (f - 504) / 8; return 110, mix(16, 34, u), mix(4, 0, u) + 14 * math.sin(math.pi * u), "stand", None, False, -1, True
    if f < 540:
        (x, y), d = route([(512, (110, 34)), (517, (110, 42)), (534, (CHAIR[0], 42)), (540, (CHAIR[0], 52))], f); return x, y, 0, "walk", None, False, -1 if d < 0 else 1, True
    if f < 546:
        u = (f - 540) / 6; return CHAIR[0], mix(52, CHAIR[1], u), 4 * u + 7 * math.sin(math.pi * u), "stand", None, False, 1, True
    br = .5 * math.sin((f - 546) / 9) if f < 640 else 0
    return CHAIR[0], CHAIR[1], 4 + (br > .25), "lie", "totonou" if f > 560 else "relax", False, 1, False

def hat_at(sx, sy): uikit._hat(round(sx) - 6, round(sy) - 9, "hatred")
def draw_hero(f):
    h = hero(f)
    if not h: return
    x, y, z, pose, mood, cl, face, hat = h
    sx, sy = ISO.plan(x, y, z)
    if pose in ("walk", "stand") and z < 3: pyxel.dither(.5); pyxel.elli(sx - 6, sy - 2, 13, 5, C["line"]); pyxel.dither(1.)
    if 426 <= f < 504:  # 帽子だけ置いていかれて、あとから水面に落ちる
        u = clamp((f - 426) / 18); a = ISO.plan(104, 24, 8); b0 = ISO.plan(110, 26, 70)
        hx, hy = mix(b0[0], a[0] - 4, u), mix(b0[1], a[1], u * u)
        if f > 444: hy += round(math.sin(f / 5))
    isov.person(sx, sy, HERO, pose, hat, face, clothed=cl, kind="sauner", mood=mood, own=OWN)
    if 426 <= f < 504: hat_at(hx, hy)
    if pose == "lie": hat_at(sx - 2, sy - 4)

def sign(text, fg="fire1", bg="line"):
    k = ("sign", text, bg)
    if k not in _tc:
        pyxel.cls(KEY); tw = SMALL.text_width(text); pyxel.rect(0, 0, tw + 6, 12, C[bg]); pyxel.text(3, 1, text, C[fg], SMALL); _tc[k] = grab(0, 0, tw + 6, 12, KEY)
    return _tc[k]
def btn(label, down):
    k = ("btn", label, down)
    if k not in _tc:
        pyxel.cls(KEY); uikit.button((1, 1, 16, 16), label, FONT, "primary" if down else "normal"); _tc[k] = grab(1, 1, 34, 34)
    return _tc[k]
def centered(dst, img, x, y, s, sy=None, alpha=1.):
    sy = sy or s; place(dst, img, s, sy, x - img.shape[1] * s / 2, y - img.shape[0] * sy / 2, alpha)

# 台本（音も、このフレーム番号を見る）
HIT, LAND, SPLASH = 18, 144, 432
DROPS = {162: "water", 180: "bath", 198: "rest"}
DIAL = [(306, 92), (312, 94), (318, 96), (324, 98), (330, 100), (339, 98), (348, 96)]
COOL = [(450, 15), (456, 14), (462, 13), (468, 12), (474, 11), (480, 10), (489, 9)]
LOYLY = 360; TOTO = 594; STAR0, STAR1 = 632, 648
GROW = {720: ("open_bath", 9, "down", 4), 738: ("loyly", 16, "up", 4), 756: ("rest", 13, "down", 4), 774: ("jet", 20, "up", 3)}
STAGE = [(808, "city"), (828, "mountain")]
HATS = [864, 882, 900]
END = 936; TOTAL = 1080

fx = Puffs(3); wfx = Puffs(5)      # 画面（480×270）/ 店の絵の座標
conf = []; spray = []; R = random.Random(9)
new_id = {}; layers = {}
star_trail = []

def impact(f, k): return f - k if f >= k else 999
def bounce(f, hits, amp, tau=4.5):
    return sum(ring(f - h, a * amp, tau, .8) for h, a in hits if 0 <= f - h < 40)

def confetti(n, x=None, y=None):
    cols = ("gold", "pink", "lime", "water2", "text", "fire1")
    for _ in range(n):
        a = R.uniform(-2.6, -.5); s = R.uniform(8, 26)
        conf.append([x + R.uniform(-60, 60), y, math.cos(a) * s, math.sin(a) * s, rgb(R.choice(cols)), R.randrange(40, 75), R.random() * 9])
def draw_conf(dst):
    for p in conf:
        p[0] += p[2]; p[1] += p[3]; p[2] *= .95; p[3] = p[3] * .95 + .9; p[5] -= 1
        w = 18 if (p[5] + int(p[6])) // 4 % 2 else 9
        cv2.rectangle(dst, (int(p[0]), int(p[1])), (int(p[0]) + w, int(p[1]) + 27 - w), p[4], -1)
    conf[:] = [p for p in conf if p[5] > 0 and p[1] < VH]

def vignette(dst, amt, cx=CX, cy=CY + 20):
    yy, xx = np.mgrid[0:GY, 0:GX].astype(np.float32)
    d = np.sqrt(((xx * 4 - cx) / 900) ** 2 + ((yy * 4 - cy) / 620) ** 2)
    m = np.clip(1.12 - d * .75, .25, 1); m = 1 - (1 - m) * amt
    m = cv2.resize((m * 255).astype(np.uint8), (VW, VH), interpolation=cv2.INTER_LINEAR)
    dst[:] = cv2.multiply(dst, cv2.cvtColor(m, cv2.COLOR_GRAY2BGR), scale=1 / 255)

def blueprint_frame(f, dst):
    """0〜LAND: 一滴 → ジュワ → 図面の部屋 → 紙が落ちて、部屋が街へ"""
    S = 4
    if f < 30: tw = mix(40, 46, ease(f / 18)) if f < 18 else 46 + ring(f - 18, 4, 5, .7)
    else: tw = mix(46, 10.5, back(ease(seg(f, 30, 74)), .5))
    # 石の山のてっぺんを、画面のどこに置くか
    ax, ay = GX // 2, mix(200, 168, ease(seg(f, 34, 74))) if VERT else mix(112 + OY4, 88 if SPV else 80 + OY4, ease(seg(f, 34, 74)))
    lift = out(seg(f, 102, 116)); fall = seg(f, 118, LAND) ** 2
    ox, oy = ax, ay + 2.5 * tw
    exx = eyy = tw; zh = tw
    if f >= 102:
        oy -= 16 * lift; ox += math.sin(f * .5) * 1.5 * (1 - fall)
        # 落ちる先: サウナ室（4×3 マス）の床とぴったり重なる大きさ・場所
        lx, ly = cam.scr(*P(6, 0)); k = cam.z / S
        u = fall; exx, eyy, zh = mix(tw, 4 * 10 * k / 10, u), mix(tw, 3 * 10 * k / 10, u), mix(tw, 36 * k / 6, u)
        hgt = 80 * math.sin(math.pi * clamp(fall)) * 0
        ox, oy = mix(ox, lx / S, ease(seg(f, 110, LAND))), mix(oy, ly / S, fall) - hgt
    sheet_y = (GY + 30) * seg(f, 112, 130) ** 2   # 紙が、下へすとんと抜ける
    if f >= 108:
        put_bg(dst, "tokyo"); pyxel.cls(KEY)
        im, lab = static(hide=[rid[k] for k in ("sauna", "water", "bath", "rest")]); pyxel.blt(0, 0, im, 0, 0, W, H)
        for fn, x, y, a in lab: fn(round(x), round(y), *a)
        x0, y0, x1, y1 = 6, 0, 10, 3  # 落ちてくる影
        if f > 118: pyxel.dither(.5); s = fall; ISO.floor(mix(8, x0, s), mix(1.5, y0, s), mix(8, x1, s), mix(1.5, y1, s), C["line"]); pyxel.dither(1.)
        put_world(dst, grab())
    if sheet_y < GY + 20:
        bp.sheet(GX, GY); img = grab(0, 0, GX, GY, None)
        place(dst, img, S, S, 0, sheet_y * S)
    dr = Dr(round(ox), round(oy), exx, eyy, zh)
    sq = ring(f - HIT, 1., 4.5, .75) if f >= HIT else 0
    if f < 70: pyxel.cls(KEY); stove(dr, f, max(-.4, sq)); place(dst, grab(0, 0, GX, GY), S, S, 0, 0)
    pyxel.cls(KEY); bp_room(dr, f)
    if f < 70: stove(dr, f)
    room = grab()
    if f < 70:  # ジュワに合わせて、ストーブから部屋の線が広がる
        yy, xx = np.mgrid[0:H, 0:W]; rad = mix(-10, 430, ease(seg(f, 28, 66)))
        bay = ((xx + yy) % 2) * 10
        room[((xx - ax) ** 2 + ((yy - ay - 30) * 1.15) ** 2) > np.maximum(0, rad - bay) ** 2] = 0
    place(dst, room, S, S, 0, 0)
    # しずく・しぶき・湯気
    pyxel.cls(KEY)
    sx, sy = ax, ay - tw * .42
    if f < HIT:
        u = f / HIT; drop(sx, mix(70 if VERT else 20 + OY4, sy - 4, u ** 2.1), 9, 1 + u * .9)
    if f == HIT:
        for i in range(16): a = math.pi * (1.06 + .88 * i / 15); s = R.uniform(3, 8.5); spray.append([sx, sy, math.cos(a) * s, math.sin(a) * s * 1.1, R.randrange(8, 16)])
    for p in spray:
        p[0] += p[2]; p[1] += p[3]; p[3] += .8; p[4] -= 1
        if p[4] > 0: pyxel.circ(p[0], p[1], 2 if p[4] > 5 else 1, C["water2"])
    if 24 <= f < 52:
        for _ in range(6 if f < 40 else 3):
            a = R.gauss(-1.57, .62); q = R.uniform(1.5, 15); fx.add(sx + R.uniform(-14, 14), sy + 4, math.cos(a) * q, math.sin(a) * q, R.uniform(8, 26), R.randrange(16, 34), .55)
    if 50 < f < 130 and f % 4 == 0: fx.add(ox + R.uniform(-4, 4), oy - 2.6 * zh, R.uniform(-.3, .3), -1.7, 4, 26, .4)
    fx.step(.93); fx.draw()
    place(dst, grab(0, 0, GX, GY), S, S, 0, 0)
    if 98 <= f < 112:  # 指でつまむ印
        k = f - 98; cv2.circle(dst, (int(CX), 930 if VERT else 660 if SPV else 560), int(40 + k * 9), rgb("gold"), max(1, 12 - k), cv2.LINE_AA)
    caption(dst, f, 58, 106, "サウナ、つくろう。")

def target(f):
    """カメラの行き先。止めない。"""
    if VERT: return target_v(f)
    if f < 152: x, y = P(8, 1.5); return x, y - 8, 8 - .006 * max(0, f - 100), .2
    if f < 172: x, y = P(10.2, 1.5); return x, y - 4, 7.6, .13
    if f < 190: x, y = P(12.6, 2); return x, y, 7.2, .13
    if f < 214: x, y = P(9.5, 5); return x, y - 4, 6.6, .14
    if f < 286:
        h = hero(max(f, 216)); x, y = ISO.plan(max(h[0], -6), h[1]); return x + 16, y - 14, 9.6, .13 + .03 * seg(f, 240, 270)
    if f < 396: x, y = ISO.plan(SEAT[0] + 12, SEAT[1], 20); return x, y - 5 , 14 + 2.2 * seg(f, 296, 396), .1
    if f < 420: h = hero(f); x, y = ISO.plan(*h[:2]); return x, y - 12, 12, .24
    if f < 504: x, y = ISO.plan(110, 14, 14); return x, y - 2, 13.5 + 2.2 * seg(f, 432, 504), .17
    if f < 546: h = hero(f); x, y = ISO.plan(*h[:2]); return x - 4, y - 10, 11, .15
    if f < 636: x, y = ISO.plan(CHAIR[0], CHAIR[1], 10); return x + 2, y - 4 - 5 * seg(f, 546, 636), 12.5 + 3 * ease(seg(f, 546, 620)), .09
    if f < 720: x, y = P(9, 3.4); return x + 8 * seg(f, 650, 720), y - 12, 5.9 - .3 * seg(f, 650, 720), .085
    if f < 792: x, y = P(mix(10.5, 12.2, seg(f, 720, 792)), 3.6); return x, y - 14, 5.2 - .25 * seg(f, 720, 792), .1
    if f < 864: x, y = P(12 + 1.2 * seg(f, 792, 864), 3.7); return x, y - 14, 5.0, .1
    if f < 912: x, y = P(11.5, 3.0); return x, y - 24, 4.75 + .004 * (f - 864), .1
    x, y = P(11.5, 2); return x, y - 20, 4.9 + (f - 912) * .12, .12

def target_v(f):
    """縦長のカメラ。引ききらずに、店の左から右へ流して見せる"""
    if f < 152: x, y = P(8, 1.5); return x, y - 8, 8 - .006 * max(0, f - 100), .2
    if f < 172: x, y = P(10.4, 1.5); return x, y - 4, 8.2, .16
    if f < 190: x, y = P(13.2, 2); return x, y, 7.8, .16
    if f < 214: x, y = P(8.2, 6); return x, y - 4, 7.4, .17
    if f < 286: h = hero(max(f, 216)); x, y = ISO.plan(max(h[0], -4), h[1]); return x + 4, y - 14, 9.4, .14 + .03 * seg(f, 240, 270)
    if f < 396: x, y = ISO.plan(SEAT[0] + 13, SEAT[1], 20); return x, y - 4, 12.6 + 1.6 * seg(f, 296, 396), .1
    if f < 420: h = hero(f); x, y = ISO.plan(*h[:2]); return x, y - 12, 11.5, .24
    if f < 504: x, y = ISO.plan(110, 14, 14); return x, y - 4, 13 + 2 * seg(f, 432, 504), .17
    if f < 546: h = hero(f); x, y = ISO.plan(*h[:2]); return x - 2, y - 10, 11, .15
    if f < 636: x, y = ISO.plan(CHAIR[0], CHAIR[1], 10); return x + 2, y - 4 - 5 * seg(f, 546, 636), 12.5 + 2.5 * ease(seg(f, 546, 620)), .09
    if f < 720: x, y = P(6 + 4 * seg(f, 650, 720), 3.6); return x, y - 6, 5.5, .085
    if f < 792: x, y = P(8 + 9.5 * ease(seg(f, 722, 776)), 3.4); return x, y - 8, 5.5, .13
    if f < 852: x, y = P(16 - 7 * ease(seg(f, 792, 852)), 3.6); return x, y - 10, 4.7, .1
    x, y = P(11.3, 2.4); return x, y - 22, 3.55 + max(0, f - 912) * .1, .12

def hud_strip(h):
    """縦長の上の帯: ゲームの帯から、資金・客・★を切り出して並べる"""
    o = np.zeros((29, 300, 4), np.uint8); o[..., :3] = PAL[C["ui0"]]; o[..., 3] = 255; o[27:] = h[27:29, 100:101]
    fxx = (max(v.lay.ox + 66, v.lay.ox + 16 + UI.text_width(t.date(g)) + 5)) * 2 - 2
    X = hud_star_x() - 8
    for a, b, w in ((fxx, 14, 138), (v.lay.ox * 2 + 318, 166, 56), (X, 238, 48)): o[2:25, b:b + w] = h[2:25, a:a + w]
    return o

def hud_img(f):
    pyxel.cls(KEY); v.game = g; v._draw_hud(); return grab(0, 0, W, 29)
def hud_star_x():
    rx = v.lay.ox + c.CORE_W - 10 - UI.text_width(f"{g.rating:.1f}"); return (rx - 8) * 2 + 5

def steps_for(f):
    return 0 if f < 612 else 6 if f < 650 else 4 if f < 700 else 2

def world_frame(f, dst, show):
    """LAND〜END: ゲームの店を、1 つのカメラで追いつづける"""
    tx, ty, tz, k = target(f); cam.to(tx, ty, tz, k)
    hits = [(LAND, 1.)] + [(d, .6) for d in DROPS] + [(d, .42) for d in GROW] + [(d, .75) for d in HATS]
    cam.squash = bounce(f, hits, .075) + (ring(f - SPLASH, .02, 5) if f >= SPLASH else 0)
    cam.sy = bounce(f, hits, -16, 3.5); cam.sx = bounce(f, hits, 5, 3) + (ring(f - SPLASH, 12, 5, 1.1) if f >= SPLASH else 0)
    # --- ゲームの状態
    if f in dict(DIAL): g.room(rid["sauna"])["temp"] = dict(DIAL)[f]; g.world.sync(g.rooms)
    if f in dict(COOL): g.water_temp = dict(COOL)[f]
    if f == 560:
        g.fame = 60.; g.price = 1500; g.reviews = []; g.staff["front"]["level"] = 5; g.funds = 12_500_000
    if f == 640: g.fame = 25.
    for at, (kind, x, side, w) in GROW.items():
        if f == at - 12:
            keep = g.funds; g.funds = 900_000_000
            while x + w > g.width: g.extend()
            new_id[at] = g.build(kind, 0, x, side, w); g.funds = keep
            assert new_id[at], kind
            if kind == "loyly":
                g.staff["aufguss"] = dict(g._new_staff(3, 1500)); g.staff["aufguss"]["nick"] = 0
            g.action_events.clear(); layers[at] = room_layer(new_id[at])
        if f == at and kind == "loyly": g.facade = "neon"
    for at, kind in DROPS.items():
        if at - 12 == f: layers[at] = room_layer(rid[kind])
    g.reviews = [] if f < STAR1 else [mix(3., 4.8, seg(f, STAR1, 900))] * 10
    for _ in range(steps_for(f)):
        g.step(); g.incident = None
        v.popups = v.popups[-14:]
        for e in g.events:
            if e[0] == "pay" and f > 650 and R.random() < .12 and f < 900: v.popups.append([e[1], e[2], f"+¥{e[3]:,}" if isinstance(e[3], int) else "", C["gold"], 26, 0])
            if e[0] == "totonou" and f > 650: v._sparkle(e[1], e[2], 0)
    if not show: wfx.step(); return
    # --- 描く（店の絵）
    hide = [rid[k] for d, k in DROPS.items() if f < d] + [i for d, i in new_id.items() if f < d]
    loc = "tokyo"
    for at, name in STAGE:
        if f >= at + 14: loc = name
    def draw(loc):
        im, lab = static(hide, loc); pyxel.blt(0, 0, im, 0, 0, W, H)
        for at, kind, rk in [(a, kk, rid[kk]) for a, kk in DROPS.items()] + [(a, s[0], new_id.get(a)) for a, s in GROW.items()]:
            if 0 < at - f <= 12 and rk:  # 影
                r = g.room(rk); u = 1 - (at - f) / 12; cx, cy = r["x"] + r["w"] / 2, r["y"] + r["d"] / 2
                pyxel.dither(.5); ISO.floor(mix(cx, r["x"], u), mix(cy, r["y"], u), mix(cx, r["x"] + r["w"], u), mix(cy, r["y"] + r["d"], u), C["line"]); pyxel.dither(1.)
        if f > 700: isov.steam(ISO, g, 0)
        people = []; isov.LABELS = []  # 行列の札は出さない
        for cu in (v._visible_guests() if f >= 612 else []):
            if cu.facility is fre and cu.state == "use" and not cu.path and abs(cu.x + 4 - CHAIR[0]) < 2 and abs(cu.y + 7 - CHAIR[1]) < 2: continue
            people.append((sum(isov.feet(cu)), cu))
        h = hero(f); hd = h[0] + h[1] if h else 0; done = False
        isov.LABELS = None
        for d, cu in sorted(people, key=lambda q: q[0]):
            if h and not done and d > hd: draw_hero(f); done = True
            v._draw_guest_list(ISO, [cu])
        if h and not done: draw_hero(f)
        if loc != "city": pass
        v._draw_sparkles(); wfx.draw("towel0", "stone2")
        for p in wspray: 
            if p[4] > 0: pyxel.rect(p[0], p[1], 3 if p[4] > 15 else 2 if p[4] > 5 else 1, 3 if p[4] > 15 else 2 if p[4] > 5 else 1, C["water3" if p[5] else "water2"])
        for fn, x, y, a in lab:
            if fn is isov._draw_sign and a[0].endswith("℃") and f < 560: continue
            if fn is isov._draw_sign and any(0 < d - f for d in DROPS): continue
            fn(round(x), round(y), *a)
        if f > 650:
            for p in v.popups: p[4] -= 0
            v._draw_popups()
        return grab()
    wfx.step()
    put_bg(dst, loc); pyxel.cls(KEY); put_world(dst, draw(loc))
    for i, (at, name) in enumerate(STAGE):  # 舞台がかわる: 斜めの線が、店の上をサーッと通る
        if at - 2 <= f < at + 14:
            u = ease((f - at + 2) / 16); edge = mix(-500, VW + 500, u)
            o2 = dst.copy(); put_bg(o2, name); pyxel.cls(KEY); sp, v.sparkles = v.sparkles, []; put_world(o2, draw(name)); v.sparkles = sp
            m = np.zeros((VH, VW), np.uint8); poly = np.int32([[-900, 0], [edge + 220, 0], [edge - 220, VH], [-900, VH]]); cv2.fillPoly(m, [poly], 255)
            dst[m > 0] = o2[m > 0]; cv2.line(dst, (int(edge + 220), 0), (int(edge - 220), VH), rgb("gold"), 14, cv2.LINE_AA); cv2.line(dst, (int(edge + 190), 0), (int(edge - 250), VH), rgb("text"), 5, cv2.LINE_AA)
    for at, lay in layers.items():  # 落ちてくる部屋
        if 0 < at - f <= 12: u = 1 - (at - f) / 12; put_world(dst, lay, -(1 - u * u) * 95)
    if LAND <= f < LAND + 3: cv2.addWeighted(dst, 1 - .5 * (1 - (f - LAND) / 3), np.full_like(dst, 255), .5 * (1 - (f - LAND) / 3), 0, dst)
    # --- 温度の札（ゲームの札。さわると、はねる）
    def temp(sx, sy, txt, ev, fg, bg, big, on=0):
        if big < .05: return 0, 0, 0
        x, y = cam.scr(sx, sy)
        if VERT: x = mix(x, CX, on); big *= 1 - .12 * on
        last = max([a for a, _ in ev if a <= f], default=-99); s = cam.z * big * (1 + .28 * math.exp(-(f - last) / 2.5))
        centered(dst, sign(txt, fg, bg), x, y, s); return x, y, s
    if LAND + 2 <= f < 560:
        sx, sy = ISO.plan(88, 0, 37); on = ease(seg(f, 290, 300)) * (1 - ease(seg(f, 392, 402)))
        x, y, s = temp(sx + 8 * on, sy + 6 - 5 * on, f"{g.room(rid['sauna'])['temp']}℃", DIAL, "fire1", "line", (1 + .12 * on) * (1 - back(seg(f, 396, 403), 2)), on)
        if on > .02:
            for lb, dx, hit in (("-", -1, (339, 348)), ("+", 1, (306, 312, 318, 324, 330))):
                d = any(0 <= f - q < 4 for q in hit); centered(dst, btn(lb, d), x + dx * (17 * s + 78), y + (12 if d else 0), 5.2 * on * (.9 if d else 1))
    if 164 <= f < 560:
        sx, sy = ISO.plan(110, 0, 22); on = ease(seg(f, 436, 446)) * (1 - ease(seg(f, 498, 506)))
        x, y, s = temp(sx + 10 * on, sy + 6 - 12 * ease(seg(f, 398, 412)) * (1 - ease(seg(f, 504, 516))), f"{g.water_temp}℃", COOL, "water3", "noren0", (1 + .12 * on) * (1 - ease(seg(f, 286, 296)) * (1 - ease(seg(f, 402, 412))) if VERT or SPV else 1), on)
        if on > .02:
            for lb, dx, hit in (("-", -1, [a for a, _ in COOL]), ("+", 1, ())):
                d = any(0 <= f - q < 4 for q in hit); centered(dst, btn(lb, d), x + dx * (17 * s + 78), y + (12 if d else 0), 5.2 * on * (.9 if d else 1))
    # --- 外気浴の静けさ
    q = ease(seg(f, 540, 580)) * (1 - ease(seg(f, 636, 650)))
    if q > 0: vignette(dst, q * .85)
    if TOTO <= f < 640:  # ゲームの吹き出し
        k = f - TOTO; hx, hy = cam.scr(*ISO.plan(CHAIR[0], CHAIR[1], 34)); s = 9 * back(clamp(k / 8), 3) * (1 - seg(f, 630, 638))
        if s > .5: centered(dst, sign("ととのった～！", "gold", "ui1"), CX if VERT else hx + 30, hy - 70 - 20 * out(k / 46 if k < 46 else 1), s)
    # --- 星が、上の帯へ
    HT = 150 if VERT else 0; hy = HT - (HT + 130) * (1 - back(seg(f, 628, 642), .6 if VERT else 1.4)) - (HT + 130) * seg(f, 846, 856) ** 2
    if f >= 628 and hy > -110:
        hk = f - STAR1; sq = ring(hk, .22, 5, .8) if hk >= 0 else 0
        hud = hud_img(f); HS = 3.6 if VERT else VW / 640
        if VERT: hud = hud_strip(hud); place(dst, hud, HS, HS * (1 + sq), 0, hy)
        else: place(dst, hud, HS, HS * (1 + sq), 0, hy)
        if 0 <= hk < 30:
            s = HS * (1 + .9 * math.exp(-hk / 5)); X = 240 if VERT else hud_star_x() - 6; pt = hud[3:26, X:X + 34]; place(dst, pt, s, s, X * HS - (s - HS) * (22 if VERT else 10), hy + 3 * HS - (s - HS) * 8)
    if TOTO + 14 <= f < STAR1:
        x0, y0 = cam.scr(*ISO.plan(CHAIR[0], CHAIR[1], 34)); s = 8 * back(seg(f, TOTO + 14, TOTO + 23), 3) * (1 + .1 * math.sin(f / 3))
        u = seg(f, STAR0, STAR1); x1, y1 = (246 * 3.6 + 10, 196) if VERT else (hud_star_x() * VW / 640 + 6, 42 * VW / 1920)
        e = u * u; X, Y = mix(CX - 24 if VERT else x0 + 470, x1, e), mix(y0 - (270 if VERT else 92) + (40 * math.sin(u * math.pi) if u else 0), y1, u ** 1.6)
        pyxel.cls(KEY); uikit.icon("star", 4, 4); st = grab(0, 0, 22, 22)
        star_trail.append((X, Y))
        if u > 0:
            for i, (a, b) in enumerate(star_trail[-9:-1]): cv2.circle(dst, (int(a), int(b)), 3 + i * 2, rgb("gold"), -1, cv2.LINE_AA)
        centered(dst, st, X + s * 3, Y + s * 3, s * mix(1, .5, u))
    # --- ハット
    for i, at in enumerate(HATS):
        if f >= at - 12:
            bx, by = cam.scr(*P((4.5, 11.5, 18.5)[i], 0, 37)); u = seg(f, at - 12, at); k = f - at; sq = ring(k, .3, 4.5, .8) if k >= 0 else -.12 * u
            s = 5.4 if VERT else 6.2; Yb = by + 8 - (1 - u * u) * 900; hk = ("hat",)
            if hk not in _tc: pyxel.cls(KEY); uikit.big_hat(2, 2, True); _tc[hk] = grab(0, 0, 37, 28)
            im = _tc[hk]; sy = s * (1 - sq); sxx = s * (1 + sq * .7)
            place(dst, im, sxx, sy, bx - im.shape[1] * sxx / 2, Yb - im.shape[0] * sy)
            if f == at: confetti(46, bx, by - 80)
    draw_conf(dst)
    caption(dst, f, 148, 214, "指で置いて、建てる。", v="指で置いて、\n建てる。")
    caption(dst, f, 224, 290, "お客さん、ひとりめ。", v="お客さん、\nひとりめ。")
    caption(dst, f, 300, 392, "サウナは、何℃にする？", v="サウナは、\n何℃にする？")
    caption(dst, f, 442, 502, "水風呂は、何℃？")
    caption(dst, f, 652, 716, "ととのった人が、★をつける。", v="ととのった人が、\n★をつける。")
    caption(dst, f, 724, 788, "かせいで、広げる。")
    caption(dst, f, 796, 860, "都心でも、街なかでも、山あいでも。", scale=6, parts=((5, 18), (11, 37)), v="都心でも、\n街なかでも、\n山あいでも。")
    caption(dst, f, 868, 922, "めざせ、ムシュラン3ハット。", scale=6, v="めざせ、\nムシュラン3ハット。")
    if f >= 910:  # 湯気が画面をうめる
        pyxel.cls(KEY); cover(f); place(dst, grab(0, 0, GX, GY), 4, 4, 0, 0)

wspray = []
def world_events(f):
    """粉じん・しぶき・湯気の発生（撮らないコマでも進める）"""
    def dust(x0, y0, x1, y1, n=22):
        for i in range(n):
            u = i / n * 4; e = int(u); q = u - e
            x, y = ((mix(x0, x1, q), y1), (x1, mix(y1, y0, q)), (mix(x1, x0, q), y0), (x0, mix(y0, y1, q)))[e]
            a, b = P(x, y); cx, cy = P((x0 + x1) / 2, (y0 + y1) / 2); wfx.add(a, b, (a - cx) * .055, (b - cy) * .06 - .25, R.uniform(1.6, 3.6), R.randrange(10, 20), .3)
    if f == LAND: dust(6, 0, 10, 3, 34)
    for at, k in DROPS.items():
        if f == at: r = g.room(rid[k]); dust(r["x"], r["y"], r["x"] + r["w"], r["y"] + r["d"])
    for at, s in GROW.items():
        if f == at: r = g.room(new_id[at]); dust(r["x"], r["y"], r["x"] + r["w"], r["y"] + r["d"], 18)
    sx, sy = ISO.plan(93, 15, 18)
    if LOYLY <= f < LOYLY + 22:
        for _ in range(2): wfx.add(sx + R.uniform(-4, 4), sy, R.uniform(-2.4, .8), R.uniform(-2.2, -.8), R.uniform(2.5, 5.5), R.randrange(18, 34), .5)
    if LAND < f < 560 and f % 9 == 0: wfx.add(sx, sy, R.uniform(-.2, .1), -.6, 1.3, 20, .2)
    if f == SPLASH:
        x, y = ISO.plan(110, 16, 8)
        for i in range(95): a = R.uniform(-2.9, -.25); s = R.uniform(1.2, 5.4); wspray.append([x + R.uniform(-9, 9), y, math.cos(a) * s * .75, math.sin(a) * s * 1.15, R.randrange(12, 30), R.random() < .5])
    if f in (504, 506, 508):
        x, y = ISO.plan(110, 24, 12)
        for i in range(8): wspray.append([x + R.uniform(-5, 5), y, R.uniform(-1, 1), R.uniform(-1.5, 0), 14, 1])
    for p in wspray: p[0] += p[2]; p[1] += p[3]; p[3] += .35; p[4] -= 1
    wspray[:] = [p for p in wspray if p[4] > 0]

_NC = 7 if VERT else 13 if STORE else 11
_cov = [((i % _NC) * 49 + random.Random(40 + i).uniform(-14, 14), (i // _NC) * 36 + random.Random(90 + i).uniform(-10, 10), random.Random(140 + i).uniform(36, 58)) for i in range(105 if VERT else 117 if STORE else 99)]
def cover(f):
    """下から上へ、もくもくが画面をおおう（910〜934）"""
    q = []
    for x, y, r in _cov:
        u = seg(f, 910 + (GY + 20 - y) / (GY + 20) * 12, 922 + (GY + 20 - y) / (GY + 20) * 12)
        if u > 0: q.append((x, y + (1 - out(u)) * 60, r * back(u, 1.2)))
    for x, y, r in q: pyxel.circ(x + 4, y + 5, r, C["bpdim"])
    for x, y, r in q: pyxel.circ(x, y, r * .95, C["bpline"])

SWING = [942, 972, 1008, 1044]
def master(x, y, f):
    """熱波師。タオルを、しゅっと横に振りぬく"""
    for lx in (-3, 1): pyxel.rect(x + lx, y - 7, 3, 6, C["noren1"]); pyxel.rect(x + lx, y - 1, 3, 2, C["skin1"])
    isov._master(x, y, "calm", 0)
    pyxel.rect(x - 6, y - 14, 13, 3, C["red"])
    k = min([f - s for s in SWING if f - s >= -8], key=abs, default=99)
    ang = -2.3 if k >= 20 or k < -8 else (mix(-2.3, -2.9, seg(k, -8, 0)) if k < 0 else mix(-2.9, .55, out(seg(k, 0, 5))) if k < 12 else mix(.55, -2.3, ease(seg(k, 12, 20))))
    hx, hy = x + 5, y - 13; L = 17; ux, uy = math.cos(ang), math.sin(ang)
    ax, ay = hx + ux * 7, hy + uy * 7
    pyxel.line(hx, hy, ax, ay, C["skin1"]); pyxel.line(hx, hy + 1, ax, ay + 1, C["skin1"])
    bend = -.9 if 0 <= k < 5 else .25 * math.sin(f / 5)
    p0, p1 = (ax, ay), (ax + math.cos(ang + bend * .4) * L * .55, ay + math.sin(ang + bend * .4) * L * .55)
    p2 = (p1[0] + math.cos(ang + bend) * L * .6, p1[1] + math.sin(ang + bend) * L * .6)
    nx, ny = -math.sin(ang) * 4, math.cos(ang) * 4
    for (a, b, col) in ((p0, p1, "towel0"), (p1, p2, "towel0")):
        pyxel.tri(a[0] - nx, a[1] - ny, a[0] + nx, a[1] + ny, b[0] + nx, b[1] + ny, C[col]); pyxel.tri(a[0] - nx, a[1] - ny, b[0] - nx, b[1] - ny, b[0] + nx, b[1] + ny, C[col])

def end_frame(f, dst):
    """熱波のひと振りで湯気が飛び、ロゴがあらわれる"""
    edge = mix(-80, GX + 160, ease(seg(f, 943, 964)))   # ここより左は、湯気が飛んだあと
    bp.sheet(GX, GY); pyxel.rectb(6, 6, GX - 12, GY - 12, C["bpline"]); pyxel.rectb(9, 9, GX - 18, GY - 18, C["bp2"])
    gust = [f - s for s in SWING]
    hit = f - 1063
    L = 7; lw = 9 * 6 * L - L; lx = (GX - lw) // 2; ly = 34
    if VERT: L = 8
    if SPV: L, ly = 5, 98; lw = 9 * 6 * L - L; lx = (GX - lw) // 2
    RX, RY, RT = (GX // 2, 258, 7.2) if VERT else (240, 212, 6.6) if SPV else (GX // 2, 163, 6.6)
    for i, chh in enumerate(t.GAME_TITLE):
        cx = lx + i * 6 * L
        if VERT: cx, ly = ((GX - 17 * L) // 2 + i * 6 * L, 50) if i < 3 else ((GX - 29 * L) // 2 + (i - 4) * 6 * L, 118)
        k = (edge - cx) / 24
        if k <= 0: continue
        dx = dy = 0
        u = clamp(k / 2.2); dy += (1 - back(u, 2.6)) * -26
        for q in gust[1:]:
            kk = q - i * .8 - 3
            if 0 <= kk < 24: dy += ring(kk, -5, 5, .6) - ring(0, 0); dx += ring(kk, 3, 4, .7)
        for row, line in enumerate(titlemod._GLYPHS[chh]):
            for ci, bit in enumerate(line):
                if bit == "1": pyxel.rect(cx + ci * L + dx * (1 - row / 9), ly + row * L + dy, L - 1, L - 1, C["bpline"])
        bp_room(Dr(RX, RY, RT, RT, RT), f, ring(hit, 1, 4) if hit >= 0 else 0, 1 if hit >= 0 else 0)
    rows = ("配信中", "App Store", "iPhone 版") if LIVE else ("12月23日", "App Store 配信", "予約受付中")
    x, BY = (148, 350) if VERT else (346, 150)
    if f > 962 and not (STORE or SPV):
        u = back(seg(f, 964, 974), 1.6); X = round(mix(GX + 10, x, u))
        pyxel.rect(X, BY, 108, 58, C["bp0"]); pyxel.rectb(X, BY, 108, 58, C["bpline"]); pyxel.rectb(X + 2, BY + 2, 104, 54, C["bp2"])
        pyxel.text(X + 54 - FONT.text_width(rows[1]) // 2, BY + 25, rows[1], C["bpline"], FONT)
        pyxel.text(X + 54 - FONT.text_width(rows[2]) // 2, BY + 40, rows[2], C["glow"], FONT)
    if 1046 <= f < 1063: u = (f - 1046) / 17; drop(RX, mix(RY - 47, RY - 29, u * u), 2)
    if hit == 0:
        for _ in range(12): fx.add(RX + R.uniform(-5, 5), RY - 27, R.uniform(-1.4, 1.4), R.uniform(-3, -.8), R.uniform(2, 5), R.randrange(14, 24), .5)
    for s_ in SWING[1:]:
        if 0 <= f - s_ < 5:
            for _ in range(3): fx.add((90 if VERT else 120) + (f - s_) * 22, R.uniform(296, 336) if VERT else R.uniform(150, 225), R.uniform(8, 14), R.uniform(-1.5, .5), R.uniform(2, 6), R.randrange(12, 22), .3)
    fx.step(.93); fx.draw()
    place(dst, grab(0, 0, GX, GY, None), 4, 4, 0, 0)
    if f > 958:
        u = back(seg(f, 958, 967), 2); centered(dst, text_img(t.TITLE_SUB, "bpline", edge="bp0"), CX, 790 if VERT else 590 if SPV else 404, (5.4 if VERT else 5) * max(.1, u))
    if f > 966 and not (STORE or SPV):
        u = back(seg(f, 968, 978), 2.4); centered(dst, text_img(rows[0], "glow", edge="bp0"), (x + 54) * 4, (BY + 13.5) * 4, 6 * u if u > .1 else .6)
    # 熱波師（左下に大きく）
    MX, MY = (190, 1640) if VERT else (330, 1120) if SPV else (270, 925)
    pyxel.cls(KEY); master(40, 50, f); im = grab(0, 0, 100, 60); rise = back(seg(f, 936, 942), 1.2)
    place(dst, im, 11, 11, MX - 40 * 11, MY - 50 * 11)
    # 残っている湯気は、右へ吹きとぶ
    if f < 972:
        pyxel.cls(KEY); q = []
        for x, y, r in _cov:
            push = clamp((edge + 30 - x) / 130)
            if push < 1 or x > GX: q.append((x + push * push * 260, y - push * 20, r * (1 - push) ** .6 if push < 1 else 0))
        for x, y, r in q:
            if r > .5: pyxel.circ(x + 4, y + 5, r, C["bpdim"])
        for x, y, r in q:
            if r > .5: pyxel.circ(x, y, r * .95, C["bpline"])
        place(dst, grab(0, 0, GX, GY), 4, 4, 0, 0)
        place(dst, im, 11, 11, MX - 40 * 11, MY - 50 * 11)

SPV_RT = [(0, 200, 200), (200, 216, 11), (216, 286, 45), (286, 364, 78), (364, 394, 14), (394, 504, 104), (504, 546, 30), (546, 594, 16),
          (594, 652, 56), (652, 716, 46), (716, 776, 60), (776, 806, 12), (806, 990, 184)]
ZOOM = 38
def loop_frame(k, dst):
    """検索結果用: ロゴの画面から、ストーブへ寄って、冒頭の 1 コマめにぴったりつなぐ（k: 0 → ZOOM）"""
    f = k - ZOOM; u = ease(k / ZOOM); q = seg(k, 0, 18) ** 2
    bp.sheet(GX, GY)
    e = round(40 * q)
    if e < 30: pyxel.rectb(6 - e, 6 - e, GX - 12 + 2 * e, GY - 12 + 2 * e, C["bpline"]); pyxel.rectb(9 - e, 9 - e, GX - 18 + 2 * e, GY - 18 + 2 * e, C["bp2"])
    L = 5; lx = (GX - 265) // 2
    for i, chh in enumerate(t.GAME_TITLE):
        for row, line in enumerate(titlemod._GLYPHS[chh]):
            for ci, bit in enumerate(line):
                if bit == "1": pyxel.rect(lx + i * 30 + ci * L, 98 + row * L - 150 * seg(k - i * .5, 0, 16) ** 2, L - 1, L - 1, C["bpline"])
    place(dst, grab(0, 0, GX, GY, None), 4, 4, 0, 0)
    if k < 6: centered(dst, text_img(t.TITLE_SUB, "bpline", edge="bp0"), CX, 590, 5 * (1 - (k / 6) ** 2) + .1)
    tw = 6.6 * (40 / 6.6) ** u; y0, y1 = 212 - 2.5 * 6.6, 112 + OY4; ay = mix(y0, y1, u)
    dr = Dr(240, round(ay + 2.5 * tw), tw, tw, tw)
    pyxel.cls(KEY); bp_room(dr, f); img = grab()
    if k > 8: yy, xx = np.mgrid[0:H, 0:W]; rad = mix(330, 0, ease(seg(k, 8, ZOOM - 4))); img[((xx - 240) ** 2 + ((yy - ay - 30) * 1.15) ** 2) > max(0, rad) ** 2] = 0
    place(dst, img, 4, 4, 0, 0)
    if k > 8: pyxel.cls(KEY); stove(dr, f); s_ = grab(0, 0, GX, GY); place(dst, s_, 4, 4, 0, 0, seg(k, 8, 18))
    pyxel.cls(KEY)
    if k > ZOOM - 12: drop(240, mix(-30, 20 + OY4, out(seg(k, ZOOM - 12, ZOOM))), 9)
    place(dst, grab(0, 0, GX, GY), 4, 4, 0, 0)
    pyxel.cls(KEY); master(40, 50, 990 + k); place(dst, grab(0, 0, 100, 60), 11, 11, 330 - 40 * 11 - 700 * seg(k, 0, 20) ** 2, 1120 - 50 * 11)
# App プレビュー: 台本の (始め, 終わり, 何コマで見せるか)。間のびする所だけ速くして 882 コマ（29.4 秒）に。拍（18 コマ）からはずさない
RETIME = [(0, 200, 200), (200, 216, 11), (216, 286, 39), (286, 364, 78), (364, 394, 12), (394, 504, 110), (504, 546, 30), (546, 594, 24),
          (594, 652, 58), (652, 716, 46), (716, 776, 60), (776, 806, 12), (806, 1008, 202)]
def retime():
    o = []
    for a, b, n in (SPV_RT if SPV else RETIME): o += [a + int(i * (b - a) / n) for i in range(n)]
    return o
def run(want, sink):
    for f in range(0, (max(want) if want else TOTAL - 1) + 1):
        pyxel.frame_count = f
        show = want is None or f in want
        dst = np.zeros((VH, VW, 3), np.uint8)
        if f == 108: cam.x, cam.y = P(8, 1.5)[0], P(8, 1.5)[1] - 8; cam.z = 8.
        if f < LAND: blueprint_frame(f, dst)
        elif f < END: world_events(f); world_frame(f, dst, show)
        else:
            if f == END: fx.p.clear()
            end_frame(f, dst)
        if SPV and f == 989:
            if show: sink(f, dst)
            for k in range(1, ZOOM + 0):
                pyxel.frame_count = 990 + k; d2 = np.zeros((VH, VW, 3), np.uint8); loop_frame(k, d2); sink(1000 + k, d2)
            return
        if show: sink(f, dst)

if __name__ == "__main__":
    if ARGV[0] == "--stills":
        w = [int(x) for x in ARGV[1].split(",")]; od = ARGV[2]; os.makedirs(od, exist_ok=True)
        run(set(w), lambda f, d: cv2.imwrite(f"{od}/{f:04d}.jpg", cv2.resize(d[..., ::-1], (VW // 2, VH // 2), interpolation=cv2.INTER_AREA)))
    else:
        o = ARGV[0]; tmp = o[:-4] + ".part.mp4"
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", "30", "-i", "-",
                               "-c:v", "libx264", "-preset", "medium", *(["-b:v", "11M", "-minrate", "11M", "-maxrate", "11M", "-bufsize", "11M", "-x264-params", "nal-hrd=cbr", "-profile:v", "high", "-level", "4.0"] if STORE else ["-crf", "16"]), "-pix_fmt", "yuv420p", "-vf", ("scale=3840:2560:flags=neighbor:" if SPV else "scale=1920:886:flags=area:" if STORE else "scale=") + "out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
        keep = retime() if STORE or SPV else None
        if SPV:   # ループなので、部屋が街に落ちてくる所（126 コマめ）から始めて、冒頭は後ろへ回す
            head = []
            run(set(keep), lambda f, d: head.append(cv2.imencode(".png", d, [cv2.IMWRITE_PNG_COMPRESSION, 1])[1]) if f < 126 else ff.stdin.write(d.tobytes()))
            for h_ in head: ff.stdin.write(cv2.imdecode(h_, 1).tobytes())
        else: run(set(keep) if keep else None, lambda f, d: ff.stdin.write(d.tobytes()))
        ff.stdin.close()
        assert ff.wait() == 0; os.replace(tmp, o)
