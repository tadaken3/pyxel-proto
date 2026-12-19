# CLAUDE.md

Pyxel 製のサウナ経営シミュレーション「THE SAUNA」。ブラウザ（Pyodide）で動き、Capacitor で iOS アプリにしている。
ユーザーとのやりとり・コミット文・ドキュメント・コードのコメントは日本語で書く。

## よく使うコマンド

```bash
# テスト（コミットの前に必ず通す。画面のない環境では xvfb が要る）
SDL_AUDIODRIVER=dummy xvfb-run -a python3 -m pytest tests -q

# ブラウザで動かす（最初に 1 回だけ ./tools/fetch_pyxel_web.sh）
python3 -m http.server 8000 --directory sauna_inc

# バランスの確認: 年数 / 乱数の種 / 遊び方（なし・play・sento・pro・mix・cold・single・mild・begin・steam・bsteam）。ステージは STAGE=city のように環境変数で
python3 tools/balance.py 5 1 play

# 3 ステージ × 4 つの遊び方 × 種 をまとめて回す。数字を変える前とあとで残して、compare で並べる
python3 tools/balance.py matrix 5 3 /tmp/before.json
python3 tools/balance.py compare /tmp/before.json /tmp/after.json
python3 tools/balance.py guests /tmp/after.json /tmp/before.json   # 客層（種類・サウナ歴・新規とリピーター）の変わり方

# 研修を、タップだけで最後まで通せるかの点検（テストからも呼ばれる）
SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/check_tutorial.py

# ストア用の文言と設定の点検
python3 tools/asc_metadata.py check
```

## つくり

| 場所 | 中身 |
|---|---|
| `sauna_inc/sim/` | ゲームのルール。Pyxel に触らない純粋な Python（`game.py` が中心）。テストはここを直接たたく |
| `sauna_inc/view/` | 画面。`main_view.py`（店の画面）、`iso.py`（斜め見下ろしの絵）、`panel.py`（建築モード）、`palette.py`（色） |
| `sauna_inc/app.py` | 場面の切り替えと、毎フレームの進行 |
| `sauna_inc/const.py` | 数値の定数（バランスはここと `sim/location.py`） |
| `sauna_inc/text_ja.py` | 画面に出す文はすべてここ |
| `sauna_inc/device.py` + `index.html` | 端末との窓口（セーブ、シェア、ピンチ、評価のお願い）。PC とブラウザの差をここで吸収する |
| `ios/` | Capacitor の iOS プロジェクト。アプリ独自の Swift は `ios/App/App/` |
| `tests/test_game.py` | テスト。試験用のステージ `lab` を先頭で登録している |
| `tools/` | バランス計測、紹介動画（`make_pv.py`、第 3 弾とストア用の別版は `pv3/`）、ストア用の画像と設定、ビルドの補助 |
| `store/` | App Store に出す文言・設定・スクリーンショット |
| `docs/sauna_inc_design.md` | 設計書。仕様を変えたら 7 章に節を足す |

画面は 512×288（横は端末に合わせて 640 まで）。UI の部品は半分の 256×144 の座標で書き、`view/gfx.py` が 2 倍にして描く。

## 守ること

- ルールは `sim/`、見た目は `view/` に分ける。`sim/` から Pyxel や `view/` を読まない
- 画面の文を足したら `text_ja.py` に置く。フォントにない字は空白になる（「〜」は使えないので「～」。字の有無を確かめるテストがある）
- セーブ（`Game.to_dict` / `from_dict`）に項目を足すときは、古いセーブでも読めるように省略可にして、読むときに値を確かめる。`device.load_meta` も同じ
- ファイルを新しく作る前に、同じ名前がないか見る（`sim/review.py` は口コミの文。評価のお願いは `sim/rating_ask.py`）
- 半透明の網かけは 0.5 の市松だけ使う（ほかの濃さは拡大したときにざらつく）
- 数値をいじったら `tools/balance.py` で 5 年ぶん回して、順位の変わり方を見る
- 実在の店や人をもじった名前（ライバル店・審査員）は、実名に戻さない
- モデルの名前をコミット文・PR・コードに書かない

## ブランチと配信

- `develop` に入ると TestFlight、`main` に入ると App Store 向けのビルドが GitHub Actions で走る（`ios/`・`sauna_inc/` などを変えたとき）
- 作業は作業用のブランチで行い、PR は頼まれたときだけ作る（向き先は `develop`）
- `ios/`・`sauna_inc/`・`tools/` などを変えた PR には iOS のビルド確認（`ios-build.yml`）が走る。Swift や Xcode のプロジェクトを変えたら、その結果を見る
- 作業ブランチを TestFlight に送るとき:
  `gh api -X POST repos/tadaken3/the-sauna/actions/workflows/ios-testflight.yml/dispatches -f ref=<ブランチ>`
- 手順の詳しい説明: `docs/ios_testflight.md`（配信）、`docs/ios_release.md`（公開）、`docs/ios_build.md`（Mac でのビルド）

## 画面を確かめる

- 画面のない環境でも、`xvfb-run` の下で Pyxel を動かして `pyxel.screenshot` で絵を取れる。`tools/make_store_shots.py` と `tools/make_pv.py` が手本
- その環境では `pyxel.frame_count` が自分では進まない。動きを撮るときは `pyxel.flip()` を呼ぶ
- 実機でしか分からないもの（ピンチの手ざわり、iOS の評価ダイアログ、音）は、確かめていないと正直に伝える

## ネタ記録（Threads投稿用）

作業の区切りごとに `neta/YYYY-MM-DD.md`（日付は日本時間）に追記し、作業内容と一緒にコミットすること。
ファイルがなければ作成し、あれば末尾に追記する。毎晩の自動処理がこのファイルを読んで Threads 投稿の下書きを作る。

各エントリの形式：

```
## HH:MM（作業の短いタイトル）
- 依頼内容：ユーザーの言葉のまま、または要点
- やったこと：何ができたか
- 詰まった点・意外だった点・うまくいったコツ
- SNSで話せそうな一言：失敗談や気づきも歓迎
```

- 事実だけを書き、誇張しない
- APIキー・パスワード・個人情報は書かない
