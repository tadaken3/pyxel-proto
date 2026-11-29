#!/usr/bin/env bash
# Pyxel Web の実行環境一式を sauna_inc/vendor/ に取得し、通信なしで起動できるように書き換える。
# 取得物は git に入れない（.gitignore 済み）。iOS アプリにはこの vendor/ ごと同梱する。
# 必要なもの: curl、Node.js（npm）。
set -euo pipefail

PYXEL_VERSION=3.0.5
PYODIDE_VERSION=314.0.8
BASE="https://raw.githubusercontent.com/kitao/pyxel/v${PYXEL_VERSION}/wasm"
DEST="$(cd "$(dirname "$0")/.." && pwd)/sauna_inc/vendor"

rm -rf "$DEST"
mkdir -p "$DEST/images" "$DEST/pyodide/v${PYODIDE_VERSION}"
cd "$DEST"

curl -fsS -O "$BASE/pyxel.js"
WHEEL=$(grep -o 'pyxel-[^"]*\.whl' pyxel.js | head -1)
for f in pyxel.css import_hook.py "$WHEEL" \
  images/pyxel_logo_76x32.png images/touch_to_start_114x14.png \
  images/click_to_start_114x14.png images/gamepad_cross_98x98.png \
  images/gamepad_button_98x98.png images/gamepad_menu_92x26.png \
  images/pyxel_icon_64x64.ico; do
  curl -fsS -o "$f" "$BASE/$f"
done

# Pyodide 本体は npm パッケージから取り出す（pyxel.js が指す版と同じもの）。
grep -q "PYODIDE_VERSION = \"${PYODIDE_VERSION}\"" pyxel.js \
  || { echo "pyxel.js が想定と違う Pyodide を指しています" >&2; exit 1; }
TMP=$(mktemp -d)
(cd "$TMP" && npm pack --silent "pyodide@${PYODIDE_VERSION}" >/dev/null && tar xzf pyodide-*.tgz)
for f in pyodide.js pyodide.mjs pyodide.asm.mjs pyodide.asm.wasm python_stdlib.zip pyodide-lock.json; do
  cp "$TMP/package/$f" "pyodide/v${PYODIDE_VERSION}/"
done
rm -rf "$TMP"

# 外部サーバーの読み込み先を、同梱したファイルに向け直す。
node - <<'JS'
const fs = require("fs");
let s = fs.readFileSync("pyxel.js", "utf8");
const swap = (pattern, replacement) => {
  if (!pattern.test(s)) { console.error("pyxel.js の書き換え箇所が見つかりません: " + pattern); process.exit(1); }
  s = s.replace(pattern, replacement);
};
swap(/const PYODIDE_URL = `[^`]*`;/,
  "const PYODIDE_URL = new URL(`pyodide/v${PYODIDE_VERSION}/pyodide.js`, document.currentScript.src).href;");
swap(/const PYODIDE_PACKAGE_URL = `[^`]*`;/,
  "const PYODIDE_PACKAGE_URL = new URL(`pyodide/v${PYODIDE_VERSION}/`, document.currentScript.src).href;");
fs.writeFileSync("pyxel.js", s);
JS

echo "OK: $DEST"
du -sh "$DEST"
