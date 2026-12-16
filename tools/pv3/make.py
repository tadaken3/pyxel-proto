"""PV 第3弾と、App Store に置く動画・画像を作る。

使い方（リポジトリの直下で）:
  python3 tools/pv3/make.py 出力フォルダ            # ぜんぶ（10 分ほど）
  python3 tools/pv3/make.py 出力フォルダ yoko tate  # えらんで作る

pyxel・numpy・opencv-python-headless と ffmpeg が要る（画面はなくてよい）。作るものは TARGETS。
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# 名前: (出力, 映像のスクリプト, 環境変数, 音, 音の処理, 秒)
TARGETS = {
    "yoko": ("pv3_yoko.mp4", "pv3.py", {}, "mix", "volume=-1dB", 36.0),                           # SNS 横長（予約受付中）
    "tate": ("pv3_tate.mp4", "pv3.py", {"VERT": "1"}, "mix", "volume=-1dB", 36.0),                # SNS 縦長
    "yoko-live": ("pv3_yoko_live.mp4", "pv3.py", {"LIVE": "1"}, "mix", "volume=-1dB", 36.0),      # 配信開始後
    "tate-live": ("pv3_tate_live.mp4", "pv3.py", {"LIVE": "1", "VERT": "1"}, "mix", "volume=-1dB", 36.0),
    "preview": ("store_preview.mp4", "preview.py", {}, "preview", "loudnorm=I=-18:TP=-2,aresample=48000", 29.5),          # App プレビュー（実際の画面）
    "preview-pv": ("store_preview_pv.mp4", "pv3.py", {"STORE": "1"}, "mix_store", "loudnorm=I=-16:TP=-2,aresample=48000", 29.4),  # App プレビュー（PV の流用）
    "search": ("store_search.mp4", "search.py", {}, None, None, None),                             # 検索結果（12 秒のループ）
    "search-pv": ("store_search_pv.mp4", "pv3.py", {"SPV": "1"}, None, None, None),                # 検索結果（PV の流用）
    "search-image": ("store_search.png", "search.py", {}, None, None, None),                       # 検索結果の画像
}


def run(args, env):
    subprocess.run(args, env={**os.environ, **env}, check=True, stderr=subprocess.PIPE if args[0] != "ffmpeg" else None)


def make(name, out, work):
    file, script, env, sound, af, sec = TARGETS[name]
    dest, env = os.path.join(out, file), {**env, "PV_WORK": work}
    py = [sys.executable, os.path.join(HERE, script)]
    if name == "search-image":
        return run([*py, "--png", "275", dest], env)
    if sound is None:
        return run([*py, dest], env)
    silent = os.path.join(work, "silent.mp4")
    run([*py, silent], env)
    wav = os.path.join(work, sound + ".wav")
    if not os.path.exists(wav):
        run([sys.executable, os.path.join(HERE, "preview_sound.py" if sound == "preview" else "sound.py")], env)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", af,
         "-c:a", "aac", "-b:a", "256k", "-t", str(sec), "-movflags", "+faststart", dest], {})


if __name__ == "__main__":
    names = sys.argv[2:] or list(TARGETS)
    if len(sys.argv) < 2 or set(names) - set(TARGETS):
        sys.exit(__doc__ + "\n作れるもの: " + " ".join(TARGETS))
    out_dir = os.path.abspath(sys.argv[1])
    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for target in names:
            try:
                make(target, out_dir, tmp)
            except subprocess.CalledProcessError as error:
                sys.exit(f"{target}: 失敗\n" + (error.stderr or b"").decode(errors="replace"))
            print(target, "→", os.path.join(out_dir, TARGETS[target][0]), flush=True)
