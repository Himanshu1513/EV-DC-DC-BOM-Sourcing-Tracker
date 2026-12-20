import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ev_bom.config import Settings  # noqa: E402


@pytest.fixture
def data_dir():
    return ROOT / "data"


@pytest.fixture
def settings():
    return Settings(build_qty=20, need_date=date(2027, 2, 15), today=date(2026, 12, 20),
                    target_unit_cost_inr=25000)
