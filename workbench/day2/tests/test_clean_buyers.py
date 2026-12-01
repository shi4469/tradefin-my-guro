"""2일차: scripts/clean_buyers.py 결과 검증.

실행(저장소 맨 위 폴더): uv run pytest workbench/day2/tests -q
"""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
CLEAN = ROOT / "workbench/day2/outputs/d2_buyers_clean.csv"


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    assert CLEAN.exists(), "먼저 uv run python scripts/clean_buyers.py 를 실행하세요"
    return pd.read_csv(CLEAN)


def test_row_count(df):
    assert len(df) == 150


def test_buyer_id_unique(df):
    assert df.buyer_id.notna().all()
    assert df.buyer_id.is_unique
    assert df.columns[0] == "buyer_id" and df.columns[-1] == "late_30d"


def test_four_currencies(df):
    assert set(df.ccy_clean) == {"USD", "EUR", "JPY", "CNY"}


@pytest.mark.parametrize("col", ["amt_num", "ar_balance_usd"])
def test_amounts_non_negative(df, col):
    assert df[col].notna().all(), f"{col}에 빈칸"
    assert (df[col] >= 0).all(), df.loc[df[col] < 0, ["buyer_id", col]]


def test_b072_unit_flag(df):
    r = df.set_index("buyer_id").loc["B072"]
    assert r.unit_flag == 1
    assert r.amt_num == pytest.approx(8320)  # 8,320,000 ÷ 1,000 = 에이징 합계
    assert r.ar_balance_usd < 10 * 10000      # 수정 뒤에는 한도×10 이하
    assert df.unit_flag.sum() == 1            # 다른 행은 플래그 없음
