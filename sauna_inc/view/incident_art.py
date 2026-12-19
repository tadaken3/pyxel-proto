"""出来事（珍客・ハプニング）の窓に出す一枚絵。

客のドット絵（iso.person）をそのまま使い、等倍で描いた絵を 2 倍に拡大して出す。
絵は出来事ごとに 1 枚（sim/incidents.py の INCIDENTS と同じ鍵）。網点は使わない（拡大するとざらつく）。
"""
import pyxel

from view import iso
from view.palette import C

W, H = 100, 42   # 絵の大きさ（等倍）
ZOOM = 2
_img = None


def _planks(x, y, w, h, a, b, step=6):
    pyxel.rect(x, y, w, h, C[a])
    for k in range(step, h, step):
        pyxel.line(x, y + k, x + w - 1, y + k, C[b])


def _tiles(x, y, w, h, a, b, step=6):
    pyxel.rect(x, y, w, h, C[a])
    for k in range(step, h, step):
        pyxel.line(x, y + k, x + w - 1, y + k, C[b])
    for k in range(step, w, step):
        pyxel.line(x + k, y, x + k, y + h - 1, C[b])


def _sauna_room(x, y, bench_w):
    _planks(x, y, W, 26, "cedar2", "cedar0")
    pyxel.rect(x, y + 26, W, 16, C["cedar0"])
    pyxel.rect(x + 6, y + 27, bench_w, 5, C["cedar4"])
    pyxel.rect(x + 6, y + 32, bench_w, 3, C["cedar2"])


def _stove(x, y, lit):
    """ストーブ（左上が x, y。幅 16・高さ 18）。lit: 火が入っている。"""
    if lit:  # 火のあかり（べた塗りの 2 段）
        pyxel.elli(x - 8, y - 10, 32, 30, C["cedar3"])
        pyxel.elli(x - 4, y - 6, 24, 24, C["cedar4"])
    pyxel.rect(x, y, 16, 18, C["metal1"])
    pyxel.rect(x, y, 16, 2, C["metal2"])
    for k in range(5):
        pyxel.circ(x + 2 + k * 3, y - 2 - k % 2, 2, C["metal0"])
    pyxel.rect(x + 5, y + 8, 6, 3, C["fire0" if lit else "steel0"])
    if lit:
        pyxel.pset(x + 7, y + 9, C["fire1"])


def _clock(x, y, hand):
    """壁の時計（hand: 赤い針の向き "up" / "right"）。"""
    pyxel.rect(x, y, 11, 11, C["towel0"])
    pyxel.rectb(x, y, 11, 11, C["cedar0"])
    pyxel.line(x + 5, y + 5, x + 5, y + 2, C["red" if hand == "up" else "line"])
    pyxel.line(x + 5, y + 5, x + 8, y + 5, C["red" if hand == "right" else "line"])


def _spark(x, y, col="glow"):
    pyxel.line(x - 3, y - 3, x + 3, y + 3, C[col])
    pyxel.line(x - 3, y + 3, x + 3, y - 3, C[col])


def _zzz(x, y):
    for k, n in enumerate((3, 4, 5)):
        ox, oy = x + k * 6, y - k * 6
        pyxel.line(ox, oy, ox + n, oy, C["towel0"])
        pyxel.line(ox + n, oy, ox, oy + n, C["towel0"])
        pyxel.line(ox, oy + n, ox + n, oy + n, C["towel0"])


def _lounger(x, y, towel=None):
    """寝いす（足もとの左が x、座面の高さが y）。towel: 置きっぱなしのタオルの色。"""
    pyxel.rect(x, y, 18, 3, C["towel0"])                      # 座面
    pyxel.rect(x, y + 3, 18, 1, C["conc2"])
    for k in range(7):                                        # 起き上がった背もたれ
        pyxel.rect(x + 17 + k, y - 1 - k, 3, 3, C["towel0"])
    pyxel.line(x + 20, y + 1, x + 26, y - 5, C["conc2"])
    for lx in (x + 2, x + 15):
        pyxel.rect(lx, y + 4, 2, 5, C["metal1"])
    if towel:
        pyxel.rect(x + 5, y - 2, 9, 2, C[towel])
        pyxel.rect(x + 5, y, 9, 2, C[towel])


