# THE SAUNA

設計は [docs/sauna_inc_design.md](../docs/sauna_inc_design.md)。

タイトル画面から始まり、立地（都心・地方都市・山あい）をえらんで店をひらき、5 年以内にサウナの名店ガイド「ムシュラン」に選ばれることをめざす。PC とブラウザで最初から最後まで遊べる。iOS アプリは GitHub Actions でビルドして TestFlight に配信している。

## 遊び方

| やりたいこと | 操作 |
|---|---|
| 建てる・広げる・とりこわす・飾る | 下の［建てる］（建築モード）。一覧を横に送り、置く場所へドラッグする |
| 内装・外観・こだわりを変える | 設備をタップ |
| 設定・損益・スタッフ・銀行 | 下の［経営］ |
| 宣伝 | 下の［宣伝］ |
| 2 階の増築と切り替え | 下の［+2F］→ 建てたあとは［1F］［2F］ |
| 店の中を見て回る | 1 本指でずらす、2 本指でつまんで拡大・縮小 |
| 客の様子を見る | 客をタップ |
| 時間の速さ | 右下のボタン（×1 → ×2 → ×4 → 停止）。メニューを開いている間は止まる |
| 実績・撮影・音のオンオフ・タイトルにもどる | ［経営］→［その他］ |

遊んでいる間は 10 秒ごとと月末に、自動でセーブされる。

## 準備（最初に 1 回）

Pyxel Web の実行環境を `vendor/` に取得する。通信なしで起動できるように読み込み先も書き換える。Node.js（npm）と curl が必要。

```bash
./tools/fetch_pyxel_web.sh
```

## ブラウザで動かす

```bash
cd sauna_inc && python3 -m http.server 8000
```

PC では http://localhost:8000/ を開く。M0 の検証用アプリは http://localhost:8000/probe.html 。

## テスト

ゲームのルール部分（`sim/`）は Pyxel なしでテストできる。

```bash
python3 -m pytest tests
```

何も操作しないまま店を回して、季節ごとの資金・来店・★評価を出す（バランス確認用）。

```bash
python3 tools/balance.py 3
```

年数・乱数の種のあとに遊び方（`play` / `sento`）を付けると、お金が貯まるたびに決まった順で雇う・増設する・建てる自動プレイになる。

```bash
python3 tools/balance.py 5 1 play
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

- Mac なしで TestFlight に配信する: [docs/ios_testflight.md](../docs/ios_testflight.md)（GitHub Actions を使う）
- 手元の Mac でビルドする / Xcode Cloud を使う: [docs/ios_build.md](../docs/ios_build.md)
