"""App Store の検索結果に出る動画（3:2・3840×2560・12 秒・切れ目なくループ）。サウナ → 水風呂 → 外気浴 を、ひとりのお客さんが回りつづける。
ふつうは make.py から呼ぶ。直接のとき: python3 tools/pv3/search.py 出力.mp4 | --stills 0,40 フォルダ | --png 275 出力.png"""
import os, sys, subprocess, math, random
os.environ["SEARCH"] = "1"; AR = [a if a.startswith("--") or a.replace(",", "").isdigit() else os.path.abspath(a) for a in sys.argv[1:]]; sys.argv = ["x", "--none"]
import pv3 as V
from pv3 import *
LOOP = 360
g.facade = "neon"; g.water_temp = 16
v.speed_index = 0
GUESTS = []   # (plan x, y, z, pose, mood, look, 帽子, 種類)
fba = g.world.by_id[rid["bath"]]
for i, (sx, sy) in enumerate(fba.spots):
    if i in (1, 4, 6): GUESTS.append((sx + 4, sy + 7, 4, "bath", "relax", [0x2b3, 0x1514, 0x9c1][i % 3], False, ["bather", None, None][i % 3]))
top = max(fsa.heights)
for i, h in enumerate(fsa.heights):
    if i in (1,): GUESTS.append((fsa.spots[i][0] + 4, fsa.spots[i][1] + 7, h, "sit", "sweat", 0x7a3, True, None))
CHAIR2 = sorted(fre.spots, key=lambda s: (s[1], s[0]))[-1]
def rt(pts, f): return route(pts, f)
IN, OUT, SPL = (80, 28), (110, 34), 138
def who(f):
    """(x, y, z, pose, mood, face, hat)"""
    if f < 92: return SEAT[0] + (.5 if f > 74 and f % 4 < 2 else 0), SEAT[1], SEAT[2], "sit", "sweat", 1, True
    if f < 100: u = (f - 92) / 8; return mix(SEAT[0], 80, u), mix(SEAT[1], 28, u), mix(SEAT[2], 0, u) + 8 * math.sin(math.pi * u), "walk", "sweat", 1, True
    if f < 124: (x, y), d = route([(100, (80, 28)), (106, (80, 42)), (119, (110, 42)), (124, (110, 34))], f); return x, y, 0, "walk", "sweat", 1, True
    if f < SPL: u = (f - 124) / 14; return 110, mix(34, 16, u), mix(0, 4, u) + 24 * math.sin(math.pi * u), "stand", None, 1, True
    if f < 198: k = f - SPL; return 110, 16, 4 - 3 * math.exp(-k / 5) * math.cos(k * .5), "bath", "cold", -1, True
    if f < 208: u = (f - 198) / 10; return 110, mix(16, 34, u), mix(4, 0, u) + 12 * math.sin(math.pi * u), "stand", None, -1, True
    if f < 244: (x, y), d = route([(208, (110, 34)), (214, (110, 42)), (236, (CHAIR[0], 42)), (244, (CHAIR[0], 52))], f); return x, y, 0, "walk", None, -1 if d < 0 else 1, True
    if f < 251: u = (f - 244) / 7; return CHAIR[0], mix(52, CHAIR[1], u), 4 * u + 6 * math.sin(math.pi * u), "stand", None, 1, True
    if f < 326: return CHAIR[0], CHAIR[1], 4 + (math.sin((f - 251) / 9) > .5), "lie", "totonou", 1, False
    if f < 333: u = (f - 326) / 7; return CHAIR[0], mix(CHAIR[1], 52, u), 4 * (1 - u) + 6 * math.sin(math.pi * u), "stand", None, 1, True
    if f < 352: (x, y), d = route([(333, (CHAIR[0], 52)), (339, (CHAIR[0], 42)), (345, (80, 42)), (352, (80, 28))], f); return x, y, 0, "walk", None, 1, True
    u = (f - 352) / 8; return mix(80, SEAT[0], u), mix(28, SEAT[1], u), mix(0, SEAT[2], u) + 8 * math.sin(math.pi * u), "stand", None, 1, True
def draw_who(f):
    x, y, z, pose, mood, face, hat = who(f); sx, sy = ISO.plan(x, y, z)
    if pose in ("walk", "stand") and z < 3: pyxel.dither(.5); pyxel.elli(sx - 6, sy - 2, 13, 5, C["line"]); pyxel.dither(1.)
    isov.person(sx, sy, HERO, pose, hat, face, kind="sauner", mood=mood, own=OWN)
    if pose == "bath": hat_at(sx, sy - 13)
    if pose == "lie": hat_at(sx - 2, sy - 4)
