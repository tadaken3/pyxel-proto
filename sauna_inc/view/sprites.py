"""ドット絵。文字列で定義してイメージバンク 0 に転送する（0 = 透明）。"""

import pyxel

_SPRITES = {
    # サウナストーブ
    "stove": ["01111110", "1d7d7dd1", "15555551", "15dddd51",
              "15d55d51", "15dddd51", "15555551", "01100110"],
    # 観葉植物
    "plant": ["00b00b00", "0b3bb3b0", "b3b33b3b", "03b33b30",
              "00b33b00", "00044000", "00444400", "00444400"],
    # スタッフ（受付）
    "staff": ["00111100", "01111110", "01f1f110", "00ffff00",
              "0c7777c0", "0f7777f0", "00500500", "00500500"],
    # 客。1（髪）と 8（服）は描くときに色を差し替える
    "guest": ["00111100", "01111110", "01f1f110", "00ffff00",
              "0f8888f0", "0f8888f0", "00500500", "00500500"],
    # 風呂おけ
    "bucket": ["00000000", "00000000", "07000070", "0a9999a0",
               "09999990", "0a9999a0", "00999900", "00000000"],
}
_ORDER = list(_SPRITES)
SIZE = 8


def load():
    for i, name in enumerate(_ORDER):
        pyxel.images[0].set(i * SIZE, 0, _SPRITES[name])


HAIR = (1, 4, 9, 10, 13, 2)        # 客の髪の色
WEAR = (8, 12, 11, 14, 6, 7, 10)   # 客の服の色


def draw(name, x, y):
    pyxel.blt(x, y, 0, _ORDER.index(name) * SIZE, 0, SIZE, SIZE, 0)


def draw_guest(x, y, look, head_only=False):
    """look から髪と服の色を決めて描く。head_only は水風呂につかっているとき。"""
    pyxel.pal(1, HAIR[look % len(HAIR)])
    pyxel.pal(8, WEAR[(look // 7) % len(WEAR)])
    u = _ORDER.index("guest") * SIZE
    if head_only:
        pyxel.blt(x, y + 4, 0, u, 0, SIZE, 4, 0)
    else:
        pyxel.blt(x, y, 0, u, 0, SIZE, SIZE, 0)
    pyxel.pal()
