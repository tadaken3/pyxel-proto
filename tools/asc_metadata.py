#!/usr/bin/env python3
"""ストアに出す文（store/）をたしかめて、App Store Connect に送る。

使い方（リポジトリの直下で）:
  python3 tools/asc_metadata.py check          文字数と、決めていない所（TODO）をたしかめる。通信しない
  python3 tools/asc_metadata.py push --dry-run  送る内容を見せる（App Store Connect から今の値を読むだけ）
  python3 tools/asc_metadata.py push            送る（名前・サブタイトル・説明・キーワード・URL・著作権・カテゴリ・審査のメモ）

push に要る環境変数: ASC_KEY_ID / ASC_ISSUER_ID / ASC_KEY_P8（tools/asc_prepare_release.py と同じ）と、
VERSION（省くと ios/App の MARKETING_VERSION）。pyjwt と cryptography が必要。

送らないもの（App Store Connect の画面で入れる）: 年齢制限の質問票、App のプライバシー、価格、スクリーンショット。
"""

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "store"

# ファイル名 → (文字数の上限, 必ず要るか)。App Store Connect の決まり
LIMITS = {
    "name": (30, True), "subtitle": (30, False), "keywords": (100, True), "promotional_text": (170, False),
    "description": (4000, True), "release_notes": (4000, False),
    "support_url": (255, True), "marketing_url": (255, False), "privacy_url": (255, True),
}
REVIEW_REQUIRED = ("contact_first_name", "contact_last_name", "contact_phone", "contact_email")


def load_app():
    return json.loads((STORE / "app.json").read_text("utf-8"))


def load_locale(locale):
    """その言語の文 {名前: 中身}（前後の空白と改行は取る）。"""
    out = {}
    for name in LIMITS:
        path = STORE / "metadata" / locale / f"{name}.txt"
        out[name] = path.read_text("utf-8").strip() if path.exists() else ""
    return out


def is_todo(value):
    return isinstance(value, str) and value.strip().upper().startswith("TODO")


def check():
    """(まちがい, まだ決めていない所) の一覧。まちがいがあれば送れない。"""
    errors, todos = [], []
    app = load_app()
    for locale in app["locales"]:
        texts = load_locale(locale)
        for name, (limit, required) in LIMITS.items():
            value = texts[name]
            where = f"store/metadata/{locale}/{name}.txt"
            if is_todo(value):
                (todos if required else []).append(f"{where}: まだ決めていない")
                continue
            if required and not value:
                errors.append(f"{where}: 空です")
            if len(value) > limit:
                errors.append(f"{where}: {len(value)} 文字（上限 {limit}）")
            if name.endswith("_url") and value and not re.fullmatch(r"https://\S+", value):
                errors.append(f"{where}: https:// で始まる URL にしてください")
        if "," in texts["keywords"] and any(not k.strip() for k in texts["keywords"].split(",")):
            errors.append(f"store/metadata/{locale}/keywords.txt: 空のキーワードがあります（カンマの打ちすぎ）")
    if is_todo(app.get("copyright", "")):
        todos.append("store/app.json: copyright")
    if app["review"].get("contact_in_repo", True):  # False: 連絡先はリポジトリに載せず、App Store Connect の画面で入れる
        for key in REVIEW_REQUIRED:
            if is_todo(app["review"].get(key, "TODO")):
                todos.append(f"store/app.json: review.{key}")
    if len(app["review"].get("notes", "")) > 4000:
        errors.append("store/app.json: review.notes が長すぎます（上限 4000）")
    return errors, todos


def report():
    errors, todos = check()
    app = load_app()
    for locale in app["locales"]:
        texts = load_locale(locale)
        print(f"[{locale}]")
        for name, (limit, _) in LIMITS.items():
            print(f"  {name:17} {len(texts[name]):>4} / {limit}")
    for line in todos:
        print(f"まだ: {line}")
    for line in errors:
        print(f"::error::{line}")
    print("OK: 送れます" if not errors and not todos else ("まちがいがあります" if errors else "決めていない所があります（push はそこを飛ばします）"))
    return 1 if errors else 0


