#!/bin/bash
# まとめてチェックする。どれかが落ちたら 0 以外で終わる。
# Ubuntu の新しいクローンで動くように、足りないものは自分で入れる（画面は xvfb の仮の画面を使う）。
# Stop フック（.claude/hooks/on-stop.sh）と CI（.github/workflows/check.yml）の両方から呼ばれるので、速さを保つ。
# 5 年ぶんのバランス計測のような重いものはここに入れず、CI の別ジョブで回す。
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
export SDL_AUDIODRIVER=dummy PYTHONDONTWRITEBYTECODE=1

fail=0
step() { echo; echo "== $1"; }

step "依存（requirements-dev.txt）"
want=$(sed -n 's/^pyxel==//p' requirements-dev.txt)
have=$(python3 -c "import pyxel, pytest, PIL, numpy; print(pyxel.VERSION)" 2>/dev/null || true)  # どれか 1 つでも欠けていれば入れ直す
if [ "$have" != "$want" ]; then
  python3 -m pip install -q -r requirements-dev.txt 2>/dev/null \
    || python3 -m pip install -q --break-system-packages -r requirements-dev.txt \
    || { echo "NG: requirements-dev.txt を入れられません"; exit 1; }
fi
python3 -c "import pyxel; print('pyxel', pyxel.VERSION)"
command -v xvfb-run >/dev/null || { echo "NG: xvfb-run がありません（sudo apt-get install -y xvfb）"; exit 1; }

step "テスト（tests/）"
xvfb-run -a python3 -m pytest tests -q -p no:cacheprovider -m "not slow" || fail=1   # 遅いもの（@pytest.mark.slow）は CI の balance ジョブで回す

step "ストアの文の点検（通信しない）"
python3 tools/asc_metadata.py check || fail=1

step "ネタ（neta/）に秘密が入っていないか（毎晩の自動処理で Threads の下書きになる）"
secrets='-----BEGIN|sk-ant-|ghp_[A-Za-z0-9]|github_pat_|gho_[A-Za-z0-9]|AKIA[0-9A-Z]{16}|xox[abp]-|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z.]{2,}'
if grep -rnE -e "$secrets" neta/; then
  echo "NG: 上の行に鍵・トークン・メールアドレスらしい文字列があります"; fail=1
else
  echo "OK"
fi

echo
if [ "$fail" -ne 0 ]; then echo "check.sh: 失敗あり"; exit 1; fi
echo "check.sh: すべて OK"
