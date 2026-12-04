# store/ — App Store に出すための文と設定

- `metadata/ja/*.txt` … ストアの文（1 ファイル 1 項目）
- `app.json` … カテゴリ・著作権・審査の連絡先、年齢制限とプライバシーの答えの覚え書き

たしかめる: `python3 tools/asc_metadata.py check`
くわしい手順と、公開の前に決めること: `docs/ios_release.md`
