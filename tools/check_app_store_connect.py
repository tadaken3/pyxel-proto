#!/usr/bin/env python3
"""App Store Connect の API キーが通るか、識別子とアプリが登録されているかを確かめる。

配信ワークフローの最初に走らせ、足りないものを日本語で知らせる。鍵や ID の値は出力しない。
環境変数: ASC_KEY_ID / ASC_ISSUER_ID / ASC_KEY_P8（pyjwt と cryptography が必要）
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import jwt

BASE = "https://api.appstoreconnect.apple.com/v1/"


def bundle_id():
    text = open("ios/App/App.xcodeproj/project.pbxproj", encoding="utf-8").read()
    return re.search(r"PRODUCT_BUNDLE_IDENTIFIER = ([^;]+);", text).group(1).strip()


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


def get(token, path, **params):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        try:
            body = json.load(error)
        except Exception:
            body = {}
        return error.code, body


def reasons(body):
    return " / ".join(f"{e.get('code')}: {e.get('detail') or e.get('title')}" for e in body.get("errors", []))[:500]


key = os.environ["ASC_KEY_P8"].strip()
if "BEGIN PRIVATE KEY" not in key:
    fail("ASC_KEY_P8 が .p8 ファイルの中身ではありません（BEGIN PRIVATE KEY の行から END の行まで入れる）")
key_id, issuer = os.environ["ASC_KEY_ID"].strip(), os.environ["ASC_ISSUER_ID"].strip()
if not re.fullmatch(r"[A-Z0-9]{10}", key_id):
    fail("ASC_KEY_ID の形が違います（英数字 10 文字のキー ID を入れる）")
if not re.fullmatch(r"[0-9a-fA-F-]{36}", issuer):
    fail("ASC_ISSUER_ID の形が違います（ハイフン入り 36 文字の Issuer ID を入れる）")
team = os.environ.get("TEAM_ID", "").strip()
if team and not re.fullmatch(r"[A-Z0-9]{10}", team):
    fail("APPLE_TEAM_ID の形が違います（英数字 10 文字のチーム ID を入れる）")

now = int(time.time())
try:
    token = jwt.encode({"iss": issuer, "iat": now, "exp": now + 600, "aud": "appstoreconnect-v1"},
                       key, algorithm="ES256", headers={"kid": key_id})
except Exception as error:
    fail(f"ASC_KEY_P8 を鍵として読めません: {type(error).__name__}")

wanted = bundle_id()
print(f"識別子: {wanted}")

status, body = get(token, "apps", **{"filter[bundleId]": wanted, "fields[apps]": "name,bundleId"})
if status == 401:
    fail("API キーが通りません（401）。ASC_KEY_ID・ASC_ISSUER_ID・ASC_KEY_P8 の組み合わせを確認。"
         "キーを取り消していないか、チームキーとして作ったかも確認。 " + reasons(body))
if status == 403:
    fail("API キーの権限が足りないか、同意が必要な規約があります（403）。"
         "App Store Connect にサインインして規約の同意が出ていないか確認。 " + reasons(body))
if status != 200:
    fail(f"App Store Connect から想定外の応答（{status}）。 " + reasons(body))
print("API キー: OK")

apps = [a for a in body.get("data", []) if a["attributes"]["bundleId"] == wanted]
status, body = get(token, "bundleIds", **{"filter[identifier]": wanted, "fields[bundleIds]": "identifier"})
registered = status == 200 and any(b["attributes"]["identifier"] == wanted for b in body.get("data", []))
print("識別子の登録:", "OK" if registered else f"なし（応答 {status}）")
print("アプリの登録:", f"OK（{apps[0]['attributes']['name']}）" if apps else "なし")

if not registered:
    fail(f"開発者サイトの Identifiers に {wanted} が登録されていません（docs/ios_testflight.md の ①-1）")
if not apps:
    fail(f"App Store Connect に、識別子 {wanted} のアプリがありません（docs/ios_testflight.md の ①-2）")
