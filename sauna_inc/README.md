# SAUNA Inc.

設計は [docs/sauna_inc_design.md](../docs/sauna_inc_design.md)。

現在は M1（土台）まで。施設の画面・HUD・操作バーが出て、区画のタップ、時間の速さの切り替え、季節の進行、月末の自動セーブが動く。客はまだ来ない（M2）。

## 準備（最初に 1 回）

Pyxel Web の実行環境を `vendor/` に取得する。通信なしで起動できるように読み込み先も書き換える。Node.js（npm）と Python 3 が必要。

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

## iPhone の Safari で確かめる

1. 上のサーバーを動かした PC と iPhone を同じ Wi-Fi につなぐ。
2. iPhone の Safari で `http://<PC の IP アドレス>:8000/probe.html` を開き、横持ちにする。
3. 次を見る。
   - 「TOUCH TO START」が出るまでの秒数
   - 画面上部の fps（30 前後なら合格）
   - タップした位置に十字が出るか、音が鳴るか（消音スイッチはオフに）
   - タップ後にページを再読み込みして「前回の保存」の回数が残っているか
   - 赤い枠が画面の四辺すべてに見えているか

## iOS アプリに包む（Mac と Xcode が必要・未検証）

この手順はまだ実際に試していない。Capacitor の標準的な手順をそのまま書いたもの。

```bash
npm init -y
```

```bash
npm install @capacitor/core @capacitor/cli @capacitor/ios
```

```bash
npx cap init "SAUNA Inc." com.example.saunainc --web-dir sauna_inc
```

```bash
npx cap add ios
```

```bash
npx cap open ios
```

Xcode が開いたら、署名（Signing & Capabilities）に自分の Apple ID を設定し、iPhone をつないで実行する。
`com.example.saunainc` は仮の ID なので、公開前に自分のものに変える。
