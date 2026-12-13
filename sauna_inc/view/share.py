"""自分のお店を SNS でシェアする: お店の絵に店名と成績の帯をのせた画像と、一言の文を作る。

画像は画面（pyxel.screen）を読んで PNG にする（拡大してドットをくっきりさせる）。
送り先（iOS の共有シート・ブラウザ・PC のファイル）は device.share が受け持つ。
"""

import struct
import zlib

import pyxel

import const as c
import text_ja as t
from sim import titles
from view import gfx as ui
from view import uikit

SCALE = 3  # 画像は画面の 3 倍（1536×864）。SNS で縮められてもドットがつぶれにくい


def result_text(game):
    """成績の一言: ムシュランの最高の全国順位とハット。まだ発表がなければ ★評価。"""
    done = [r for r in game.judgments if "rank" in r]
    if done:
        best = min(done, key=lambda r: (r["rank"], -r["hats"]))
        text = t.SHARE_RANK.format(rank=f"{best['rank']:,}")
        if best.get("selected"):
            text += t.SHARE_SELECTED
        hats = max(r["hats"] for r in game.judgments)
        return text + (t.SHARE_HATS.format(n=hats) if hats else "")
    return t.SHARE_RATING.format(rating=f"{game.rating:.1f}")


def share_text(game, name):
    stage = t.LOCATIONS[game.location][0]
    return t.SHARE_TEXT.format(name=name, stage=stage, year=game.year, result=result_text(game),
                               title=t.TITLES[titles.title(game)][0])


def draw_banner(game, name, font, screen_w):
    """画面の下に、ロゴ・店名・ステージと年・成績・ゲーム名の帯を描く（操作バーの上にかぶせる）。"""
    w = screen_w // c.UI_SCALE
    top = c.BAR_Y - 12
    ui.rect(0, top, w, c.CORE_H - top, c.BLACK)
    ui.line(0, top, w, top, c.YELLOW)
    uikit.logo(4 * c.UI_SCALE, (top + 3) * c.UI_SCALE, 44, game.brand)
    ui.text(30, top + 3, name, c.YELLOW, font)
    badge = t.SHARE_TITLE.format(title=t.TITLES[titles.title(game)][0])  # 称号は店名のすぐ右に
    ui.text(30 + font.text_width(name) + 4, top + 3, badge, c.LIME, font)
    line = t.SHARE_LINE.format(stage=t.LOCATIONS[game.location][0], year=game.year, result=result_text(game))
    ui.text(30, top + 15, line, c.WHITE, font)
    tag = t.SHARE_TAG
    ui.text(w - font.text_width(tag) - 4, top + 15, tag, c.GRAY, font)
    title = "THE SAUNA"
    ui.text(w - font.text_width(title) - 4, top + 3, title, c.YELLOW, font)


def capture_png(scale=SCALE):
    """いまの画面を PNG のバイト列にする（scale 倍に拡大）。"""
    w, h = pyxel.width, pyxel.height
    lut = [bytes(((v >> 16) & 255, (v >> 8) & 255, v & 255)) * scale for v in pyxel.colors]
    screen = pyxel.screen
    raw = bytearray()
    for y in range(h):
        row = b"\x00" + b"".join(lut[screen.pget(x, y)] for x in range(w))
        raw += row * scale
    return encode_png(w * scale, h * scale, bytes(raw))


def encode_png(w, h, raw):
    """フィルタ済みの行（先頭 1 バイトがフィルタの種類）から RGB の PNG を作る。"""
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    header = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 6))
            + chunk(b"IEND", b""))
