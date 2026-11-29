#!/usr/bin/env bash
# アプリに同梱する Web 一式を dist/ に組み立てる（ゲーム本体 + Pyxel Web の実行環境）。
# iOS アプリは、この dist/ を Capacitor が取り込んだもの。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/sauna_inc"
DIST="$ROOT/dist"

[ -f "$SRC/vendor/pyxel.js" ] || "$ROOT/tools/fetch_pyxel_web.sh"

rm -rf "$DIST"
mkdir -p "$DIST"
cd "$SRC"
# ゲームに必要なものだけ写す（検証用アプリ・説明書・キャッシュは入れない）
for item in index.html main.py app.py audio.py const.py device.py text_ja.py sim view assets vendor; do
  cp -R "$item" "$DIST/"
done
find "$DIST" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$DIST" -name '.DS_Store' -delete

echo "OK: $DIST"
du -sh "$DIST"
