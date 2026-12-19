"""端末まわり（画面サイズ・セーブ・タッチ判定）。PC とブラウザの差をここで吸収する。"""

import json

import const

try:  # ブラウザ（Pyodide）上でだけ使える
    import js
except ImportError:
    js = None

SAVE_KEY = "sauna_inc_save"
META_KEY = "sauna_inc_meta"  # 何度遊んでも残るもの（最高順位）
SLOTS = 3  # セーブの枠の数。1 つめは昔からの SAVE_KEY（古いセーブがそのまま 1 つめの枠になる）
ARCHIVE_KEY = "sauna_inc_archive"  # 思い出: これまでに開いたお店の記録（sim/archive.py）


def screen_size():
    """実際の画面の大きさ。高さ 288 を基準に、端末の縦横比に合わせた幅を決める（部品の座標の 2 倍）。"""
    k = const.UI_SCALE
    if js is None:
        return const.CORE_W * k, const.SCREEN_H
    w, h = js.window.innerWidth, js.window.innerHeight
    if h <= 0 or w <= h:
        return const.CORE_W * k, const.SCREEN_H
    width = round(const.CORE_H * w / h)  # 部品の座標の単位で決めてから 2 倍する（幅が必ず偶数になる）
    return max(const.CORE_W, min(const.MAX_W, width)) * k, const.SCREEN_H


def pinch():
    """2 本指のピンチ: (何回目のピンチか, 開き具合, 真ん中の x, y（0〜1）)。していなければ None。"""
    if js is None:
        return None
    try:
        p = js.window.saunaPinch
        if not p.active:
            return None
        return int(p.id), float(p.scale), float(p.x), float(p.y)
    except Exception:
        return None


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


def is_dev():
    """開発用のビルドか（TestFlight・手元で SAUNA_DEV=1）。研修をいつでもはじめから受けられる、など。"""
    import os
    try:
        import build_info
        if build_info.DEV is True:
            return True
    except ImportError:
        pass
    return os.environ.get("SAUNA_DEV") == "1"


def is_touch():
    return js is not None and bool(js.window.matchMedia("(pointer: coarse)").matches)


def _data_dir():
    """PC でセーブを置くフォルダ（Pyxel が OS ごとの場所を返す）。"""
    import pyxel
    return pyxel.user_data_dir("SaunaInc", "SaunaInc")


def _file(key):
    import os
    return os.path.join(_data_dir(), key + ".json")


def slot_key(slot):
    """セーブの枠（0 から）の保存先の名前。"""
    return SAVE_KEY if slot == 0 else f"{SAVE_KEY}_{slot + 1}"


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


def _backup(key, raw=None):
    """アプリでは、セーブの控えを localStorage の外にも置く（index.html の saunaBackup → BackupPlugin）。

    localStorage は端末の空きが足りないと片づけられることがある。raw がなければ、その控えを消す。
    """
    try:
        backup = js.window.saunaBackup
        if raw is None:
            backup.remove(key)
        else:
            backup.set(key, raw)
    except Exception:  # 控えがない（古い index.html）・書けない: 遊びは止めない
        pass


def save(data, key=SAVE_KEY):
    """ブラウザでは localStorage、PC ではファイルに保存する。"""
    try:
        raw = json.dumps(data)
        if js is not None:
            js.localStorage.setItem(key, raw)
            _backup(key, raw)
        else:
            with open(_file(key), "w", encoding="utf-8") as f:
                f.write(raw)
    except Exception:
        pass


def load_meta():
    """やり直しても残るもの: 最高順位、受賞したことのあるステージ、音の設定。"""
    from sim import location
    meta = load(META_KEY)
    meta = meta if isinstance(meta, dict) else {}
    try:
        best = max(1, min(const.START_RANK, int(meta.get("best_rank", const.START_RANK))))
    except (TypeError, ValueError):
        best = const.START_RANK
    cleared = meta.get("cleared")
    cleared = [s for s in location.ORDER if isinstance(cleared, list) and s in cleared]
    tutorial = meta.get("tutorial")  # 研修の進み具合: なし / 章の番号 / "done"
    if not (tutorial == "done" or (type(tutorial) is int and tutorial >= 0)):
        tutorial = None
    from sim import achievements
    got = meta.get("achievements")
    got = [k for k in achievements.KEYS if isinstance(got, list) and k in got]
    from sim import rating_ask
    asked = meta.get("review")  # App Store の評価をもうお願いした場面
    asked = [k for k in rating_ask.MOMENTS if isinstance(asked, list) and k in asked]
    slot = meta.get("slot")  # さいごに遊んだセーブの枠（古い記録にはない: 1 つめ）
    slot = slot if type(slot) is int and 0 <= slot < SLOTS else 0
    return {"best_rank": best, "cleared": cleared, "bgm": meta.get("bgm") is not False,
            "se": meta.get("se") is not False, "tutorial": tutorial, "achievements": got, "review": asked,
            "awake": meta.get("awake") is True,  # 画面を消さない（古い記録にはない: オフ）
            "guide": meta.get("guide") is True,  # 案内つきの店で、ぜんぶの機能を開いたことがある（古い記録にはない: まだ）
            "slot": slot}


