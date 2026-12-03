# THE SAUNA を App Store に公開するまで

ビルドを送るところ（TestFlight）は `docs/ios_testflight.md`。ここは、そのあと **ストアに出す** までの準備。

## ファイルの置き場所

| 何 | どこ | 送り方 |
|---|---|---|
| ストアの文（名前・サブタイトル・説明・キーワード・宣伝文・新機能・URL） | `store/metadata/ja/*.txt` | `tools/asc_metadata.py push` |
| カテゴリ・著作権・審査の連絡先とメモ | `store/app.json` | 同上 |
| 年齢制限の答え・プライバシーの答え・価格 | `store/app.json`（覚え書き） | App Store Connect の画面で手入力 |
| プライバシーポリシーの文 | `docs/privacy_policy.md`（下書き） | 公開の URL に置き、URL を `privacy_url.txt` に |
| プライバシーの申告（アプリに同梱） | `ios/App/App/PrivacyInfo.xcprivacy` | ビルドに入る |
| 暗号化の申告（輸出の手続きを省く） | `ios/App/App/Info.plist` の `ITSAppUsesNonExemptEncryption = false` | ビルドに入る |
| アイコン・起動画面 | `tools/make_ios_art.py` → `ios/App/App/Assets.xcassets` | ビルドに入る |
| バージョン番号 | `ios/App/App.xcodeproj` の `MARKETING_VERSION`（いま 1.0） | ビルドに入る |
| ビルドの紐付け | `tools/asc_prepare_release.py`（main に入ると自動） | 自動 |
| 紹介動画 | `tools/make_pv.py`（SNS 用。App Store のプレビュー動画は別の形） | 手で |
| スクリーンショット | まだない（下の「残っていること」） | App Store Connect の画面で |

## 文をたしかめる・送る

```bash
python3 tools/asc_metadata.py check
```

文字数の上限（名前 30・サブタイトル 30・キーワード 100・宣伝文 170・説明 4000）と、まだ決めていない所（TODO）を出す。通信しない。テストでも同じ確認をしている。

```bash
python3 tools/asc_metadata.py push --dry-run
```

App Store Connect から今の状態を読んで、送る内容を見せるだけ。

```bash
python3 tools/asc_metadata.py push
```

送る。環境変数 `ASC_KEY_ID` / `ASC_ISSUER_ID` / `ASC_KEY_P8` が要る（GitHub の Secrets と同じ値）。
App Store のバージョン（1.0）が App Store Connect にあること（main にビルドを入れると作られる）。
TODO のままの URL・著作権・連絡先は飛ばす。「このバージョンの新機能」は、はじめてのバージョンには入れられないので飛ばす。

**注意**: `push` は、まだ本物の App Store Connect に対して動かしていない。はじめは `--dry-run` で確かめること。

## 公開の前に決めること（TODO）

- [ ] サポート URL（`store/metadata/ja/support_url.txt`）。問い合わせ先のわかるページ
- [ ] プライバシーポリシーの URL（`privacy_url.txt`）。`docs/privacy_policy.md` をどこかに公開する
- [ ] 著作権の表記（`store/app.json` の `copyright`。例: `2026 名前`）
- [ ] 審査の連絡先（`store/app.json` の `review`。名前・電話・メール。公開されない）
- [ ] 価格（無料か有料か）と、配信する国
- [ ] 年齢制限: 審査員の講評に「ビールがうまい」がある。お酒への言及を「まれ／軽度」と答えると対象年齢が上がる。4+ にしたいなら文を変える
- [ ] もじりの名前（ライバル店・審査員）のままでよいか
- [ ] iPad でも出すか。いまは iPhone と iPad の両方（`TARGETED_DEVICE_FAMILY = "1,2"`）。両方なら iPad のスクリーンショットも要る。iPhone だけにするなら `1` に

## 残っていること

- [ ] スクリーンショット。iPhone 6.9 インチ（横 2868×1320 か 2796×1290）が必須。iPad も出すなら 13 インチ（横 2752×2064）も
- [ ] App Store Connect の画面で: 年齢制限の質問票、App のプライバシー（「データを収集しない」）、価格および配信状況
- [ ] main にマージ → ビルドがバージョン 1.0 に紐付く → App Store Connect で「審査へ提出」
- [ ] 実機で通しで遊ぶ（都心を 1 年目から 5 年目まで）

## 審査で聞かれそうなこと

- ログイン・課金・広告はない。オフラインで動く
- 写真への保存の許可（`NSPhotoLibraryAddUsageDescription`）は、シェアの画像を保存するときだけ
- 追加ステージの課金のしくみ（`window.saunaStore`）は土台だけで、商品はまだない（`sim/location.py` の `PACKS` が空）
