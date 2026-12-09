"""色: Pyxel の 16 色のうしろに、新しいメイン画面の色を足す。

0〜15 は今までどおり（旧い画面と const の色名はそのまま使える）。新しい色は C["名前"] で引く。
"""

import pyxel

PALETTE = {
    # 空・山・木
    "sky0": 0x7fbfdc, "sky1": 0x9fd0e4, "sky2": 0xc2e2ee, "sky3": 0xe4f2f5, "snow": 0xf4f8fa,
    "haze0": 0xa7c3d2, "haze1": 0x8eaec0, "meadow0": 0x7fae6a, "meadow1": 0x93bf78,
    "tree0": 0x24503a, "tree1": 0x2f6a47, "tree2": 0x4a8f52,
    # 東京
    "night0": 0x1a2342, "night1": 0x2b3560, "night2": 0x4a4479, "night3": 0x8a5a7f, "dusk": 0xd98a6a,
    "bldg0": 0x1f2438, "bldg1": 0x2b3150, "bldg2": 0x3a4266, "win0": 0xffd98a, "win1": 0x9fd8ff,
    "asph0": 0x3b3d44, "asph1": 0x4b4e57, "asph2": 0x5e626c,
    # 地方都市
    "day0": 0xa9d6ec, "day1": 0xc8e6f2, "day2": 0xe6f4f7, "roof0": 0x8a4b3c, "roof1": 0x4f6a85,
    "house0": 0xe8dcc6, "house1": 0xcbbfa8, "field0": 0x8fbf6a, "field1": 0xa6cf7d, "road": 0xb9b3a6,
    # 木・タイル・水
    "cedar0": 0x8a4f26, "cedar1": 0xb26a33, "cedar2": 0xd08a48, "cedar3": 0xe8ac6a, "cedar4": 0xf3c78e,
    "deck0": 0x6e4e33, "deck1": 0x8f6844, "deck2": 0xb08458,
    "tile0": 0x7f9aa6, "tile1": 0xb9ccd4, "tile2": 0xdfeaee, "tile3": 0xf5f9fa,
    "water0": 0x1d6fa8, "water1": 0x2f93c9, "water2": 0x6cc3e8, "water3": 0xb8e6f7,
    "soda0": 0x3aa6a0, "soda1": 0x8fe0d4, "rock0": 0x6f6a63, "rock1": 0x8f887e,
    # 壁・床
    "wall0": 0xc9b48f, "wall1": 0xe2d2b2, "wall2": 0xf1e6cf, "cap": 0xfff8ea,
    "floor0": 0x4a3324, "floor1": 0x5c4130, "floor2": 0x6d4f3b,
    "concrete0": 0x9a958c, "concrete1": 0xb3ada3, "carpet0": 0x7b5a45, "carpet1": 0x93705a,
    # 設備
    "metal0": 0x2c2c33, "metal1": 0x4b4b55, "metal2": 0x7a7a86,
    "stone0": 0x6e6a66, "stone1": 0x9b958e, "stone2": 0xc9c2b8,
    "fire0": 0xe0522b, "fire1": 0xff9a3c, "glow": 0xffd77a,
    "fridge": 0xe9eef2, "bottle0": 0xf2a33a, "bottle1": 0x67c0e0,
    "plant0": 0x3c7d46, "plant1": 0x5aa95a, "pot": 0xb5653b,
    "sofa0": 0x6f4a8a, "sofa1": 0x8c65a8, "cloth": 0xf3efe6, "noren0": 0x223f77, "noren1": 0x34599c,
    # 人
    "skin0": 0xf6cfae, "skin1": 0xdea47c, "skin2": 0xa46c49,
    "hair0": 0x2a2120, "hair1": 0x6b4527, "hair2": 0xb9b2a8, "hair3": 0xc9843c,
    "towel0": 0xf8f6ef, "towel1": 0x5b8fd8, "towel2": 0xe98da6, "towel3": 0x8bc48a, "towel4": 0xf2c94c,
    "felt0": 0xb89a6c, "felt1": 0xdcc296, "hatred": 0xc4513c, "staff": 0x2e6e8e,
    # 画面の枠（木と生成りのあたたかい色。前は紺: ui0 1d2027 / ui1 2c3340 / ui2 3d5079 / ui3 5674ad / ui4 252a33）
    "line": 0x2a1d17, "ui0": 0x211b17, "ui1": 0x3a2f27, "ui2": 0x5b4733, "ui3": 0xc9a56c,
    "text": 0xf6f4ee, "gold": 0xffd25a, "pink": 0xff8fa3, "lime": 0x9be564, "red": 0xd9473c,
    "dark0": 0x1e1c1f, "accent0": 0xa8502e, "accent1": 0xd9773f, "muted": 0xa39686, "ui4": 0x2b231d,
    # 内装のテーマ（和モダン・北欧・昭和レトロ・インダストリアル・森の小屋）と外観
    "sumi0": 0x2f2d33, "sumi1": 0x45424a, "sumi2": 0x5c5862, "hinoki0": 0xe7cf9f, "hinoki1": 0xd4b27a,
    "white0": 0xf7f6f2, "white1": 0xe4e1da, "white2": 0xcfcac0, "birch0": 0xeedcb8, "birch1": 0xd9c196,
    "rtile0": 0x4f8f86, "rtile1": 0x77b3a6, "rtile2": 0xa6d4c7, "rred0": 0xa8322b, "rred1": 0xc94a3c,
    "conc0": 0x6f7175, "conc1": 0x8a8c90, "conc2": 0xa5a7ab, "steel0": 0x3f4852, "steel1": 0x58636f,
    "log0": 0x7a4a2a, "log1": 0x9c6438, "log2": 0xbd8450, "neon0": 0xff4fa3, "neon1": 0x4ff0ff,
    "lit0": 0x6a6670, "lit1": 0x857a78,  # 夜の地面にもれる店の明かり
    "petal": 0xf7b8cc, "leaf0": 0xd9772e, "leaf1": 0xc0452a,
    # 図面（青焼き）: 紙 / 方眼 / 太い方眼・細い線 / 線
    "bp0": 0x1d3a6b, "bp1": 0x24477d, "bp2": 0x2f5288, "bpline": 0xe6eef8, "bpdim": 0x9fb6d6,
}
C = {name: 16 + i for i, name in enumerate(PALETTE)}


def setup():
    """起動時に 1 度だけ呼ぶ。"""
    pyxel.colors[:] = list(pyxel.colors)[:16] + list(PALETTE.values())
