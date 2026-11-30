#!/bin/sh
# Xcode Cloud が、リポジトリを取得した直後・ビルドの前に実行する。
# アプリに同梱する Web 一式（ゲーム本体 + Pyxel Web の実行環境）を用意し、Capacitor に取り込ませる。
set -e

export HOMEBREW_NO_AUTO_UPDATE=1
export HOMEBREW_NO_INSTALL_CLEANUP=1
brew install node

cd "$CI_PRIMARY_REPOSITORY_PATH"
npm ci
npm run ios:prepare
