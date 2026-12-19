# THE SAUNA を TestFlight に配信する（Mac なし。旧タイトル SAUNA Inc.）

GitHub Actions の macOS ビルド機でアプリを作り、TestFlight に送る手順。Mac は使わない。
このリポジトリは公開なので、ビルド機の利用は無料。

署名には、**自分で作って持つ配布用の証明書**を使う。App Store Connect の API キーは送信にだけ使うので、強い権限（Admin）は要らない。

この手順で、ビルド番号 4 を App Store Connect に送れることを確認し（2026-11-30）、そのあとも `develop` に変更が入るたびに送れている（2026-12-04 のビルド番号 26 まで）。`main` での App Store のバージョンへの紐付けは、まだ一度も動かしていない。アプリが iPhone の実機でどう動くかは、TestFlight で入れて確かめる。

## 全体の流れ

```
① Apple 側の登録（済み）
② 配布用の証明書とプロファイルを作る（1 年に 1 回）
③ GitHub の Secrets に登録する
④ develop に変更が入る → 自動でビルドして TestFlight に届く
   main に変更が入る    → 自動でビルドして、App Store のバージョンに紐付ける（審査への提出は手で）
   マージ前に試したいときは、プルリクエストに「testflight」ラベルを付けるか、手動で実行する
⑤ iPhone の TestFlight アプリで入れて遊ぶ
```

## ブランチの運用

| ブランチ | 役割 | 変更が入ると |
|---|---|---|
| 作業ブランチ | 1 つの作業ごとに切る | プルリクエストで iOS のビルド確認（`ios-build.yml`。`ios/`・`sauna_inc/`・`tools/` などを変えたプルリクエストだけ。シミュレータのスクリーンショットは、手動実行で screenshots にチェックを入れたときか、`ios-screenshot` ラベルを付けたときだけ。このラベルはまだリポジトリに作っていないので、使うなら先に作る） |
| `develop` | 開発版。作業ブランチのプルリクエストはここに入れる | ビルドを送り、**TestFlight** に届く |
| `main` | 出す版。`develop` から、出すと決めたときにプルリクエストで入れる | ビルドを送り、**App Store のバージョンに紐付ける**（`tools/asc_prepare_release.py`） |

- どちらも同じワークフロー（`ios-testflight.yml`）で動く。ビルド番号はワークフローの通し番号なので、develop と main で重ならない。**ファイル名を変えると番号が 1 に戻るので変えない。**
- App Store に出す版の番号（1.0 など）は `ios/App/App.xcodeproj` の `MARKETING_VERSION`。審査を通った版と同じ番号のまま main に入れると、紐付けで止まる。**次の版を出す前に番号を上げる。**
- main での紐付けは、ビルドの処理（10〜30 分）が終わるのを最大 40 分待つ。審査への提出（スクリーンショット・説明文・「審査へ提出」）は App Store Connect で手で行う。
- ゲームやアプリに関わるファイル（`sauna_inc/`・`ios/` など）が変わらないマージでは動かない。
- `testflight-` で始まるタグをプッシュしても動く。
- **main 以外のビルドは開発用**（`SAUNA_DEV=1` で `tools/build_web.sh` が `build_info.DEV = True` にする）。開発用のビルドでは、研修を終えていても、都心で新しく店を開くたびに研修を受けるか聞く。また、ステージ選びではどのステージも最初から選べる（受賞の記録は書きかえない。追加パックのステージは別）。どちらも main（App Store）のビルドでは起きない。手元の PC では `SAUNA_DEV=1` を付けて起動する。
- ワークフローの名前は「iOS 配信（TestFlight / App Store）」。ただし GitHub の Actions の一覧に出る名前は既定のブランチ（`main`）のファイルで決まるので、`develop` を `main` に入れるまでは古い名前「iOS TestFlight」で出る。

## ① Apple 側の登録（済み）

- 識別子 `tadaken3.saunainc` の登録
- App Store Connect のアプリ作成
- App Store Connect の API キー（チームキー）。アクセスは **App Manager** か **Developer** で足りる
- GitHub の Secrets: `ASC_KEY_ID` / `ASC_ISSUER_ID` / `ASC_KEY_P8` / `APPLE_TEAM_ID`

## ② 配布用の証明書とプロファイルを作る

bash と openssl が動くパソコンで行う（Mac / Linux のターミナル、Windows なら Git Bash）。手元になければ、GitHub の Codespaces でもできる（このリポジトリのページで Code → Codespaces → Create codespace。終わったら Codespace は削除する）。

秘密鍵は、この作業をしたパソコン（または Codespace）の `signing/` フォルダにだけ作られる。`signing/` はリポジトリに入らない設定にしてある。

### 1. 申請ファイルを作る

リポジトリのフォルダで実行する。

```bash
./tools/ios_signing.sh csr
```

`signing/dist.csr` ができる。

### 2. 証明書を発行してもらう

1. https://developer.apple.com/account/resources/certificates/add を開く。
2. **Apple Distribution** をえらんで Continue（**iOS Distribution** でもよい）。
3. **Choose File** で `signing/dist.csr` をえらんで Continue。
4. **Download** で `distribution.cer` を保存する。

### 3. プロファイルを作る

