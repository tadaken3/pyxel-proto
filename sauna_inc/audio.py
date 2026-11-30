"""効果音と BGM。すべてコードで定義する（音声ファイルなし）。

チャンネル: 0・1 = BGM / 2 = 操作音 / 3 = できごとの音
"""

import pyxel

# 効果音: 名前 → (番号, チャンネル, 音符, 音色, 音量, 効果, 速さ)
_SE = {
    "tap": (0, 2, "c3", "p", "3", "f", 6),
    "ok": (1, 2, "c3g3", "p", "44", "nf", 6),
    "error": (2, 2, "e2c2", "s", "44", "nf", 10),
    "build": (3, 3, "c2e2g2c3e3", "s", "45554", "nnnnf", 7),
    "pay": (4, 3, "g3c4", "p", "32", "nf", 5),
    "totonou": (5, 3, "e3g3b3e4", "t", "5666", "nnnf", 9),
    "goal": (6, 3, "c3e3g3c4g3c4", "p", "555665", "nnnnnf", 8),
    "rank_up": (7, 3, "g2c3e3g3c4", "s", "45566", "nnnnf", 9),
    "rank_down": (8, 3, "e3c3a2", "t", "554", "nnf", 14),
    "win": (9, 3, "c3c3g3g3e3g3c4rc4", "p", "556666707", "nnnnnnnnf", 12),
    "over": (10, 3, "e2d2c2a1", "t", "5554", "nnnf", 24),
}
_BGM_MELODY, _BGM_BASS = 20, 21
_MELODY = "e3rg3ra3rg3r" "e3rd3rc3rrr" "d3re3rg3re3r" "d3rc3rd3rrr"
_BASS = "c2rrrg1rrr" "a1rrre1rrr" "f1rrrc2rrr" "g1rrrg1rrr"

bgm_on = True
se_on = True
_bgm_ready = False
_playing = False


def setup():
    """起動時に 1 回。BGM が用意できなくてもゲームは続ける。"""
    global _bgm_ready
    for number, _, notes, tone, volume, effect, speed in _SE.values():
        pyxel.sounds[number].set(notes, tone, volume, effect, speed)
    try:
        pyxel.sounds[_BGM_MELODY].set(_MELODY, "t", "3", "f", 34)
        pyxel.sounds[_BGM_BASS].set(_BASS, "t", "4", "f", 34)
        pyxel.musics[0].set([_BGM_MELODY], [_BGM_BASS], [], [])
        _bgm_ready = True
    except Exception as error:  # Pyxel の版によって音楽の指定方法がちがう場合
        print(f"[sauna] bgm unavailable: {error}")


def play(name):
    if se_on:
        number, channel = _SE[name][:2]
        pyxel.play(channel, number)


def update_bgm():
    """設定に合わせて BGM を鳴らす / 止める。毎フレーム呼んでよい。"""
    global _playing
    want = bgm_on and _bgm_ready
    if want and not _playing:
        pyxel.playm(0, loop=True)
    elif not want and _playing:
        pyxel.stop(0)
        pyxel.stop(1)
    _playing = want
