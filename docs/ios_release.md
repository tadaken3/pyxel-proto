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
| バージョン番号 | `ios/App/App.xcodeproj` の `MARKETING_VERSION`（いま 1.0.1） | ビルドに入る |
| ビルドの紐付け | `tools/asc_prepare_release.py`（main に入ると自動） | 自動 |
| 紹介動画 | `tools/make_pv.py`（SNS 用）。App Store のプレビュー動画は `PREVIEW=1` をつけて同じ道具で作る: `store/previews/iphone63.mp4`（iPhone 6.1 / 6.3 インチの枠・1920×886・29 秒・音つき） | App Store Connect の画面で |
| スクリーンショット | `store/screenshots/iphone69/`（6.9 インチ・2868×1320）、`iphone65/`（6.5 インチ・2778×1284）、`iphone63/`（6.3 インチ・2622×1206）、`ipad13/`（2752×2064）。各 7 枚。`tools/make_store_shots.py` で作り直せる | App Store Connect の画面で |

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
App Store のバージョン（いまは 1.0.1）が App Store Connect にあること（main にビルドを入れると作られる）。
TODO のままの URL・著作権は飛ばす。審査の連絡先とメモは送らない（App Store Connect の画面で入れる）。「このバージョンの新機能」は、はじめてのバージョンには入れられないので飛ばす。

`push` と `push --dry-run` は App Store Connect と通信する。pyjwt と cryptography、API キーの環境変数（`ASC_KEY_ID`・`ASC_ISSUER_ID`・`ASC_KEY_P8`）が要る。

**注意**: `push` は、まだ本物の App Store Connect に対して動かしていない。はじめは `--dry-run` で確かめること。

GitHub Actions から動かすとき（鍵は Secrets のものを使う。ワークフローが `main` に入ってから起動できる）:

```bash
gh api -X POST repos/tadaken3/the-sauna/actions/workflows/asc-metadata.yml/dispatches -f ref=main -F 'inputs[dry_run]=true'
```

`dry_run=true`（既定）は送らずに確かめるだけ。ログの「送る予定」を見てから、`false` にして送る。GitHub の画面（Actions →「ストアの文を送る」→ Run workflow）からも起動できる。

## 公開の前に決めること（TODO）

- [x] サポート URL と宣伝用の URL: `https://the-sauna.app`（問い合わせ先がページにあることを確かめる）
- [x] プライバシーポリシーの URL: `https://the-sauna.app/privacy`
- [x] 著作権の表記: `2026 Ken.T`（`store/app.json` の `copyright`）
- [x] 審査の連絡先（名前・電話・メール）: リポジトリには載せない。App Store Connect の「App Review に関する情報」に手で入れる。そのとき、メモ（`store/app.json` の `review.notes`）もいっしょに貼る
- [x] 価格: 300 円の買い切り（App Store Connect の「価格および配信状況」で選ぶ。有料 App の契約と口座・税金の登録が済んでいること）
- [x] 配信する国: 日本だけ（App Store Connect の「価格および配信状況」で、日本だけを選ぶ。`store/app.json` の `territories`）
- [x] 年齢制限: 全年齢（4+）にする。お酒・たばこ・賭けごとの言葉はゲームから外した。質問票はすべて「なし」で答える
- [x] もじりの名前（ライバル店・審査員）: このままで出す
- [x] iPad: 出さない。iPhone だけ（`TARGETED_DEVICE_FAMILY = 1`）。iPad のスクリーンショットは要らない（`store/screenshots/ipad13/` は使わない）。iPad では iPhone 用の表示で動く

## 残っていること

- [ ] スクリーンショットを App Store Connect に入れる（App Store Connect が求める枠に合うフォルダのものを入れる: 6.9 インチは `iphone69/`、6.5 インチは `iphone65/`、6.3 インチは `iphone63/`。枠と大きさが合わないと受けつけられない）。実機の画面と見え方が合っているかを確かめてから
- [ ] App Store Connect の画面で: 年齢制限の質問票、App のプライバシー（「データを収集しない」）、価格および配信状況
- [ ] main にマージ → ビルドがそのときのバージョン（いま 1.0.1）に紐付く → App Store Connect で「審査へ提出」
- [ ] 実機で通しで遊ぶ（都心を 1 年目から 5 年目まで）

## ストアの画像と動画の手引き（Apple）

