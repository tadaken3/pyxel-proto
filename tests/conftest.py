import sys
from pathlib import Path

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: 何年ぶんも回す遅いテスト。scripts/check.sh（Stop フック）では回さず、CI の balance ジョブで回す")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sauna_inc"))


@pytest.fixture(autouse=True)
def no_random_breakdowns(monkeypatch):
    """設備故障（ランダムな出費）は、専用のテスト以外では起こさない。"""
    import const
    monkeypatch.setitem(const.BREAKDOWN, "chance", 0)


@pytest.fixture(autouse=True)
def applicants_always_come(monkeypatch):
    """応募者が来ない月（人の集まりにくいステージ）は、専用のテスト以外では起こさない。"""
    from sim import location
    for stage in location.STAGES.values():
        monkeypatch.setitem(stage, "applicant", 1.0)
        monkeypatch.setitem(stage, "snow", 0.0)


@pytest.fixture(autouse=True)
def no_random_stove_breakdowns(monkeypatch):
    """マナーによるストーブの故障（ランダムな出費）は、専用のテスト以外では起こさない。"""
    import const
    monkeypatch.setattr(const, "STOVE_BREAK", (0.0, 0.0, 80))


@pytest.fixture(autouse=True)
def rivals_stay_still(monkeypatch):
    """ライバルの動き（ランダム）は、専用のテスト以外では起こさない。"""
    from sim import rivals
    monkeypatch.setattr(rivals, "ACTION_CHANCE", 0.0)


@pytest.fixture(autouse=True)
def everything_unlocked(monkeypatch):
    """評判（★）で解放する施設は、専用のテスト以外ではいつも建てられる。"""
    import const
    monkeypatch.setattr(const, "UNLOCK_RATING", {})
