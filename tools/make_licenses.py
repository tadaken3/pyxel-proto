#!/usr/bin/env python3
"""アプリに同梱しているもの（Pyxel など）の著作権表示とライセンスを、1 つの文書にまとめる。

出力: sauna_inc/assets/licenses.txt（ゲームの「ライセンス」画面がこれを読む。アプリに同梱する）
同梱するものの版を変えたら実行し直す。

使い方: python3 tools/make_licenses.py
  Pyxel の LICENSE と部品の一覧（SBOM）は、アプリに入れる Pyxel の wheel（sauna_inc/vendor/）から読む。
  Capacitor とプラグインの LICENSE は node_modules から読む（先に npm ci）。
"""

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sauna_inc/assets/licenses.txt"
RULE = "-" * 60


def pyxel_files():
    """(LICENSE の文, SBOM の dict)。"""
    wheels = sorted((ROOT / "sauna_inc/vendor").glob("pyxel-*.whl"))
    if not wheels:
        raise SystemExit("sauna_inc/vendor/ に Pyxel の wheel がありません（tools/fetch_pyxel_web.sh を先に）")
    with zipfile.ZipFile(wheels[-1]) as z:
        names = z.namelist()
        lic = next(n for n in names if n.endswith("licenses/pyxel/LICENSE"))
        sbom = next(n for n in names if n.endswith(".cyclonedx.json"))
        return z.read(lic).decode("utf-8").strip(), json.loads(z.read(sbom))


def npm_license(package):
    folder = ROOT / "node_modules" / package
    path = next(p for p in sorted(folder.iterdir()) if p.name.upper().startswith("LICENSE"))
    version = json.loads((folder / "package.json").read_text())["version"]
    return version, path.read_text(encoding="utf-8").strip()


def section(title, body):
    return f"{RULE}\n{title}\n{RULE}\n\n{body.strip()}\n"


def main():
    parts = ["THE SAUNA - Licenses / ライセンス\n\n"
             "このアプリは、次のソフトウェアとフォントを使っています。\n"
             "This app uses the following software and fonts.\n"]

    pyxel_license, sbom = pyxel_files()
    parts.append(section("Pyxel 3.0.5 - https://github.com/kitao/pyxel", pyxel_license))

    for package, title in (("@capacitor/core", "Capacitor"), ("@capacitor/ios", "Capacitor iOS"),
                           ("@capacitor/share", "@capacitor/share"), ("@capacitor/filesystem", "@capacitor/filesystem")):
        version, text = npm_license(package)
        parts.append(section(f"{title} {version} - https://capacitorjs.com", text))

    parts.append(section("Pyodide 314.0.8 - https://github.com/pyodide/pyodide", """
Pyodide is licensed under the Mozilla Public License 2.0 (MPL-2.0).
The full license text: https://www.mozilla.org/en-US/MPL/2.0/
The source code of Pyodide is available at https://github.com/pyodide/pyodide
"""))
    parts.append(section("Python (CPython standard library, included in Pyodide) - https://www.python.org", """
Copyright (c) 2001-2025 Python Software Foundation. All Rights Reserved.
Licensed under the Python Software Foundation License Version 2.
The full license text: https://docs.python.org/3/license.html
"""))
    parts.append(section("Umplus fonts (umplus_j10r / umplus_j12r)", """
Copyright (C) 2002-2004 COZ (M+ BITMAP FONTS)
This font is a free software.
Unlimited permission is granted to use, copy, and distribute it,
with or without modification, either commercially and noncommercially.
THIS FONT IS PROVIDED "AS IS" WITHOUT WARRANTY.
"""))

    rows = []
    for comp in sbom.get("components", []):
        ids = sorted({lic.get("license", {}).get("id") or lic.get("expression") or ""
                      for lic in comp.get("licenses", [])} - {""})
        rows.append(f"{comp.get('name', '?')} {comp.get('version', '')} ({' / '.join(ids) or 'see source'})")
    parts.append(section("Components included in Pyxel (from its SBOM)",
                         "Pyxel is built with the following components. Their license texts are\n"
                         "available in each project's source distribution.\n\n" + "\n".join(sorted(rows))))

    OUT.write_text("\n".join(parts), encoding="utf-8")
    print(f"OK: {OUT.relative_to(ROOT)} ({len(rows)} components)")


if __name__ == "__main__":
    main()