# --- 送る ------------------------------------------------------------------
def push(dry_run):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import asc_prepare_release as asc  # 鍵の作り方と通信は、ビルドを紐付けるスクリプトと同じ

    errors, _ = check()
    if errors:
        for line in errors:
            print(f"::error::{line}")
        return 1
    app = load_app()
    version = os.environ.get("VERSION") or re.search(
        r"MARKETING_VERSION = ([^;]+);", (ROOT / "ios/App/App.xcodeproj/project.pbxproj").read_text("utf-8")).group(1).strip()

    def must(status, body, what, ok=(200, 201, 204)):
        if status not in ok:
            asc.fail(f"{what}（{status}） " + asc.reasons(body))
        return body

    def send(method, path, body, what):
        if dry_run:
            attrs = body["data"].get("attributes") or body["data"].get("relationships")
            print(f"  送る予定: {what} {json.dumps(attrs, ensure_ascii=False)[:160]}")
            return
        must(*asc.call(method, path, body=body), what)
        print(f"  送った: {what}")

    body = must(*asc.call("GET", "apps", {"filter[bundleId]": app["bundle_id"]}), "アプリを読めません")
    if not body.get("data"):
        asc.fail("アプリが見つかりません")
    app_id = body["data"][0]["id"]

    # 1. アプリの情報（名前・サブタイトル・プライバシーポリシーの URL・カテゴリ）
    infos = must(*asc.call("GET", f"apps/{app_id}/appInfos"), "アプリの情報を読めません")["data"]
    info = next((i for i in infos if i["attributes"].get("state") != "READY_FOR_DISTRIBUTION"
                 and i["attributes"].get("appStoreState") != "READY_FOR_SALE"), infos[0])
    locs = must(*asc.call("GET", f"appInfos/{info['id']}/appInfoLocalizations"), "アプリの情報（言語）を読めません")["data"]
    for locale in app["locales"]:
        texts = load_locale(locale)
        attrs = {"name": texts["name"], "subtitle": texts["subtitle"] or None}
        if not is_todo(texts["privacy_url"]):
            attrs["privacyPolicyUrl"] = texts["privacy_url"]
        found = next((x for x in locs if x["attributes"]["locale"] == locale), None)
        if found:
            send("PATCH", f"appInfoLocalizations/{found['id']}",
                 {"data": {"type": "appInfoLocalizations", "id": found["id"], "attributes": attrs}}, f"名前とサブタイトル [{locale}]")
        else:
            send("POST", "appInfoLocalizations", {"data": {
                "type": "appInfoLocalizations", "attributes": dict(attrs, locale=locale),
                "relationships": {"appInfo": {"data": {"type": "appInfos", "id": info["id"]}}}}}, f"名前とサブタイトル [{locale}]（新しく作る）")
    cats = app["categories"]
    rel = {"primaryCategory": {"data": {"type": "appCategories", "id": cats["primary"]}}}
    for key, sub in zip(("primarySubcategoryOne", "primarySubcategoryTwo"), cats.get("primary_sub", [])):
        rel[key] = {"data": {"type": "appCategories", "id": sub}}
    if cats.get("secondary"):
        rel["secondaryCategory"] = {"data": {"type": "appCategories", "id": cats["secondary"]}}
    send("PATCH", f"appInfos/{info['id']}", {"data": {"type": "appInfos", "id": info["id"], "relationships": rel}}, "カテゴリ")

    # 2. バージョンの情報（説明・キーワード・宣伝文・URL・著作権）
    versions = must(*asc.call("GET", f"apps/{app_id}/appStoreVersions", {
        "filter[platform]": "IOS", "filter[versionString]": version, "limit": 5}), "バージョンを読めません")["data"]
    if not versions:
        asc.fail(f"App Store のバージョン {version} がありません。先に main にビルドを入れるか、App Store Connect で作ってください")
    ver = versions[0]
    state = ver["attributes"].get("appStoreState") or ver["attributes"].get("appVersionState")
    if state not in asc.EDITABLE:
        asc.fail(f"バージョン {version} はもう変更できない状態です（{state}）")
    if not is_todo(app.get("copyright", "TODO")):
        send("PATCH", f"appStoreVersions/{ver['id']}", {"data": {
            "type": "appStoreVersions", "id": ver["id"], "attributes": {"copyright": app["copyright"]}}}, "著作権")
    vlocs = must(*asc.call("GET", f"appStoreVersions/{ver['id']}/appStoreVersionLocalizations"), "バージョンの文を読めません")["data"]
    first = not any(v["attributes"].get("appStoreState") == "READY_FOR_SALE" or v["attributes"].get("appVersionState") == "READY_FOR_DISTRIBUTION"
                    for v in must(*asc.call("GET", f"apps/{app_id}/appStoreVersions", {"filter[platform]": "IOS", "limit": 20}), "バージョンの一覧を読めません")["data"])
    for locale in app["locales"]:
        texts = load_locale(locale)
        attrs = {"description": texts["description"], "keywords": texts["keywords"],
                 "promotionalText": texts["promotional_text"] or None}
        for key, name in (("supportUrl", "support_url"), ("marketingUrl", "marketing_url")):
            if texts[name] and not is_todo(texts[name]):
                attrs[key] = texts[name]
        if not first and texts["release_notes"]:  # はじめてのバージョンには「このバージョンの新機能」を入れられない
            attrs["whatsNew"] = texts["release_notes"]
        found = next((x for x in vlocs if x["attributes"]["locale"] == locale), None)
        if found:
            send("PATCH", f"appStoreVersionLocalizations/{found['id']}",
                 {"data": {"type": "appStoreVersionLocalizations", "id": found["id"], "attributes": attrs}}, f"説明とキーワード [{locale}]")
        else:
            send("POST", "appStoreVersionLocalizations", {"data": {
                "type": "appStoreVersionLocalizations", "attributes": dict(attrs, locale=locale),
                "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": ver["id"]}}}}}, f"説明とキーワード [{locale}]（新しく作る）")

    # 3. 審査の担当者への連絡先とメモ（連絡先が決まっていれば）
    review = app["review"]
    if not review.get("contact_in_repo", True):
        print("  飛ばす: 審査の連絡先とメモ（リポジトリに載せない。App Store Connect の画面で入れる）")
    elif any(is_todo(review.get(k, "TODO")) for k in REVIEW_REQUIRED):
        print("  飛ばす: 審査の連絡先（store/app.json の review がまだ TODO）")
    else:
        attrs = {"contactFirstName": review["contact_first_name"], "contactLastName": review["contact_last_name"],
                 "contactPhone": review["contact_phone"], "contactEmail": review["contact_email"],
                 "demoAccountRequired": bool(review.get("demo_account_required")), "notes": review.get("notes", "")}
        status, body = asc.call("GET", f"appStoreVersions/{ver['id']}/appStoreReviewDetail")
        if status == 200 and body.get("data"):
            rid = body["data"]["id"]
            send("PATCH", f"appStoreReviewDetails/{rid}", {"data": {"type": "appStoreReviewDetails", "id": rid, "attributes": attrs}}, "審査のメモ")
        else:
            send("POST", "appStoreReviewDetails", {"data": {
                "type": "appStoreReviewDetails", "attributes": attrs,
                "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": ver["id"]}}}}}, "審査のメモ（新しく作る）")
    print("見せただけです（--dry-run）" if dry_run else f"OK: バージョン {version} の文を送りました。年齢制限・プライバシー・価格・スクリーンショットは App Store Connect で")
    return 0


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "check"
    if command == "check":
        sys.exit(report())
    if command == "push":
        sys.exit(push("--dry-run" in sys.argv))
    print(__doc__)
    sys.exit(2)
