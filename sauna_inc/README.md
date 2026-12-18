# THE SAUNA

設計は [docs/sauna_inc_design.md](../docs/sauna_inc_design.md)。

タイトル画面から始まり、立地（都心・地方都市・山あい・柱のビル・浜小屋）をえらんで店をひらき、5 年以内にサウナの名店ガイド「ムシュラン」に選ばれることをめざす。PC とブラウザで最初から最後まで遊べる。iOS アプリは GitHub Actions でビルドして TestFlight に配信している。

## 遊び方

| やりたいこと | 操作 |
|---|---|
| 建てる・広げる・とりこわす・飾る | 下の［建てる］（建築モード）。一覧を横に送り、置く場所へドラッグする |
| 内装・外観・こだわりを変える | 設備をタップ |
| 部屋を動かす | 部屋を長押し（0.5 秒）して、置きたい場所までなぞる |
| 建物を右に広げる | 建物の右どなりの［＋増築］の札を 2 回タップ |
| 設定・方針（客層・営業時間・ルール）・損益・スタッフ・銀行・ブランド（店名・ロゴ・グッズ） | 下の［経営］ |
| 店の評価（今やること・審査の点・経営の数字・迷言） | 上の帯（資金・客・★）をタップ |
| 宣伝 | 下の［宣伝］ |
| 2 階の増築と切り替え | 下の［+2F］→ 建てたあとは［1F］［2F］ |
| 店の中を見て回る | 1 本指でずらす、2 本指でつまんで拡大・縮小（PC は右はしの［＋］［－］） |
| 客の様子を見る | 客をタップ |
| 時間の速さ | 右下のボタン（×1 → ×2 → ×4 → 停止）。メニューを開いている間は止まる |
| 実績・撮影してシェア・研修（チュートリアル）・ライセンス・音のオンオフ・タイトルにもどる | ［経営］→［その他］ |
| これまでに開いたお店を見る | タイトル画面の右上の［思い出］ |

遊んでいる間は 10 秒ごとと月末に、自動でセーブされる。セーブは 1 つだけで、［はじめから］を選ぶと今の店は閉店になる（思い出には残る）。

## 準備（最初に 1 回）

リポジトリのルートで実行する。Pyxel Web の実行環境（Pyxel 3.0.5 と Pyodide）を `sauna_inc/vendor/` に取得し、通信なしで起動できるように読み込み先も書き換える。Node.js（npm）と curl が必要。`vendor/` はリポジトリに入れていない。

```bash
./tools/fetch_pyxel_web.sh
```

## ブラウザで動かす

```bash
python3 -m http.server 8000 --directory sauna_inc
```

PC では http://localhost:8000/ を開く。M0 の検証用アプリは http://localhost:8000/probe.html 。

## PC でそのまま動かす

Pyxel（3.0.5）を入れてあれば、ブラウザを通さずに動く。セーブは Pyxel が決める OS ごとのフォルダに置かれる。

```bash
pip install pyxel==3.0.5
```

```bash
cd sauna_inc && python3 main.py
```

## テスト

pytest と Pyxel が要る。ゲームのルール部分（`sim/`）のテストは Pyxel に触らないが、画面の部品（シェアの画像・研修・思い出・建てる枠など）のテストが Pyxel を読みこむ。画面のない環境では `xvfb-run` の下で動かす。

```bash
SDL_AUDIODRIVER=dummy xvfb-run -a python3 -m pytest tests -q
```

画面のある PC なら、そのまま動かせる。

```bash
python3 -m pytest tests -q
```

何も操作しないまま店を回して、季節ごとの資金・来店・★評価・人気の順位・ムシュランの点を出す（バランス確認用。こちらは Pyxel なしで動く）。

```bash
python3 tools/balance.py 3
```

年数・乱数の種のあとに遊び方を付けると、お金が貯まるたびに決まった順で雇う・広げる・建てる自動プレイになる。ステージは環境変数 `STAGE`（`tokyo` 都心 / `city` 地方都市 / `mountain` 山あい / `pillar` 柱のビル / `beach` 浜小屋。なければ都心）でえらぶ。

| 遊び方 | 中身 |
|---|---|
| `play` | サウナ中心の、ふつうの遊び方 |
| `sento` | お風呂中心の店 |
| `pro` | 方針・ルール・ストーブ・部屋ごとの温度・グッズまで使う上手な遊び方 |
| `mix` | お風呂とサウナを両方そろえる上手な遊び方（地方都市向け） |

```bash
python3 tools/balance.py 5 1 play
```

```bash
STAGE=city python3 tools/balance.py 5 1 mix
```

## iPhone の Safari で確かめる

1. 上のサーバーを動かした PC と iPhone を同じ Wi-Fi につなぐ。
2. iPhone の Safari で `http://<PC の IP アドレス>:8000/probe.html` を開き、横持ちにする。
3. 次を見る。
   - 「TOUCH TO START」が出るまでの秒数
   - 画面上部の fps（30 前後なら合格）
   - タップした位置に十字が出るか、音が鳴るか（消音スイッチはオフに）
   - タップ後にページを再読み込みして「前回の保存」の回数が残っているか
   - 赤い枠が画面の四辺すべてに見えているか

## iOS アプリにする

- Mac なしで TestFlight に配信する: [docs/ios_testflight.md](../docs/ios_testflight.md)（GitHub Actions を使う。`develop` に入ると TestFlight、`main` に入ると App Store 向けのビルドが走る）
- App Store に公開するまでの準備: [docs/ios_release.md](../docs/ios_release.md)
- 手元の Mac でビルドする / Xcode Cloud を使う: [docs/ios_build.md](../docs/ios_build.md)