def save_meta(meta):
    save(meta, META_KEY)


def load_archive():
    data = load(ARCHIVE_KEY)
    return [e for e in data if isinstance(e, dict)] if isinstance(data, list) else []


def save_archive(archive):
    save(archive, ARCHIVE_KEY)


# --- 追加パック（有料の追加ステージ）----------------------------------
# 決済はアプリ側（Capacitor の課金プラグイン → StoreKit）が受け持つ。index.html の window.saunaStore が窓口:
#   owned: 買ったパックの id の配列 / buy(packId): 購入画面を出す / restore(): 購入を復元する
# いまはプラグインを入れていないので、窓口はいつも「何も買っていない」を返す。

def owned_packs():
    """買った追加パックの id（知っているパックだけ）。PC やプラグインがないときは空。"""
    from sim import location
    if js is None:
        return frozenset()
    try:
        store = js.window.saunaStore
        owned = list(store.owned.to_py()) if store and store.owned else []
    except Exception:
        return frozenset()
    return frozenset(p for p in owned if p in location.PACKS)


def request_purchase(pack):
    """そのパックの購入画面を出してもらう。窓口がなければ False。結果は owned_packs で読む。"""
    from sim import location
    if js is None or pack not in location.PACKS:
        return False
    try:
        js.window.saunaStore.buy(pack)
        return True
    except Exception:
        return False


def restore_purchases():
    """購入を復元してもらう（機種変更したとき。App Store の審査で必要）。窓口がなければ False。"""
    if js is None:
        return False
    try:
        js.window.saunaStore.restore()
        return True
    except Exception:
        return False


# --- お店の名前の入力 -----------------------------------------------------
def can_type():
    """文字を入力できるか（アプリとブラウザ。iOS では日本語のキーボードの入った入力欄が出る）。"""
    return js is not None


def ask_name(title, current):
    """名前を入力してもらう。入力された文字列、やめたら None。

    JavaScript の prompt を使う（iOS のアプリでは Capacitor が入力欄つきの確認画面を出す）。
    入力している間、ゲームは止まる。
    """
    if js is None:
        return None
    try:
        answer = js.window.prompt(title, current)
    except Exception:
        return None
    return None if answer is None else str(answer)


# --- シェア -----------------------------------------------------------------
def share(png, text):
    """画像（PNG のバイト列）と文をシェアする。

    アプリでは index.html の window.saunaShare（Capacitor の Share / Filesystem で iOS の共有シート）、
    PC では画像をセーブと同じフォルダに保存する。結果: "shared" / "saved" / None（できなかった）。
    """
    import base64
    if js is not None:
        try:
            js.window.saunaShare(base64.b64encode(png).decode("ascii"), text)
            return "shared"
        except Exception:
            return None
    try:
        import os
        path = os.path.join(_data_dir(), "share.png")
        with open(path, "wb") as f:
            f.write(png)
        return "saved"
    except Exception:
        return None


awake_on = False  # 画面を消さない設定（経営 → その他）


def set_keep_awake(on):
    """遊んでいる間、端末の画面が自動で消えないようにする（アプリは iOS の設定、ブラウザは Wake Lock）。"""
    global awake_on
    awake_on = bool(on)
    if js is None:
        return False
    try:
        js.window.saunaKeepAwake(awake_on)
        return True
    except Exception:
        return False


def open_url(url):
    """外のページを開く（お問い合わせの LINE など）。https だけ。開けたら True。"""
    if not (isinstance(url, str) and url.startswith("https://")):
        return False
    try:
        if js is not None:
            return bool(js.window.saunaOpenUrl(url))
        import webbrowser
        return bool(webbrowser.open(url))
    except Exception:
        return False


def request_review():
    """App Store の評価のお願いを出してもらう（アプリだけ。出すかどうかは iOS が決める）。"""
    if js is None:
        return False
    try:
        js.window.saunaReview()
        return True
    except Exception:
        return False


def clear_save(slot=0):
    try:
        if js is not None:
            js.localStorage.removeItem(slot_key(slot))
            _backup(slot_key(slot))
        else:
            import os
            os.remove(_file(slot_key(slot)))
    except Exception:
        pass
