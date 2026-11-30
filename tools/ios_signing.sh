#!/usr/bin/env bash
# 配布用の証明書を自分で持つための道具。Mac でなくても動く（bash と openssl があればよい）。
# 作ったファイルは signing/ に置く。signing/ はリポジトリに入らない。
#
#   1) tools/ios_signing.sh csr
#        秘密鍵と、Apple に出す証明書の申請ファイル（signing/dist.csr）を作る
#   2) tools/ios_signing.sh pack <ダウンロードした .cer> <ダウンロードした .mobileprovision>
#        GitHub の Secrets に入れる 3 つの値を signing/ に書き出す
set -euo pipefail

DIR="$(cd "$(dirname "$0")/.." && pwd)/signing"
mkdir -p "$DIR"
chmod 700 "$DIR"

b64() { openssl base64 -A -in "$1"; }  # 改行なしの base64（OS によらず同じ結果）

case "${1:-}" in
  csr)
    if [ -f "$DIR/dist.key" ]; then
      echo "すでに $DIR/dist.key があります。作り直すなら signing/ を消してからもう一度。" >&2
      exit 1
    fi
    openssl genrsa -out "$DIR/dist.key" 2048 2>/dev/null
    chmod 600 "$DIR/dist.key"
    # MSYS_NO_PATHCONV: Windows の Git Bash が /CN=... をパスに書き換えないようにする
    MSYS_NO_PATHCONV=1 openssl req -new -key "$DIR/dist.key" -out "$DIR/dist.csr" \
      -subj "/CN=SAUNA Inc Distribution/C=JP"
    echo "できました: $DIR/dist.csr"
    echo "これを Apple の開発者サイトにアップロードします（docs/ios_testflight.md の ②）。"
    ;;
  pack)
    cer="${2:?使い方: tools/ios_signing.sh pack <.cer> <.mobileprovision>}"
    profile="${3:?使い方: tools/ios_signing.sh pack <.cer> <.mobileprovision>}"
    [ -f "$DIR/dist.key" ] || { echo "先に tools/ios_signing.sh csr を実行してください。" >&2; exit 1; }
    openssl x509 -inform DER -in "$cer" -out "$DIR/dist.pem" 2>/dev/null \
      || openssl x509 -in "$cer" -out "$DIR/dist.pem"
    # 申請に使った秘密鍵と、もらった証明書が対になっているか確かめる
    a=$(openssl x509 -in "$DIR/dist.pem" -noout -pubkey | openssl sha256)
    b=$(openssl pkey -in "$DIR/dist.key" -pubout | openssl sha256)
    [ "$a" = "$b" ] || { echo "この証明書は signing/dist.key から申請したものではありません。" >&2; exit 1; }
    password=$(openssl rand -hex 16)
    # macOS が読める形式で .p12 にまとめる
    openssl pkcs12 -export -inkey "$DIR/dist.key" -in "$DIR/dist.pem" -name "SAUNA Inc Distribution" \
      -keypbe PBE-SHA1-3DES -certpbe PBE-SHA1-3DES -macalg sha1 \
      -out "$DIR/dist.p12" -passout "pass:$password"
    b64 "$DIR/dist.p12" > "$DIR/IOS_DIST_P12_BASE64.txt"
    printf '%s' "$password" > "$DIR/IOS_DIST_P12_PASSWORD.txt"
    b64 "$profile" > "$DIR/IOS_PROFILE_BASE64.txt"
    chmod 600 "$DIR"/*.txt "$DIR/dist.p12"
    echo "証明書: $(openssl x509 -in "$DIR/dist.pem" -noout -subject -enddate | tr '\n' ' ')"
    echo
    echo "GitHub の Secrets に、次の 3 つを同じ名前で登録してください（ファイルの中身をそのまま貼る）:"
    for name in IOS_DIST_P12_BASE64 IOS_DIST_P12_PASSWORD IOS_PROFILE_BASE64; do
      echo "  $name  ←  $DIR/$name.txt（$(wc -c < "$DIR/$name.txt" | tr -d ' ') 文字）"
    done
    echo
    echo "登録が済んだら signing/ は安全な場所に保管するか、消してください。"
    ;;
  *)
    sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
    ;;
esac
