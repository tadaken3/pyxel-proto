# THE SAUNA を iOS アプリとしてビルドする（旧タイトル SAUNA Inc.）

Mac にクローンしてから、Xcode でビルドし、App Store Connect につなぎ、Xcode Cloud でビルドできる状態にするまでの手順。

**Mac を使わずに TestFlight へ配信する手順は [ios_testflight.md](ios_testflight.md)。** こちらは、手元に Mac があって Xcode で動かしたい場合と、Xcode Cloud を使いたい場合の手順。

Xcode でのビルドは、GitHub Actions の macOS ビルド機（ワークフロー iOS build check。`ios/`・`sauna_inc/`・`tools/` などを変えたプルリクエストで動く）で通ることを確認している。手元の Mac での操作と Xcode Cloud の設定は、まだ試していない。

## 仕組み

```
sauna_inc/（ゲーム本体）＋ Pyxel Web の実行環境
        │  npm run ios:prepare
        ▼
dist/ → ios/App/App/public/ に取り込み（Capacitor）
        │  Xcode / Xcode Cloud
        ▼
iOS アプリ（アプリ内ブラウザで Pyxel が動く）
```

`dist/` と `ios/App/App/public/` はリポジトリに入れていない。ビルドの前に毎回 `npm run ios:prepare` で作る。Xcode Cloud では `ios/App/ci_scripts/ci_post_clone.sh` が同じことを自動で行う。

## 必要なもの

- Mac と Xcode（Capacitor 8 は Xcode 26 以上が必要）
- Node.js 22 以上
- Apple Developer Program の登録（実機で動かす・TestFlight・Xcode Cloud に必要。シミュレータだけなら不要）

Node.js が入っていなければ、Homebrew で入れる。

```bash
brew install node
```

## 1. クローンして、アプリの中身を用意する

```bash
git clone https://github.com/tadaken3/pyxel-proto.git
```

```bash
cd pyxel-proto
```

```bash
npm ci
```

```bash
npm run ios:prepare
```

最後のコマンドは、Pyxel Web の実行環境を取得し（約 19MB、初回だけ）、ゲームと一緒に `dist/` にまとめ、iOS プロジェクトに取り込む。ゲームのコードを変えたら、もう一度これを実行する。

## 2. Xcode で開いてビルドする

```bash
npm run ios:open
```

Xcode が開いたら:

1. 左の一覧でいちばん上の **App** をえらび、**TARGETS > App > Signing & Capabilities** を開く。
2. **Team** に自分の Apple ID（開発者チーム）をえらぶ。Bundle Identifier は `tadaken3.saunainc` が入っている。
3. 上のバーで実行先（シミュレータか、つないだ iPhone）をえらび、▶ を押す。

起動すると Pyxel のロゴと「TOUCH TO START」が出て、タップするとタイトル画面になる。

### 最初のビルドのあとにやること

Xcode が依存パッケージを解決すると、次のファイルができる。**Xcode Cloud はこのファイルがないとビルドに失敗する**ので、コミットする（いまのリポジトリには、まだ入っていない）。

```bash
git add ios/App/App.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved
```

Team をえらぶと `ios/App/App.xcodeproj/project.pbxproj` も変わるので、一緒にコミットしてプッシュする。

## 3. 実機で見てほしいこと

設計書 7-2 で「実測が必要」としていた項目。結果を教えてもらえれば、こちらで直す。

| 見ること | 目安 |
|---|---|
| アイコンをタップしてから「TOUCH TO START」までの秒数 | 数秒 |
| 客が増えたときの動きのなめらかさ（×4 でも） | カクつかない |
| 音が鳴るか。消音スイッチで消えるか | — |
| ほかのアプリに切り替えて戻ると「タップでつづける」が出て、タップで音が戻るか | — |
| アプリを終了して開き直すと「つづきから」で続きから遊べるか | — |
| 画面の四隅やノッチで、ボタンや文字が欠けていないか | — |
| 下端の［経営］などのボタンが、ホームバーにじゃまされず押せるか | — |

## 4. App Store Connect につなぎ、Xcode Cloud を設定する

1. Xcode のメニューで **Product > Xcode Cloud > Create Workflow...** をえらぶ。
2. 対象に **App** をえらんで進む。
3. ワークフローの内容を確認する。最初は既定（ブランチに変更があったら Archive）のままでよい。TestFlight に配るには、**Archive** の配布先を **TestFlight (Internal Testing Only)** などにする。
4. **Grant Access** で、GitHub のこのリポジトリへのアクセスを Xcode Cloud に許可する。
5. アプリが App Store Connect に未登録なら、ここで登録をうながされる。アプリ名・Bundle ID・SKU を入れて作る。
6. **Start Build** で最初のビルドを始める。

2 回目以降は、ブランチにプッシュするだけでビルドが走る。結果は Xcode の左のレポート一覧か、App Store Connect の Xcode Cloud タブで見られる。

### Xcode Cloud で失敗したら

| 症状 | 原因と対処 |
|---|---|
| `ci_post_clone.sh` が permission denied | 実行権限が落ちている。`git update-index --chmod=+x ios/App/ci_scripts/ci_post_clone.sh` を実行してコミット |
| `ci_post_clone.sh` の中で curl や npm が失敗する | Pyxel Web の取得先（raw.githubusercontent.com と npm）に届いていない。その場合は実行環境をリポジトリに入れる形に変えるので、ログを教えてほしい |
| パッケージの解決で失敗する（Package.resolved がない、など） | 手順 2 の「最初のビルドのあとにやること」のコミットが入っているか確認 |
| 署名で失敗する | Xcode の Signing & Capabilities で Team が入っているか、Bundle Identifier が App Store Connect のアプリと同じか確認 |

## いまのアプリに入っていないもの

- **振動（ハプティクス）**。
- **ホームバーを隠す設定**。下端のボタンが押しにくい場合に必要になる。Xcode でクラスを 1 つ足す作業なので、実機での押しやすさを見てから入れる。

App Store に出すための情報（説明文、スクリーンショット、年齢区分とプライバシーの答え）は `store/` に、プライバシーの申告ファイルは `ios/App/App/PrivacyInfo.xcprivacy` にある。公開までの手順は [ios_release.md](ios_release.md)。

アプリ独自の Swift は `ios/App/App/` にある（評価のお願いを出す `ReviewPlugin.swift` など）。

## アイコンと起動画面を変える

絵は `tools/make_ios_art.py` が描いている。変えたら次を実行する（Pillow が必要）。

```bash
python3 tools/make_ios_art.py
```

アプリに入れる前に絵だけ見たいときは `--preview`（使い方はファイルの先頭）。
