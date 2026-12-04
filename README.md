# THE SAUNA

Pyxel 製のサウナ経営シミュレーションです。立地を選んで店を開き、施設の建設、スタッフの雇用、料金設定を通じて、5 年以内にサウナの名店ガイド「ムシュラン」に選ばれることを目指します。

## ブラウザで起動する

リポジトリのルートで次を実行し、http://localhost:8000/ を開きます。

```bash
./tools/fetch_pyxel_web.sh
python3 -m http.server 8000 --directory sauna_inc
```

## 開発資料

- [遊び方・開発手順](sauna_inc/README.md)
- [ゲーム設計](docs/sauna_inc_design.md)
- [コンセプト改訂（版 4 案）](docs/sauna_inc_concept.md)
- [iOSビルド](docs/ios_build.md)
- [TestFlight配信](docs/ios_testflight.md)
- [App Store公開の準備](docs/ios_release.md)（文言・設定は [store/](store/README.md)）
- [Claude Code 向けの決まり](CLAUDE.md)
