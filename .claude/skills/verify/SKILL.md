---
name: verify
description: THE SAUNA を本当に動かして確かめる。ルールや画面を変えたあと、「終わった」と言う前、PR を出す前に使う。チェック一式・バランスの 5 年計測・ステージの画面のスクリーンショットまで。
---

# 動かして確かめる

テストが通るだけでは、店が回るか・画面が崩れていないかは分からない。次の順で確かめ、結果（数字と画像）を報告や PR にそのまま貼る。

## 1. チェック一式（13 秒ほど）

```bash
bash scripts/check.sh
```

テスト・固定セーブの読み込み・ストアの文・ネタの秘密を見る。Stop フックも CI もこれを走らせるので、ここが通らないと終われない。
落ちたら、テストや固定セーブ（`tests/saves/`）を書き換えて通さない。コードの側を直す。直せない理由があれば、そう言って止まる。

## 2. バランス（数字を変えたとき・ステージを足したとき。4 コアで 90 秒ほど）

```bash
git worktree add /tmp/base origin/develop && (cd /tmp/base && python3 tools/balance.py matrix 5 3 /tmp/before.json)   # 変える前（向き先のブランチ）
python3 tools/balance.py matrix 5 3 /tmp/after.json
python3 tools/balance.py compare /tmp/before.json /tmp/after.json
git worktree remove /tmp/base
```

作業中の変更を stash で隠して測らない（戻し忘れると作業が消える）。

見るところ: 既存のステージの点と利益が意図せず動いていないか、利益がマイナスの組がないか。
balance.py は破産（`Game.bankrupt`）を数えていない。破産しないことは受け入れテストの側で確かめる。
1 つのステージだけなら `STAGE=city python3 tools/balance.py 5 1 play` が速い。

## 3. 画面（見た目を変えたとき・ステージを足したとき。1 枚 2 秒ほど）

```bash
SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/shot_stage.py ステージ 3 shots/ステージ_3.png
```

撮った PNG を自分で開いて見る（Read で画像として読める）。部屋が柱や壁にめり込んでいないか、客が通れない所を歩いていないか、字が空白になっていないか。
`shots/` は Git に入れない。PR には画像を貼るか、何を見たかを書く。

## 確かめられないもの

音・ピンチの手ざわり・iOS の評価ダイアログ・実機の端末の幅は、ここでは確かめられない。確かめていないと正直に書く。
