"""M0 技術検証用の最小アプリ。

iOS 化の前に確かめたい点（設計書 7-2）を 1 画面で試す:
タップ入力 / 音 / セーブの永続化 / 端末に合わせた画面サイズ / 客 80 人ぶんの描画速度 / 日本語フォント。
"""

import json
import random
import time

import pyxel

try:  # ブラウザ（Pyodide）上でだけ使える
    import js
except ImportError:
    js = None

BASE_W, BASE_H = 256, 144
MAX_W = 320
SAVE_KEY = "sauna_inc_probe"
NUM_SPRITES = 80


def screen_size():
    """高さ 144 を基準に、端末の縦横比に合わせた幅を決める。"""
    if js is None:
        return BASE_W, BASE_H
    w, h = js.window.innerWidth, js.window.innerHeight
    if h <= 0 or w <= h:
        return BASE_W, BASE_H
    return max(BASE_W, min(MAX_W, round(BASE_H * w / h))), BASE_H


def load_save():
    if js is None:
        return {}
    raw = js.localStorage.getItem(SAVE_KEY)
    return json.loads(raw) if raw else {}


def store_save(data):
    if js is not None:
        js.localStorage.setItem(SAVE_KEY, json.dumps(data))


def log(msg):
    print(f"[probe] {msg}")


class Probe:
    def __init__(self):
        self.w, self.h = screen_size()
        pyxel.init(self.w, self.h, title="SAUNA Inc. probe", fps=30)
        pyxel.mouse(False)
        self.font = pyxel.Font("assets/umplus_j10r.bdf")
        pyxel.images[0].set(0, 0, ["00444400", "04ffff40", "04f0f040", "00ffff00",
                                   "0c8888c0", "0f8888f0", "00500500", "00500500"])
        pyxel.sounds[0].set("c3e3g3c4", "p", "6", "n", 6)

        save = load_save()
        self.taps = save.get("taps", 0)
        self.loaded_taps = self.taps
        self.last_tap = None
        rnd = random.Random(1)
        self.sprites = [[rnd.uniform(0, self.w - 8), rnd.uniform(20, self.h - 28),
                         rnd.choice((-1, 1)) * rnd.uniform(0.3, 1.0),
                         rnd.choice((-1, 1)) * rnd.uniform(0.3, 1.0)]
                        for _ in range(NUM_SPRITES)]
        self.t0 = time.time()
        self.frames = 0
        self.fps = 0.0
        log(f"init screen={self.w}x{self.h} loaded_taps={self.loaded_taps} js={'yes' if js else 'no'}")
        pyxel.run(self.update, self.draw)

    def update(self):
        for s in self.sprites:
            s[0] += s[2]
            s[1] += s[3]
            if not 0 <= s[0] <= self.w - 8:
                s[2] = -s[2]
            if not 20 <= s[1] <= self.h - 28:
                s[3] = -s[3]
        if pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT):
            self.taps += 1
            self.last_tap = (pyxel.mouse_x, pyxel.mouse_y)
            pyxel.play(0, 0)
            store_save({"taps": self.taps})
            log(f"tap #{self.taps} at {self.last_tap}")
        self.frames += 1
        now = time.time()
        if now - self.t0 >= 2.0:
            self.fps = self.frames / (now - self.t0)
            self.frames, self.t0 = 0, now
            log(f"fps={self.fps:.1f}")

    def draw(self):
        pyxel.cls(3)
        for x, y, _, _ in self.sprites:
            pyxel.blt(x, y, 0, 0, 0, 8, 8, 0)
        pyxel.rect(0, 0, self.w, 14, 1)
        pyxel.text(4, 2, f"画面 {self.w}x{self.h}  {self.fps:.0f}fps  客{NUM_SPRITES}", 7, self.font)
        pyxel.rect(0, self.h - 16, self.w, 16, 0)
        pyxel.text(4, self.h - 13, f"タップ {self.taps}回（前回の保存 {self.loaded_taps}回）", 10, self.font)
        pyxel.rectb(0, 0, self.w, self.h, 8)  # 画面の端が欠けていないかの確認用
        if self.last_tap:
            x, y = self.last_tap
            pyxel.circb(x, y, 6, 7)
            pyxel.line(x - 9, y, x + 9, y, 7)
            pyxel.line(x, y - 9, x, y + 9, 7)


Probe()