def _deck(x, y, sky="day"):
    top, low = ("night0", "night1") if sky == "night" else ("sky1", "sky2")
    pyxel.rect(x, y, W, 24, C[top])
    pyxel.rect(x, y + 14, W, 10, C[low])
    _planks(x, y + 24, W, 18, "deck1", "deck0", 5)


def _pool(x, y, w):
    """水風呂（ふちの左上が x, y）。"""
    pyxel.rect(x, y, w, 12, C["tile3"])
    pyxel.rect(x + 2, y + 2, w - 4, 10, C["water2"])
    for k in range(3, w - 8, 9):
        pyxel.line(x + k + 2, y + 5 + k % 4, x + k + 6, y + 5 + k % 4, C["water3"])


def _thermo(x, y, level, col):
    """壁の温度計（level: 0～12 の液の高さ）。"""
    pyxel.rect(x, y, 9, 18, C["towel0"])
    pyxel.rectb(x, y, 9, 18, C["metal0"])
    pyxel.rect(x + 4, y + 15 - level, 2, level, C[col])
    pyxel.circ(x + 4, y + 15, 1, C[col])


# --- 出来事ごとの絵（x, y は絵の左上）---------------------------------------
def _gaman(x, y):
    _sauna_room(x, y, 62)
    _clock(x + 43, y + 3, "up")
    _stove(x + 78, y + 21, True)
    iso.person(x + 22, y + 35, 0b1000_0001_0010, "sit", hat=True, face=1, mood="sweat")
    iso.person(x + 52, y + 35, 0b0010_1100_0101, "sit", hat=True, face=-1, mood="sweat")
    pyxel.line(x + 33, y + 17, x + 41, y + 17, C["glow"])     # にらみ合い
    pyxel.pset(x + 35, y + 14, C["glow"])
    pyxel.pset(x + 39, y + 20, C["glow"])


def _diver(x, y):
    _tiles(x, y, W, 24, "tile2", "tile1")
    pyxel.rect(x, y + 24, W, 18, C["tile1"])
    _pool(x + 34, y + 28, 60)
    pyxel.rect(x + 6, y + 31, 8, 6, C["hinoki0"])             # 使われなかった、かけ湯のおけ
    pyxel.rect(x + 6, y + 31, 8, 1, C["hinoki1"])
    iso.person(x + 52, y + 24, 0b0001_0100_0010, "stand", face=1)   # 宙に浮いている
    for px, py in ((42, 8), (40, 13), (44, 18)):              # いきおいの線
        pyxel.line(x + px, y + py, x + px - 5, y + py + 2, C["towel0"])
    for px, py in ((66, 26), (71, 23), (76, 27), (62, 24), (80, 25)):   # しぶき
        pyxel.rect(x + px, y + py, 2, 2, C["water3"])
    iso.person(x + 84, y + 40, 0b0110_0001_1001, "bath", face=-1, mood="sad")   # 入っていた人


def _nushi(x, y):
    _deck(x, y)
    pyxel.circ(x + 12, y + 8, 4, C["glow"])
    for px in (30, 42, 92):                                   # 遠くの木
        pyxel.tri(x + px, y + 10, x + px - 5, y + 24, x + px + 5, y + 24, C["tree1"])
    _lounger(x + 44, y + 30, "hatred")                        # いちばんいい椅子に、置きっぱなしのタオル
    for px, py in ((48, 20), (62, 16), (72, 22)):             # 特等席のきらめき
        pyxel.line(x + px - 2, y + py, x + px + 2, y + py, C["glow"])
        pyxel.line(x + px, y + py - 2, x + px, y + py + 2, C["glow"])
    iso.person(x + 84, y + 40, 0b0000_1001_0000, "stand", face=-1, kind="bather")   # 椅子の主（うで組みで見はる）
    pyxel.rect(x + 80, y + 25, 9, 2, C["skin0"])
    pyxel.rect(x + 80, y + 12, 9, 3, C["gold"])               # 主のしるしの冠
    for k in (0, 4, 8):
        pyxel.rect(x + 80 + k, y + 10, 1, 2, C["gold"])
    for k, look in enumerate((0b0100_0011_0110, 0b1011_0100_0001)):   # 座れずに待つ人たち
        iso.person(x + 12 + k * 14, y + 40 - k, look, "stand", face=1, mood="sad")
    pyxel.line(x + 34, y + 20, x + 38, y + 20, C["towel0"])   # ため息
    pyxel.line(x + 36, y + 17, x + 40, y + 17, C["towel0"])


