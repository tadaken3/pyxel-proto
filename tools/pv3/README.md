# tools/pv3/ — PV 第 3 弾と、ストア用の動画の別版

第 1 弾・第 2 弾（`make_pv.py`・`make_pv2.py`）は、アプリの画面をそのまま撮る。第 3 弾は、ゲームの描画コード（`sauna_inc/view/`）を呼んで店の絵を作り、自前のカメラで寄ったり引いたりする。ストーブに落ちた一滴から最後のロゴまで、暗転なしでつなぐ。

```bash
pip install pyxel==3.0.5 numpy opencv-python-headless   # ほかに ffmpeg
python3 tools/pv3/make.py 出力フォルダ                   # ぜんぶ
python3 tools/pv3/make.py 出力フォルダ yoko-live tate-live
```

| 名前 | 中身 |
|---|---|
| `yoko`・`tate` | SNS 用（1920×1080・1080×1920、36 秒）。最後に「12月23日 App Store 配信 予約受付中」 |
| `yoko-live`・`tate-live` | 同じもので、最後が「配信中」 |
| `preview` | App プレビュー（1920×886・29.5 秒）。`app.py` を動かして、本物の画面だけを撮る |
| `preview-pv` | App プレビュー。PV を 29.4 秒に詰め、日付を外したもの。審査で止まるかもしれない |
| `search` | 検索結果用（3840×2560・12 秒・音なし・ループ） |
| `search-pv` | 検索結果用。PV の流用（29.8 秒・ループ） |
| `search-image` | 検索結果用の画像 |

| ファイル | 中身 |
|---|---|
| `make.py` | 映像と音を作って、1 本にまとめる |
| `pv3.py` | PV の台本と絵。コマ番号は「台本」の所にまとめてある（30fps・1 拍 = 18 コマ） |
| `sound.py` | PV の音。外部の素材は使わない。旋律と一部の効果音はゲーム本編のもの。`pv3.py` と同じコマ番号で置くので、時刻を変えたら両方直す（早送りの表 `RETIME` と `RT` も同じにする） |
| `preview.py`・`preview_sound.py` | App プレビューの台本と音（本編の BGM と効果音だけ） |
| `search.py` | 検索結果用の 12 秒ループ |

直すときは、書き出す前に静止画で見る（環境変数の意味は `pv3.py` のはじめ）。

```bash
VERT=1 python3 tools/pv3/pv3.py --stills 60,484,650,1012 /tmp/stills
```
