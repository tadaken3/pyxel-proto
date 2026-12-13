#!/usr/bin/env python3
"""main に入ったビルドを、App Store に出すバージョンに紐付ける（審査への提出は人が行う）。

1. アップロードしたビルド（VERSION と BUILD_NUMBER）の処理が終わるのを待つ
2. App Store のバージョン（VERSION）を探す。なければ作る
3. そのバージョンにビルドを紐付ける

環境変数: ASC_KEY_ID / ASC_ISSUER_ID / ASC_KEY_P8 / VERSION / BUILD_NUMBER
（pyjwt と cryptography が必要）。鍵や ID の値は出力しない。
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
WAIT_SECONDS = 40 * 60          # ビルドの処理を待つ上限
POLL_SECONDS = 30
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED",
            "INVALID_BINARY", "DEVELOPER_REMOVED_FROM_SALE"}


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


def token():
    key = os.environ["ASC_KEY_P8"].strip()
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"].strip(), "iat": now, "exp": now + 1100,
                       "aud": "appstoreconnect-v1"},
                      key, algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"].strip()})


def call(method, path, params=None, body=None):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.load(error)
        except Exception:
            return error.code, {}


def reasons(body):
    return " / ".join(f"{e.get('code')}: {e.get('detail') or e.get('title')}" for e in body.get("errors", []))[:500]


def bundle_id():
    text = open("ios/App/App.xcodeproj/project.pbxproj", encoding="utf-8").read()
    return re.search(r"PRODUCT_BUNDLE_IDENTIFIER = ([^;]+);", text).group(1).strip()


def main():
    version, number = os.environ["VERSION"].strip(), os.environ["BUILD_NUMBER"].strip()
    status, body = call("GET", "apps", {"filter[bundleId]": bundle_id()})
    if status != 200 or not body.get("data"):
        fail(f"アプリが見つかりません（{status}） " + reasons(body))
    app_id = body["data"][0]["id"]
    print(f"バージョン {version}（ビルド {number}）を App Store 用に準備します")

    # 1. ビルドの処理を待つ
    deadline, build = time.time() + WAIT_SECONDS, None
    while time.time() < deadline:
        status, body = call("GET", "builds", {"filter[app]": app_id, "filter[version]": number,
                                              "filter[preReleaseVersion.version]": version, "limit": 1})
        if status == 200 and body.get("data"):
            build = body["data"][0]
            state = build["attributes"].get("processingState")
            print(f"ビルドの処理: {state}")
            if state == "VALID":
                break
            if state in ("FAILED", "INVALID"):
                fail(f"ビルドの処理に失敗しました（{state}）。App Store Connect のメールを確認")
        else:
            print(f"ビルドはまだ見えません（{status}）")
        time.sleep(POLL_SECONDS)
    else:
        fail("ビルドの処理が時間内に終わりませんでした。App Store Connect で手で紐付けてください")

    # 2. App Store のバージョンを探す（なければ作る）
    status, body = call("GET", f"apps/{app_id}/appStoreVersions",
                        {"filter[platform]": "IOS", "filter[versionString]": version, "limit": 5})
    if status != 200:
        fail(f"App Store のバージョンを読めません（{status}） " + reasons(body))
    versions = body.get("data", [])
    if versions:
        store_version = versions[0]
        state = store_version["attributes"].get("appStoreState") or store_version["attributes"].get("appVersionState")
        if state not in EDITABLE:
            fail(f"バージョン {version} はもう変更できない状態です（{state}）。"
                 "ios/App の MARKETING_VERSION を上げてから main に入れてください")
    else:
        status, body = call("POST", "appStoreVersions", body={"data": {
            "type": "appStoreVersions",
            "attributes": {"platform": "IOS", "versionString": version},
            "relationships": {"app": {"data": {"type": "apps", "id": app_id}}}}})
        if status not in (200, 201):
            fail(f"App Store のバージョン {version} を作れません（{status}） " + reasons(body))
        store_version = body["data"]
        print(f"App Store のバージョン {version} を作りました")

    # 3. ビルドを紐付ける
    status, body = call("PATCH", f"appStoreVersions/{store_version['id']}/relationships/build",
                        body={"data": {"type": "builds", "id": build["id"]}})
    if status not in (200, 204):
        fail(f"ビルドを紐付けられません（{status}） " + reasons(body))
    print(f"OK: バージョン {version} にビルド {number} を紐付けました。審査への提出は App Store Connect で行ってください")


if __name__ == "__main__":
    main()
