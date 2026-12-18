# CLAUDE.md

Pyxel 製のサウナ経営シミュレーション「THE SAUNA」。ブラウザ（Pyodide）で動き、Capacitor で iOS アプリにしている。
ユーザーとのやりとり・コミット文・ドキュメント・コードのコメントは日本語で書く（持ち主が日本語で読むため）。

## チェック

```bash
bash scripts/check.sh   # テスト・固定セーブ・ストアの文・ネタの秘密。13 秒ほど。Pyxel は自分で入れる
```

クラウドのセッションでは、止まる前に Stop フックがこれを走らせ、落ちていれば作業に戻される。CI（`check` ジョブ）も同じものを回す。
落ちたら、テスト・`tests/saves/`・`tests/acceptance/`・`scripts/check.sh`・`.claude/` を書き換えて通さない（そこが判定なので、書き換えると何も確かめていないことになる）。コードの側を直し、直せない理由があればそう言って止まる。
動かして確かめる手順（バランスの 5 年計測、画面の撮影）は `/verify` スキル。

```bash
python3 tools/balance.py 5 1 play                 # 遊び方の一覧と matrix・compare・guests の使い方は balance.py の先頭に
python3 -m http.server 8000 --directory sauna_inc  # ブラウザで動かす。最初に 1 回だけ ./tools/fetch_pyxel_web.sh
```

テストは試験用のステージ `lab` を `tests/test_game.py` の先頭で登録し、`tests/conftest.py` が故障・応募・評判での解放などの乱れを止めている。本物の条件で確かめたいテストはそれを戻す（`tests/test_saves.py` が手本）。

## 完了とは

- `bash scripts/check.sh` が通る
- 数字やステージを変えたら、`tools/balance.py` の `matrix` と `compare` で前後を比べ、既存のステージの順位が意図せず動いていないことを PR に書く（バランスの崩れはテストでは捕まらない）
- 画面を変えたら、`tools/shot_stage.py` で撮って自分で見て、PR に貼る
- 実機でしか分からないもの（ピンチの手ざわり、iOS の評価ダイアログ、音）は、確かめていないと書く

## 守ること

- ルールは `sauna_inc/sim/`、見た目は `sauna_inc/view/`。`sim/` から Pyxel や `view/` を読まない（テストが画面なしで速く回り、balance.py が何年ぶんも一気に回せるのはこのため）
- 数値は `const.py` と `sim/location.py` に置く（バランスをいじる場所を 1 か所にして、balance.py の比較で追えるように）
- 画面の文は `text_ja.py` に置く。フォントにない字は空白になる（「〜」は使えないので「～」。字の有無を確かめるテストがある）
- セーブ（`Game.to_dict` / `from_dict`）に項目を足すときは省略可にして、読むときに値を確かめる。`device.load_meta` も同じ。`const.SAVE_VERSION` は上げない（上げると、すべてのプレイヤーのセーブが読めなくなる。`tests/saves/` のテストが止める）
- ファイルを新しく作る前に、同じ名前がないか見る（`sim/review.py` は口コミの文。評価のお願いは `sim/rating_ask.py`）。似た名前のファイルが二重にでき、片方だけ直すことになるため
- 半透明の網かけは 0.5 の市松だけ使う（ほかの濃さは拡大したときにざらつく）
- 実在の店や人をもじった名前（ライバル店・審査員）は、実名に戻さない（実在の店や人に迷惑をかけないため）
- モデルの名前をコミット文・PR・コードに書かない（持ち主の方針）
- 画面は 512×288（横は端末に合わせて 640 まで）。UI の部品は半分の 256×144 の座標で書き、`view/gfx.py` が 2 倍にして描く（ドットがにじまないように）

## さわってはいけないもの

- `develop`・`main` への push とマージ（`develop` に入ると TestFlight、`main` に入ると App Store 向けのビルドとタグが自動で出て、ビルド番号は戻せない）。作業は作業用のブランチで行い、PR は頼まれたときだけ作る（向き先は `develop`）
- TestFlight に送るのは 1 セッションで 1 回まで、送る前にひと言知らせる（ビルド番号を使い切らないため）:
  `gh api -X POST repos/tadaken3/the-sauna/actions/workflows/ios-testflight.yml/dispatches -f ref=<ブランチ>`
- `tools/asc_metadata.py push` は App Store Connect のストアの文を上書きする。実行する前に必ず聞く（`--dry-run` と `check` は自由）
- `git reset --hard`・`git checkout -- .`・`git clean -f`・`git push --force` など、まだコミットしていない作業を消すもの
- `ios/` の Swift や Xcode のプロジェクトを変えたら、PR で走る `ios-build.yml` の結果を見る（Linux ではビルドを確かめられない）

手順の詳しい説明: `docs/ios_testflight.md`（配信）、`docs/ios_release.md`（公開）、`docs/ios_build.md`（Mac でのビルド）、`docs/sauna_inc_design.md`（設計書。仕様を変えたら 7 章に節を足す）

## 画面を確かめる

- 画面のない環境でも、`xvfb-run` の下で Pyxel を動かして絵を取れる。`tools/shot_stage.py` が最小の手本、`tools/make_store_shots.py` と `tools/make_pv.py` が凝った手本
- その環境では `pyxel.frame_count` が自分では進まない。動きを撮るときは `pyxel.flip()` を呼ぶ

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
