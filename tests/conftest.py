import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sauna_inc"))


@pytest.fixture(autouse=True)
def no_random_breakdowns(monkeypatch):
    """設備故障（ランダムな出費）は、専用のテスト以外では起こさない。"""
    import const
    monkeypatch.setitem(const.BREAKDOWN, "chance", 0)
