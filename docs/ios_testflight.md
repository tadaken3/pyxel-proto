# SAUNA Inc. を TestFlight に配信する（Mac なし）

GitHub Actions の macOS ビルド機でアプリを作り、TestFlight に送る手順。Mac は使わない。
このリポジトリは公開なので、ビルド機の利用は無料。

**署名して送る部分は、まだ一度も成功させていない。** Apple のアカウントが必要で、こちらでは試せないため。ビルド自体は確認用のワークフロー（iOS build check）で通っている。最初の実行で失敗したら、ログを見て直す。

## 全体の流れ

```
① Apple 側の登録（ブラウザで 1 回だけ）
② GitHub に鍵を登録（ブラウザで 1 回だけ）
③ プルリクエストに「testflight」ラベルを付ける → ビルドして TestFlight に届く
④ iPhone の TestFlight アプリで入れて遊ぶ
```

## ① Apple 側の登録

Apple Developer Program（年額 US$99）への登録が済んでいること。

### 1. アプリの識別子を決めて登録する

1. https://developer.apple.com/account/resources/identifiers/list を開く。
2. ＋ を押し、**App IDs** → **App** をえらぶ。
3. **Description** に `SAUNA Inc`、**Bundle ID** は **Explicit** にして、自分の識別子を入れる（例: `com.自分のドメイン.saunainc`）。公開後は変えられない。
4. 機能のチェックは何も付けずに登録する。

### 2. App Store Connect にアプリを作る

1. https://appstoreconnect.apple.com/apps を開く。
2. ＋ → **新規 App**。プラットフォームは **iOS**、名前は `SAUNA Inc.`（ほかの人が使っていたら別の名前に）、言語は日本語、バンドル ID は上で登録したもの、SKU は `saunainc` など好きな文字列。

### 3. API キーを作る

ビルド機が Apple に代わりにログインするための鍵。

1. https://appstoreconnect.apple.com/access/integrations/api を開く（ユーザとアクセス → 統合 → App Store Connect API）。
2. **チームキー** で ＋ を押す。名前は `GitHub Actions`、アクセスは **Admin**（配布用の証明書を自動で作るのに必要）。
3. できたキーの **キー ID** と、ページ上部の **Issuer ID** を控える。
4. **API キーをダウンロード** で `.p8` ファイルを保存する。**ダウンロードは 1 回しかできない。**

### 4. チーム ID を控える

https://developer.apple.com/account の「メンバーシップの詳細」にある **チーム ID**（英数字 10 文字）。

## ② GitHub に登録する

リポジトリの **Settings → Secrets and variables → Actions** を開く。

**Secrets タブ**（New repository secret）に 4 つ:

| 名前 | 入れるもの |
|---|---|
| `ASC_KEY_ID` | キー ID |
| `ASC_ISSUER_ID` | Issuer ID |
| `ASC_KEY_P8` | `.p8` ファイルの中身ぜんぶ（`-----BEGIN PRIVATE KEY-----` の行から `-----END PRIVATE KEY-----` の行まで）。テキストエディタで開いてコピーする |
| `APPLE_TEAM_ID` | チーム ID |

**Variables タブ**（New repository variable）に 1 つ:

| 名前 | 入れるもの |
|---|---|
| `IOS_BUNDLE_ID` | ①-1 で登録した識別子 |

Secrets は登録後に中身を見られない（ログにも `***` と出る）。`.p8` ファイルは、登録したら安全な場所に保管するか消す。**チャットやリポジトリには貼らない。**

## ③ ビルドして送る

プルリクエスト（https://github.com/tadaken3/pyxel-proto/pull/4 ）の右側の **Labels** で `testflight` というラベルを作って付ける。付けた時点でワークフロー **iOS TestFlight** が動く。もう一度送りたいときは、ラベルを外して付け直す。

main に入ったあとは、**Actions → iOS TestFlight → Run workflow** でも動かせる。

10〜20 分ほどで終わる。成功すると、数分〜十数分後に App Store Connect の **TestFlight** タブにビルドが出る（「処理中」のあと使えるようになる）。

ビルド番号は実行のたびに自動で増える。

## ④ iPhone に入れる

1. App Store Connect の **TestFlight** タブ → **内部テスト** でグループを作り、自分（Apple ID）をテスターに加える。
2. iPhone に App Store から **TestFlight** アプリを入れ、同じ Apple ID でサインインする。
3. 届いたビルドを **インストール**。

入れたら、[ios_build.md の「実機で見てほしいこと」](ios_build.md#3-実機で見てほしいこと) の 7 項目を見てほしい。

## 失敗したとき

Actions のログの赤い行を教えてもらえれば、こちらで原因を調べる。よくあるもの:

| ログに出る内容 | 原因と対処 |
|---|---|
| `登録されていません: ...` | ② の Secrets / Variables に入れもれがある |
| `ASC_KEY_P8 は .p8 ファイルの中身…` | `.p8` の中身ではなくファイル名などを入れている |
| `No profiles for '…' were found` / `Cloud signing permission error` | API キーのアクセスが Admin になっていない |
| `No suitable application records were found` / `bundle identifier … not found` | ①-2 のアプリが未作成、または `IOS_BUNDLE_ID` が登録した識別子と違う |
| 署名なしのアーカイブを配布用に署名できない、という趣旨のエラー | アーカイブの段階でも署名する方式に切り替える（こちらでワークフローを直す） |
| `Invalid Pre-Release Train` / `bundle version must be higher` | 同じ版の番号がすでに使われている。もう一度実行すれば番号が進む |

## Xcode Cloud を使う場合

一度だけ画面のある Mac が必要になる。手順は [ios_build.md](ios_build.md)。