- 手引き: https://developer.apple.com/app-store/asset-best-practices/ （大きさの決まりは、そこから先の「screenshot specifications」「app preview specifications」）
- 画像と動画を作り直すときに確かめること（手引きから、このアプリに関わるもの）
  - 値段・割引・URL・著作権の印を入れない。ほかのストアや端末の名前・ロゴを入れない
  - 取っていない賞を書かない。Apple の表彰（Editor's Choice など）を入れない。ゲームの中の「ムシュラン」は、ゲームの画面として写るだけにする
  - 字は短く、絵を説明するのではなく引き立てる。小さく出ても読める大きさにする。大事なものは真ん中に
  - スクリーンショットは 10 枚まで。検索の結果には、向きによって 3 枚まで出る。いちばん見せたいものを先頭に
  - プレビュー動画は 3 本まで。本物の画面を使う。はじめの数秒で見せ場を出す。短すぎるカットと速すぎる動きを避ける
  - 動画はくり返し再生される（つなぎ目が目立たないように）。音は消えた状態で始まるので、音がなくても伝わるようにする。音は短い曲のくり返しがよい
  - 動画の「ポスターフレーム」（再生の前に出る 1 コマ）は、App Store Connect でえらぶ。それだけで店の様子が分かるコマにする
- `tools/make_pv.py` のプレビュー動画は、これに合わせてある（お店の場面から始める・早回しは 1.7 倍まで・1 場面 1.6 秒以上・最後はタイトル）
- 別版（差し替えて反応を比べる候補）: `tools/pv3/make.py` で作る。mp4 は大きい（20～75 MB）のでリポジトリに入れていない
  - プレビュー動画: `preview`（本物の画面・29.5 秒）、`preview-pv`（PV 第 3 弾の流用・29.4 秒）
  - 検索結果用の動画: `search`（12 秒のループ）、`search-pv`（PV の流用・29.8 秒のループ）。画像は `search-image`。検索結果用は動画も入れられる（5～30 秒・音は出ない）
  - `preview-pv` は、カメラの寄り引きやゲームにない演出が入る。「アプリの中の本物の画面だけを使う」という手引きから外れ、審査で止まるかもしれない
- 新しい種類の画像（クリエイティブアセット。iOS 27 から出る。なくても、スクリーンショットとプレビュー動画が代わりに出る）
  - 商品ページのヘッダー: `store/creative/header.png`（3840×1646・21:9。セーフエリアは真ん中の 1646×661）
  - 検索結果用: `store/creative/search.png`（3840×2560・3:2。セーフエリアは真ん中の 2168×1030）
  - どちらも、にぎわうお店の絵だけ（UI も字もなし）。真ん中にサウナ室と水風呂が来る。作り直しは `tools/make_store_shots.py art`
  - ロゴを入れた版: `header_logo.png`・`search_logo.png`（タイトル画面と同じ点のロゴと「サウナ経営シミュレーション」を、セーフエリアの上に札で置く。お店はそのぶん下へずらしてある）。どちらの版を入れるかは、App Store Connect のプレビューで見て決める
  - 入れる場所: App Store Connect のバージョンのページ →「ヘッダーと検索結果」。入れたあと、プレビューで端末ごとの切れ方を見る
  - 大きさとセーフエリアの数字は、Apple の仕様ページ（creative assets specifications）を要約で読んだもの。App Store Connect の表示と照らすこと

## リリースのタグと GitHub のリリース

- `main` のビルドを App Store Connect に送れたら、ワークフロー（`ios-testflight.yml` の `release`）が、その版のタグと GitHub のリリースを作る
- タグは `v1.0.0` の形。版は Xcode のプロジェクトの `MARKETING_VERSION`（`1.0` なら `v1.0.0`）
- リリースノートは `store/metadata/ja/release_notes.txt`（ストアの「このバージョンの新機能」と同じ文）に、ビルド番号とコミットを足したもの。版を上げるときは、マージの前にこのファイルを書き直す
- 同じ版をもう一度 `main` に入れたとき（審査の前の直し）は、タグをそのコミットへ動かし、リリースの文も書き直す。タグはいつも「その版で最後に送ったビルド」を指す
- `develop` や手動の配信では作らない

## 審査で聞かれそうなこと

- ログイン・課金・広告はない。オフラインで動く
- 写真への保存の許可（`NSPhotoLibraryAddUsageDescription`）は、シェアの画像を保存するときだけ
- 追加ステージの課金のしくみ（`window.saunaStore`）は土台だけで、商品はまだない（`sim/location.py` の `PACKS` が空）

## スクリーンショットの作り方

```bash
SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_store_shots.py iphone
```

```bash
SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/make_store_shots.py ipad
```

ゲームを自動で動かして、7 つの場面（にぎわう店・建てる（屋外の列に露天風呂）・こだわり・珍客・山あいの冬・ムシュランの発表・年間レポート）を撮り、図面の紙の上に字幕といっしょに置く。ゲームの画面は整数倍（iPhone 4 倍・iPad 5 倍）。場面と字幕はスクリプトの中。数字（資金・点・順位）は、その場で実際に遊ばせた結果。
