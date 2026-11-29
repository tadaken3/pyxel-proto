"""端末まわり（画面サイズ・セーブ・タッチ判定）。PC とブラウザの差をここで吸収する。"""

import json

import const

try:  # ブラウザ（Pyodide）上でだけ使える
    import js
except ImportError:
    js = None

SAVE_KEY = "sauna_inc_save"
META_KEY = "sauna_inc_meta"  # 何度遊んでも残るもの（最高順位）


def screen_size():
    """高さ 144 を基準に、端末の縦横比に合わせた幅を決める。"""
    if js is None:
        return const.CORE_W, const.CORE_H
    w, h = js.window.innerWidth, js.window.innerHeight
    if h <= 0 or w <= h:
        return const.CORE_W, const.CORE_H
    width = round(const.CORE_H * w / h)
    return max(const.CORE_W, min(const.MAX_W, width)), const.CORE_H


def is_touch():
    return js is not None and bool(js.window.matchMedia("(pointer: coarse)").matches)


def load(key=SAVE_KEY):
    if js is None:
        return None
    try:
        raw = js.localStorage.getItem(key)
        return json.loads(raw) if raw else None
    except Exception:  # 保存領域が使えない・中身が壊れている
        return None


def save(data, key=SAVE_KEY):
    if js is None:
        return
    try:
        js.localStorage.setItem(key, json.dumps(data))
    except Exception:
        pass


def load_meta():
    """やり直しても残るもの: 最高順位と音の設定。"""
    meta = load(META_KEY)
    meta = meta if isinstance(meta, dict) else {}
    try:
        best = max(1, min(const.START_RANK, int(meta.get("best_rank", const.START_RANK))))
    except (TypeError, ValueError):
        best = const.START_RANK
    return {"best_rank": best, "bgm": meta.get("bgm") is not False, "se": meta.get("se") is not False}


def save_meta(meta):
    save(meta, META_KEY)


def clear_save():
    if js is not None:
        try:
            js.localStorage.removeItem(SAVE_KEY)
        except Exception:
            pass
