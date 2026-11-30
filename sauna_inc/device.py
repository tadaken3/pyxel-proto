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


def took_hidden():
    """アプリが裏に回っていたら True（1 度だけ）。index.html が立てた印を読む。"""
    if js is None:
        return False
    try:
        if js.window.saunaHidden:
            js.window.saunaHidden = False
            return True
    except Exception:
        pass
    return False


def is_touch():
    return js is not None and bool(js.window.matchMedia("(pointer: coarse)").matches)


def _data_dir():
    """PC でセーブを置くフォルダ（Pyxel が OS ごとの場所を返す）。"""
    import pyxel
    return pyxel.user_data_dir("SaunaInc", "SaunaInc")


def _file(key):
    import os
    return os.path.join(_data_dir(), key + ".json")


def load(key=SAVE_KEY):
    """保存したものを読む。なければ、または壊れていれば None。"""
    try:
        if js is not None:
            raw = js.localStorage.getItem(key)
        else:
            with open(_file(key), encoding="utf-8") as f:
                raw = f.read()
        return json.loads(raw) if raw else None
    except Exception:  # まだ保存がない・保存領域が使えない・中身が壊れている
        return None


def save(data, key=SAVE_KEY):
    """ブラウザでは localStorage、PC ではファイルに保存する。"""
    try:
        raw = json.dumps(data)
        if js is not None:
            js.localStorage.setItem(key, raw)
        else:
            with open(_file(key), "w", encoding="utf-8") as f:
                f.write(raw)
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
    try:
        if js is not None:
            js.localStorage.removeItem(SAVE_KEY)
        else:
            import os
            os.remove(_file(SAVE_KEY))
    except Exception:
        pass
