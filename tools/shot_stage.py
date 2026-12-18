"""ステージを開いて、数か月営業したところの画面を 1 枚撮る（見た目の確かめ用。PR に貼る）。

使い方（リポジトリの直下で）:
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/shot_stage.py ステージ [月数] [出力.png]
  例: SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/shot_stage.py city 3 /tmp/city.png
出力の既定は shots/ステージ_月数.png（512×288、または端末の幅）。セーブには触らない。Pillow が要る。
"""
import ctypes
import os
import sys

import numpy as np

STAGE = sys.argv[1] if len(sys.argv) > 1 else "tokyo"
MONTHS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
OUT = os.path.abspath(sys.argv[3] if len(sys.argv) > 3 else os.path.join("shots", f"{STAGE}_{MONTHS}.png"))
ROOT = os.path.abspath("sauna_inc")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pyxel  # noqa: E402
from PIL import Image  # noqa: E402

pyxel.run = lambda u, d: None
import device  # noqa: E402

device.load = lambda key=device.SAVE_KEY: None       # 手元のセーブを読まない・書かない
device.save = lambda data, key=device.SAVE_KEY: None
device.load_meta = lambda: {"best_rank": 100, "cleared": ["tokyo", "city", "mountain"], "bgm": False, "se": False,
                            "tutorial": "done", "achievements": []}
device.save_meta = lambda m: None
device.clear_save = lambda slot=0: None
device.save_archive = lambda a: None
device.load_archive = lambda: []
device.is_touch = lambda: True
import app as appmod  # noqa: E402
import const as c  # noqa: E402
from sim.game import Game  # noqa: E402

a = appmod.App()
a._play(Game(1, STAGE), new=True)
v, g = a.scene, a.game
v.tutorial = None
for _ in range(MONTHS * c.TICKS_PER_MONTH):
    g.step()
    if g.incident:
        g.incident = None
for _ in range(30):  # 画面の側を追いつかせる
    a.update()
    pyxel.flip()
v.overlay = v.overlay_data = None
v.message = None
a.draw()
W, H = pyxel.width, pyxel.height
pal = np.array([[x >> 16 & 255, x >> 8 & 255, x & 255] for x in pyxel.colors], dtype=np.uint8)
buf = np.ctypeslib.as_array(ctypes.cast(pyxel.screen.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(H, W))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
Image.fromarray(pal[buf]).save(OUT)
print(f"{OUT} {W}x{H} stage={STAGE} month={g.month} funds={g.funds:,}")