def _tv_crew(x, y):
    pyxel.rect(x, y, W, 26, C["wall2"])
    pyxel.rect(x, y + 22, W, 4, C["wall1"])
    _planks(x, y + 26, W, 16, "floor1", "floor0", 5)
    for k in range(3):                                        # のれん
        pyxel.rect(x + 4 + k * 8, y + 2, 7, 12, C["noren1" if k % 2 else "noren0"])
    iso.person(x + 24, y + 39, 0b0011_0010_0100, "stand", face=1, clothed=True)     # レポーター
    pyxel.rect(x + 30, y + 22, 2, 5, C["metal0"])             # マイク
    pyxel.circ(x + 31, y + 21, 1, C["red"])
    iso.person(x + 62, y + 40, 0b1010_0101_0011, "stand", face=-1, clothed=True)    # カメラの人
    pyxel.rect(x + 46, y + 17, 12, 7, C["metal0"])            # カメラ
    pyxel.rect(x + 42, y + 19, 4, 3, C["metal1"])
    pyxel.pset(x + 56, y + 18, C["red"])
    pyxel.line(x + 88, y + 40, x + 88, y + 12, C["metal1"])   # 照明
    pyxel.line(x + 83, y + 40, x + 93, y + 40, C["metal1"])
    pyxel.rect(x + 82, y + 4, 12, 9, C["metal0"])
    pyxel.rect(x + 82, y + 5, 3, 7, C["glow"])
    for k in (-1, 0, 1):
        pyxel.line(x + 80, y + 8 + k * 3, x + 74, y + 8 + k * 6, C["glow"])


def _sleeper(x, y):
    _deck(x, y, "night")
    pyxel.circ(x + 86, y + 8, 5, C["glow"])                   # 三日月
    pyxel.circ(x + 84, y + 7, 4, C["night0"])
    for px, py in ((24, 5), (38, 10), (56, 4), (70, 12), (30, 16)):
        pyxel.pset(x + px, y + py, C["towel0"])
    _clock(x + 4, y + 3, "right")
    _lounger(x + 2, y + 31)
    _lounger(x + 36, y + 31)
    _lounger(x + 70, y + 31)
    iso.person(x + 47, y + 29, 0b0101_0100_1011, "lie", mood="totonou")
    _zzz(x + 62, y + 18)


def _heart(x, y):
    pyxel.rect(x, y, 2, 2, C["pink"])
    pyxel.rect(x + 3, y, 2, 2, C["pink"])
    pyxel.rect(x, y + 1, 5, 2, C["pink"])
    pyxel.rect(x + 1, y + 3, 3, 1, C["pink"])
    pyxel.pset(x + 2, y + 4, C["pink"])


def _influencer(x, y):
    pyxel.rect(x, y, W, 26, C["wall2"])
    pyxel.rect(x, y + 22, W, 4, C["wall1"])
    _planks(x, y + 26, W, 16, "floor1", "floor0", 5)
    for k in range(3):                                        # のれん
        pyxel.rect(x + 76 + k * 7, y + 1, 6, 9, C["noren1" if k % 2 else "noren0"])
    iso.person(x + 80, y + 33, 0b0001_0000_0001, "stand", face=-1, clothed=True, mood="sad")  # こまる受付（台の奥）
    pyxel.rect(x + 60, y + 25, 38, 14, C["cedar2"])           # 受付の台
    pyxel.rect(x + 58, y + 23, 42, 3, C["cedar4"])
    pyxel.line(x + 60, y + 32, x + 97, y + 32, C["cedar0"])
    iso.person(x + 28, y + 40, 0b1001_0110_0010, "stand", face=1, clothed=True, kind="sauner")
    pyxel.rect(x + 33, y + 23, 6, 2, C["skin1"])              # スマホをつき出す、うで
    pyxel.rect(x + 38, y + 17, 6, 9, C["metal0"])
    pyxel.rect(x + 39, y + 18, 4, 6, C["water3"])
    for px, py in ((8, 6), (14, 16), (4, 24)):                # いいねのハート
        _heart(x + px, y + py)
    pyxel.rect(x + 44, y + 2, 17, 13, C["towel0"])            # ふきだし: 「タダにして」
    pyxel.tri(x + 44, y + 13, x + 49, y + 15, x + 42, y + 19, C["towel0"])
    pyxel.circ(x + 52, y + 8, 4, C["gold"])
    pyxel.circb(x + 52, y + 8, 4, C["cedar0"])
    pyxel.rect(x + 51, y + 6, 3, 1, C["cedar0"])
    pyxel.rect(x + 52, y + 6, 1, 5, C["cedar0"])
    pyxel.line(x + 46, y + 13, x + 58, y + 3, C["red"])
    pyxel.line(x + 46, y + 12, x + 58, y + 2, C["red"])


