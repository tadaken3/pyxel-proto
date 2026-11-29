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
    # 風呂おけ
    "bucket": ["00000000", "00000000", "07000070", "0a9999a0",
               "09999990", "0a9999a0", "00999900", "00000000"],
}
_ORDER = list(_SPRITES)
SIZE = 8


def load():
    for i, name in enumerate(_ORDER):
        pyxel.images[0].set(i * SIZE, 0, _SPRITES[name])


def draw(name, x, y):
    pyxel.blt(x, y, 0, _ORDER.index(name) * SIZE, 0, SIZE, SIZE, 0)