def camera(f):
    """1 周でもとにもどる、ゆっくりした動き"""
    n = 24; X = Y = 0   # お客さんの位置を、前後でならす（ループの継ぎ目もまたぐ）
    for k in range(-n, n + 1):
        h = who((f + k + 6) % LOOP); a, b = ISO.plan(h[0], h[1], 8); X += a; Y += b
    X /= 2 * n + 1; Y /= 2 * n + 1; cx, cy = ISO.plan(88, 34, 12)
    return mix(cx, X, .86), mix(cy, Y, .84) - 17, 23.5 + .9 * math.cos(2 * math.pi * (f - 290) / LOOP)
pf, ws, spk = V.Puffs(1), [], []
def frame(n, show):
    f = n % LOOP; V.R.seed(1000 + f); R = V.R; pyxel.frame_count = f
    sx, sy = ISO.plan(93, 15, 18)
    if f % 9 == 0: pf.add(sx, sy, R.uniform(-.2, .1), -.6, 1.3, 20, .2)
    if 30 <= f < 50: pf.add(sx + R.uniform(-4, 4), sy, R.uniform(-1.8, .9), R.uniform(-1.8, -.7), R.uniform(2, 4.5), R.randrange(18, 32), .5)
    if f == SPL:
        x, y = ISO.plan(110, 16, 8)
        for i in range(70): a = R.uniform(-2.9, -.25); s = R.uniform(1.2, 4.2); ws.append([x + R.uniform(-8, 8), y, math.cos(a) * s * .7, math.sin(a) * s, R.randrange(12, 28), R.random() < .5])
    if 256 <= f < 320 and f % 3 == 0: x, y = ISO.plan(CHAIR[0], CHAIR[1], 8); spk.append([x + R.uniform(-14, 16), y + R.uniform(-6, 6), 34])
    pf.step()
    for p in ws: p[0] += p[2]; p[1] += p[3]; p[3] += .3; p[4] -= 1
    ws[:] = [p for p in ws if p[4] > 0]
    for p in spk: p[1] -= .5; p[2] -= 1
    spk[:] = [p for p in spk if p[2] > 0]
    if not show: return None
    dst = np.zeros((VH, VW, 3), np.uint8); cam.x, cam.y, cam.z = camera(f)
    if AR[0] == '--png': cam.x += 15; cam.y += 3; cam.z = 19.5
    cam.squash = 0; cam.sx = cam.sy = 0
    z = 11.5; bx, by = mix(330, cam.x, .5), mix(172, cam.y, .5)
    place(dst, bgimg("tokyo"), z, z, CX - clamp(bx, CX / z + 1, W - CX / z - 1) * z, CY - clamp(by, CY / z + 1, BGH - (VH - CY) / z - 1) * z)
    pyxel.cls(KEY); im, lab = static(); pyxel.blt(0, 0, im, 0, 0, W, H)
    h = who(f); hd = h[0] + h[1]; done = False
    for q in sorted(GUESTS, key=lambda q: q[0] + q[1]):
        if not done and q[0] + q[1] > hd: draw_who(f); done = True
        isov.person(*ISO.plan(*q[:3]), q[5], q[3], q[6], 1, kind=q[7], mood=q[4])
    if not done: draw_who(f)
    pf.draw("towel0", "stone2")
    for p in ws: s = 3 if p[4] > 15 else 2 if p[4] > 5 else 1; pyxel.rect(p[0], p[1], s, s, C["water3" if p[5] else "water2"])
    for x, y, l in spk:
        col = C["gold" if l % 6 < 3 else "towel0"]; pyxel.pset(x, y, col)
        if l % 8 < 4: [pyxel.pset(x + a, y + b, col) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    for fn, x, y, a in lab: fn(round(x), round(y) - (13 if a[0] == '16℃' else 0), *a)
    put_world(dst, grab())
    if 258 <= f < 324:
        hx, hy = cam.scr(*ISO.plan(CHAIR[0] + 6, CHAIR[1], 44)); s = (21 if AR[0] == '--png' else 22) * back(clamp((f - 258) / 9), 2.2) * (1 - seg(f, 316, 324))
        if s > 1: centered(dst, sign("ととのった！", "gold", "ui1"), hx, hy, s)
    return dst
def runall(want, sink):
    for n in range(LOOP * 2):
        show = n >= LOOP and (want is None or n - LOOP in want); d = frame(n, show)
        if show: sink(n - LOOP, d)
if __name__ == "__main__":
    if AR[0] == "--stills":
        os.makedirs(AR[2], exist_ok=True); runall({int(x) for x in AR[1].split(",")}, lambda f, d: cv2.imwrite(f"{AR[2]}/{f:04d}.jpg", cv2.resize(d[..., ::-1], (960, 640), interpolation=cv2.INTER_AREA)))
    elif AR[0] == "--png": runall({int(AR[1])}, lambda f, d: cv2.imwrite(AR[2], d[..., ::-1]))
    else:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", AR[0]], stdin=subprocess.PIPE)
        runall(None, lambda f, d: ff.stdin.write(d.tobytes())); ff.stdin.close(); assert ff.wait() == 0