def _big_stove(x, y):
    _sauna_room(x, y, 46)
    _stove(x + 66, y + 20, False)
    for px, py, r in ((74, 11, 3), (79, 6, 4), (72, 2, 3)):   # 黒いけむり
        pyxel.circ(x + px, y + py, r, C["conc0"])
    _spark(x + 91, y + 21)
    _thermo(x + 52, y + 4, 4, "water2")
    iso.person(x + 18, y + 35, 0b0011_0001_0001, "sit", hat=True, face=1, mood="sad")
    iso.person(x + 38, y + 35, 0b1001_1000_0110, "sit", face=1, mood="cold")
    for px in (10, 28, 46):                                   # ふるえ
        pyxel.line(x + px, y + 14, x + px, y + 17, C["water3"])


def _chiller(x, y):
    _tiles(x, y, W, 24, "tile2", "tile1")
    pyxel.rect(x, y + 24, W, 18, C["tile1"])
    _pool(x + 4, y + 28, 58)
    iso.person(x + 22, y + 40, 0b0010_0001_0101, "bath", face=1, mood="sad")
    iso.person(x + 44, y + 40, 0b0111_0100_0000, "bath", face=-1, mood="relax")
    for px in (16, 30, 50):                                   # ぬるい湯気
        pyxel.line(x + px, y + 20, x + px + 1, y + 17, C["towel0"])
        pyxel.line(x + px + 1, y + 16, x + px, y + 13, C["towel0"])
    _thermo(x + 64, y + 4, 10, "fire0")
    pyxel.rect(x + 76, y + 18, 20, 20, C["metal2"])           # 止まったチラー
    pyxel.rect(x + 76, y + 18, 20, 2, C["white0"])
    pyxel.circb(x + 86, y + 29, 6, C["metal0"])
    pyxel.line(x + 81, y + 29, x + 91, y + 29, C["metal0"])
    pyxel.line(x + 86, y + 24, x + 86, y + 34, C["metal0"])
    pyxel.pset(x + 79, y + 22, C["red"])
    _spark(x + 92, y + 12, "fire1")


def _viral(x, y):
    pyxel.rect(x, y, W, 26, C["sky1"])
    pyxel.rect(x, y + 16, W, 10, C["sky2"])
    pyxel.rect(x, y + 26, W, 16, C["asph2"])
    pyxel.line(x, y + 34, x + W - 1, y + 34, C["asph1"])
    pyxel.rect(x, y + 4, 26, 24, C["wall2"])                  # 店の入口
    pyxel.rect(x, y + 2, 28, 3, C["cedar0"])
    for k in range(3):
        pyxel.rect(x + 3 + k * 7, y + 8, 6, 10, C["noren1" if k % 2 else "noren0"])
    pyxel.rect(x + 3, y + 18, 20, 10, C["dark0"])
    looks = (0b0011_0010_0100, 0b1010_0101_0011, 0b0101_1000_0110, 0b1100_0011_1001, 0b0001_0110_0010, 0b0110_1011_0101)
    for k, look in enumerate(looks):                          # 開店前の長い列
        iso.person(x + 34 + k * 12, y + 38 + k % 2 * 2, look, "stand", face=-1, clothed=True,
                   kind=("sauner", None, "worker", None, "sauner", "family")[k])
    pyxel.rect(x + 80, y + 2, 9, 13, C["metal0"])             # 拡散した投稿
    pyxel.rect(x + 81, y + 3, 7, 10, C["water3"])
    pyxel.rect(x + 83, y + 6, 2, 2, C["pink"])
    pyxel.rect(x + 85, y + 6, 2, 2, C["pink"])
    pyxel.rect(x + 83, y + 7, 4, 2, C["pink"])
    pyxel.rect(x + 84, y + 9, 2, 1, C["pink"])
    for px, py in ((92, 4), (94, 9), (76, 5)):
        pyxel.pset(x + px, y + py, C["glow"])


