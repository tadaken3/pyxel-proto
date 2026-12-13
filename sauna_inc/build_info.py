"""ビルドの種類。リポジトリでは DEV = False（App Store と同じ）。
tools/build_web.sh が SAUNA_DEV=1 のときだけ、アプリに入れる写しを DEV = True に書きかえる
（GitHub Actions では main 以外のビルド = TestFlight で 1 にする）。"""

DEV = False