1. https://developer.apple.com/account/resources/profiles/add を開く。
2. Distribution の **App Store Connect** をえらんで Continue。
3. App ID に `tadaken3.saunainc` をえらんで Continue。
4. いま作った証明書（今日作ったもの）にチェックして Continue。
5. Provisioning Profile Name に `SAUNA Inc App Store` と入れて Generate（名前は何でもよい。いま使っているものがこの名前）。
6. **Download** で `.mobileprovision` ファイルを保存する。

### 4. Secrets に入れる値を作る

ダウンロードした 2 つのファイルを指定して実行する（Codespaces なら、先に 2 つのファイルを左のファイル一覧にドラッグして入れる）。

```bash
./tools/ios_signing.sh pack distribution.cer SAUNA_Inc_App_Store.mobileprovision
```

`signing/` に 3 つのテキストファイルができる。

## ③ GitHub の Secrets に登録する

リポジトリの **Settings → Secrets and variables → Actions → Secrets タブ** で、New repository secret から 3 つ追加する。それぞれ、ファイルの中身をそのまま貼る。

| Secret の名前 | 貼るファイル |
|---|---|
| `IOS_DIST_P12_BASE64` | `signing/IOS_DIST_P12_BASE64.txt` |
| `IOS_DIST_P12_PASSWORD` | `signing/IOS_DIST_P12_PASSWORD.txt` |
| `IOS_PROFILE_BASE64` | `signing/IOS_PROFILE_BASE64.txt` |

登録したら、`signing/` は安全な場所に保管するか消す。Codespace を使った場合は Codespace ごと削除する。**これらの中身を、チャットやリポジトリに貼らない。**

証明書の有効期間は 1 年。切れたら ② からやり直して、3 つの Secret を入れ替える。`signing/` を消していても作り直せる。

## ④ ビルドして送る

ふだんは `develop` にマージすれば自動で送られる。

**マージの前に送る（ラベル）**: 送りたいプルリクエストの右側の **Labels** で `testflight` を付ける。付けた時点でワークフロー「iOS 配信（TestFlight / App Store）」が動く。もう一度送りたいときは、ラベルを外して付け直す。

**develop にマージせずに TestFlight に送る（手動）**: Actions →「iOS 配信（TestFlight / App Store）」→ **Run workflow** →「Use workflow from」で送りたいブランチ（作業ブランチでもよい）をえらんで実行する。実行の一覧には「iOS 配信（手動） ブランチ名」と出る。ビルド番号は通し番号なので、develop の配信とぶつからない。App Store のバージョンへの紐付けは main のときだけ。

10〜20 分ほどで終わる。成功すると、数分〜十数分後に App Store Connect の **TestFlight** タブにビルドが出る（「処理中」のあと使えるようになる）。ビルド番号は実行のたびに自動で増える。

## ⑤ iPhone に入れる

1. App Store Connect の **TestFlight** タブ → **内部テスト** でグループを作り、自分（Apple ID）をテスターに加える。
2. iPhone に App Store から **TestFlight** アプリを入れ、同じ Apple ID でサインインする。
3. 届いたビルドを **インストール**。

入れたら、[ios_build.md の「実機で見てほしいこと」](ios_build.md#3-実機で見てほしいこと) の 7 項目を見てほしい。

## 失敗したとき

Actions のログの赤い行を教えてもらえれば、こちらで原因を調べる。

| ログに出る内容 | 原因と対処 |
|---|---|
| `登録されていません: ...` | Secrets に入れもれがある。出る名前はワークフローの中の名前（`TEAM_ID`・`P12_BASE64` など）で、Secret の名前（`APPLE_TEAM_ID`・`IOS_DIST_P12_BASE64` など）とは少し違う |
| `API キーが通りません（401）` | `ASC_KEY_ID`・`ASC_ISSUER_ID`・`ASC_KEY_P8` の組み合わせが違う |
| `識別子の登録: なし` / `アプリの登録: なし` | ① の登録がない |
| `証明書を読めません` | `IOS_DIST_P12_BASE64` か `IOS_DIST_P12_PASSWORD` の貼り間違い。`tools/ios_signing.sh pack` をやり直して入れ替える |
| `このプロファイルは tadaken3.saunainc 用ではありません` | ②-3 で別の App ID をえらんでいる |
| `端末を指定する種類のプロファイルです` | ②-3 で Ad Hoc や Development をえらんでいる。App Store Connect で作り直す |
| `No signing certificate ... found` / `doesn't include signing certificate` | プロファイルを作るときにえらんだ証明書と、Secrets に入れた証明書が違う。②-3 からやり直す |
| `Invalid Pre-Release Train` / `bundle version must be higher` | 同じ番号がすでに使われている。番号は実行ごとの通し番号なので、**新しく実行する**（ラベルの付け直しや手動実行。「Re-run」では番号が変わらないはず。未確認） |

## 参考: ほかのやり方

- **Apple に証明書を持たせる方式（クラウド署名）**: 証明書を自分で作らなくてよいが、API キーに Admin の権限が毎回必要になる。強い鍵を公開リポジトリの Secrets に置くことになるので、採用しなかった。
- **Xcode Cloud**: Apple のビルド機が Apple の中で署名するので、鍵も証明書も自分で用意しなくてよい。ただし最初の設定に画面のある Mac が要る。手順は [ios_build.md](ios_build.md)。