def _storm(x, y):
    pyxel.rect(x, y, W, 30, C["steel0"])                      # 暗い空
    pyxel.rect(x, y, W, 7, C["conc0"])                        # たれこめる雲（べた塗りの段）
    for px, w in ((0, 22), (30, 26), (66, 20)):
        pyxel.rect(x + px, y + 7, w, 3, C["conc0"])
    pyxel.rect(x, y + 30, W, 12, C["asph0"])
    pyxel.line(x + 6, y + 36, x + 22, y + 36, C["asph2"])     # 水たまり
    pyxel.line(x + 34, y + 39, x + 46, y + 39, C["asph2"])
    pyxel.rect(x + 56, y + 14, 40, 18, C["wall2"])            # 店
    pyxel.rect(x + 53, y + 11, 46, 4, C["cedar0"])
    pyxel.rect(x + 80, y + 18, 12, 9, C["glow"])              # 窓のあかり
    pyxel.line(x + 86, y + 18, x + 86, y + 26, C["cedar0"])
    for k in range(3):                                        # 風にあおられる、のれん
        for j in range(8):
            pyxel.rect(x + 60 + k * 6 - j // 2, y + 16 + j, 5, 1, C["noren1" if k % 2 else "noren0"])
    for j in range(20):                                       # しなる木（幹は左へ弓なり）
        pyxel.rect(x + 30 - (j * j) // 34, y + 33 - j, 2, 1, C["cedar0"])
    pyxel.elli(x + 4, y + 9, 20, 9, C["tree0"])
    pyxel.elli(x + 1, y + 12, 12, 5, C["tree1"])
    for px, py in ((34, 15), (41, 21), (47, 13)):             # 飛ばされる葉
        pyxel.rect(x + px, y + py, 2, 1, C["tree1"])
    pyxel.tri(x + 44, y + 7, x + 40, y + 16, x + 44, y + 15, C["glow"])    # いなずま
    pyxel.tri(x + 44, y + 14, x + 39, y + 24, x + 47, y + 15, C["glow"])
    for px, py in ((12, 22), (24, 27), (38, 30), (50, 25), (8, 30), (52, 34), (70, 35), (88, 34), (98, 38), (20, 38)):
        pyxel.line(x + px, y + py, x + px - 2, y + py + 4, C["water3"])     # 雨（店と木にはかけない）


SCENES = {"gaman": _gaman, "diver": _diver, "nushi": _nushi, "tv_crew": _tv_crew, "sleeper": _sleeper,
          "influencer": _influencer, "big_stove": _big_stove, "chiller": _chiller, "viral": _viral, "storm": _storm}


def draw(key, X, Y):
    """出来事 key の絵を、画面の (X, Y)（実際の解像度）を左上にして 2 倍で描く。絵がなければ何もしない。"""
    global _img
    scene = SCENES.get(key)
    if scene is None:
        return False
    if _img is None:
        _img = pyxel.Image(W, H)
    pyxel.clip(X, Y, W, H)                 # 等倍で画面に描いて写し取り、同じ場所に 2 倍で貼る
    scene(X, Y)
    pyxel.clip()
    _img.blt(0, 0, pyxel.screen, X, Y, W, H)
    pyxel.rect(X - 2, Y - 2, W * ZOOM + 4, H * ZOOM + 4, C["line"])
    pyxel.blt(X + W * (ZOOM - 1) // 2, Y + H * (ZOOM - 1) // 2, _img, 0, 0, W, H, scale=ZOOM)
    return True
