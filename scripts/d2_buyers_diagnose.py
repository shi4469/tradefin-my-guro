"""2일차: d2_start.xlsx의 buyers 시트 진단 (읽기 전용).

원본은 읽기만 하고 고치지 않는다. 결과는 workbench/day2/outputs/buyers_diagnosis.md.
실행: uv run python scripts/d2_buyers_diagnose.py
"""
from pathlib import Path

import pandas as pd

SRC = Path("data/checkpoints/d2_start.xlsx")
OUT = Path("workbench/day2/outputs/buyers_diagnosis.md")
AR_TEXT_COLS = ["ar_balance", "ar_current", "ar_1_30"]
AGING = ["ar_current", "ar_1_30", "ar_31_60", "ar_61_90", "ar_91p"]
FIN = ["current_assets", "current_liabilities", "total_liabilities", "equity",
       "accounts_receivable", "revenue", "operating_income"]


def to_num(s: pd.Series) -> pd.Series:
    """진단용 임시 변환: 쉼표·공백·통화 글자를 떼고, 'k'는 ×1000. 원본은 바꾸지 않는다."""
    t = s.astype(str).str.strip().str.replace(",", "").str.replace(r"[A-Za-z$ ]+$|^[A-Za-z$ ]+", "", regex=True)
    k = s.astype(str).str.strip().str.lower().str.endswith("k")
    n = pd.to_numeric(t.str.rstrip("kK"), errors="coerce")
    return n.where(~k, n * 1000)


def pytypes(s: pd.Series) -> str:
    vc = s.dropna().map(lambda v: type(v).__name__).value_counts()
    return ", ".join(f"{k} {v}" for k, v in vc.items())


def main() -> None:
    df = pd.read_excel(SRC, sheet_name="buyers")
    lines = [f"# buyers 시트 진단 — `{SRC.as_posix()}`", "",
             f"- 행 × 열: {df.shape[0]} × {df.shape[1]} · buyer_id 중복: {df.buyer_id.duplicated().sum()}건",
             "- 원본은 읽기만 했고 수정하지 않았다. 계산 코드: `scripts/d2_buyers_diagnose.py`", "",
             "## 1. 열별 타입 · 결측 · 표기 종류", "",
             "| 열 | pandas 타입 | 셀 타입 | 결측 | 고유값 수 | 표기(상위) |", "|---|---|---|---|---|---|"]
    for c in df.columns:
        s = df[c]
        top = ", ".join(f"`{k}` {v}" for k, v in s.astype(str).value_counts().head(9).items()) if s.nunique() <= 12 else "(다양)"
        lines.append(f"| {c} | {s.dtype} | {pytypes(s)} | {s.isna().sum()} | {s.nunique()} | {top} |")

    # 숫자 열의 문자열 셀
    lines += ["", "## 2. 숫자 열에 섞인 문자열 · 비정수", "", "| 열 | buyer_id | 원본 값 |", "|---|---|---|"]
    for c in AR_TEXT_COLS:
        for bid, v in df.loc[df[c].map(lambda v: not isinstance(v, int)), ["buyer_id", c]].values:
            lines.append(f"| {c} | {bid} | `{v!r}` |")

    # 잔액 vs 구간 합계
    bal = to_num(df.ar_balance)
    aging = sum(to_num(df[c]) for c in AGING)
    mm = df.assign(bal=bal, aging=aging).loc[(bal - aging).abs() > 0.5, ["buyer_id", "currency", "ar_balance", "bal", "aging"]]
    lines += ["", "## 3. ar_balance ≠ 구간 합계 (ar_current+ar_1_30+ar_31_60+ar_61_90+ar_91p)", "",
              "| buyer_id | currency | 원본 ar_balance | 숫자 변환 | 구간 합계 | 차이 |", "|---|---|---|---|---|---|"]
    for r in mm.itertuples():
        lines.append(f"| {r.buyer_id} | {r.currency} | `{r.ar_balance}` | {r.bal:,.0f} | {r.aging:,.2f} | {r.bal - r.aging:,.2f} |")

    # 기타 점검
    inv0 = df.invoices_12m == 0
    fin_allnull = df[FIN].isna().all(axis=1)
    dash = df.oecd_crc.astype(str) == "-"
    ct = pd.crosstab(df.max_dpd >= 30, df.late_30d)
    lines += ["", "## 4. 기타 점검", "",
              "| 점검 | 결과 |", "|---|---|",
              f"| currency 표기 | {', '.join(f'`{k}` {v}' for k, v in df.currency.value_counts().items())} |",
              f"| oecd_crc `-` | {dash.sum()}건 · 국가 {sorted(df.loc[dash, 'country_code'].unique())} |",
              f"| invoices_12m=0 | {inv0.sum()}건 · 그중 avg_days_late_12m 결측 {df.loc[inv0, 'avg_days_late_12m'].isna().sum()}건 |",
              f"| avg_dpd_last3m / prev3m 결측 | {df.avg_dpd_last3m.isna().sum()} / {df.avg_dpd_prev3m.isna().sum()}건 (송장 0건 {inv0.sum()}개 포함) |",
              f"| 재무 7열 전부 결측 | {fin_allnull.sum()}건 · 일부 결측 {(df[FIN].isna().any(axis=1) & ~fin_allnull).sum()}건 |",
              f"| equity < 0 | {df.loc[df.equity < 0, 'buyer_id'].tolist()} |",
              f"| operating_income < 0 | {(df.operating_income < 0).sum()}건 |",
              f"| max_dpd > 200 | {df.loc[df.max_dpd > 200, ['buyer_id', 'max_dpd']].values.tolist()} |",
              f"| late_30d=0 & max_dpd≥30 | {ct.loc[True, 0]}건 |",
              f"| late_30d=1 & max_dpd<30 | {ct.loc[False, 1]}건 (정의 확인 필요) |",
              f"| late_invoices > invoices | {(df.late_invoices_12m > df.invoices_12m).sum()}건 |",
              f"| 잔액 > 한도×3 (통화 미환산) | {(bal > df.credit_limit_usd * 3).sum()}건 — JPY·CNY 등은 환산 전 비교 불가 |"]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"저장: {OUT} ({len(lines)}줄)")


if __name__ == "__main__":
    main()
