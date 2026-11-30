"""1일차: 데이터 사전(d1_data_dictionary.md)에 넣을 열별 결측 수 · 관측 범위 · 허용값을 센다 (읽기 전용).

실행: uv run python scripts/d1_dictionary_stats.py
범위는 숫자로 저장된 칸만 기준(글자 칸 · 빈칸 제외). 153행(중복 3행 포함) 기준.
"""
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_excel("data/day1/d1_buyers_raw.xlsx", sheet_name="buyers", dtype=object)


def nums(s):
    return pd.to_numeric(s[s.map(lambda v: isinstance(v, (int, float)))], errors="coerce").dropna()


for c in df.columns:
    s = df[c]
    n = nums(s)
    line = f"{c}: 결측={s.isna().sum()} 고유={s.nunique()}"
    if len(n) and len(n) >= s.notna().sum() * 0.5:
        line += f" 숫자칸={len(n)} 범위={n.min()}~{n.max()} 중앙값={n.median()}"
        if c in {"ar_balance", "overdue_amount"}:
            cur = df.loc[n.index, "ar_currency"].str.upper().replace({"US$": "USD", "¥": "JPY", "€": "EUR"})
            line += " 통화별 최대=" + str(n.groupby(cur).max().to_dict())
    if s.nunique() <= 10:
        line += f" 값={s.astype(str).value_counts().to_dict()}"
    print(line)

d = pd.to_numeric(df.max_dpd_days, errors="coerce")
print("max_dpd_days 0 =", (d == 0).sum(), "| >0 =", (d > 0).sum())
cr = pd.to_numeric(df.current_ratio_fy2025, errors="coerce")
print("current_ratio < 1:", (cr < 1).sum())
de = pd.to_numeric(df.debt_to_equity_fy2025, errors="coerce")
print("D/E < 0:", (de < 0).sum(), "| D/E > 2:", (de > 2).sum())
dso = pd.to_numeric(df.dso_fy2025, errors="coerce")
print("DSO > 90:", (dso > 90).sum())
om = pd.to_numeric(df.op_margin_fy2025, errors="coerce")
print("op_margin < 0:", (om < 0).sum())
print("buyer_name 최장 길이:", df.buyer_name.str.len().max())
