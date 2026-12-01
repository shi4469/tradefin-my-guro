"""2일차: buyers 시트 정제 — workbench/day2/rules/정제규칙.md 1–7칸을 그대로 옮긴 코드.

원본(data/)은 읽기만 한다.
결과: workbench/day2/outputs/d2_buyers_clean.csv · 전후 비교: workbench/day2/outputs/dq_report.md
실행: uv run python scripts/clean_buyers.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path("data/checkpoints/d2_start.xlsx")
FX_DAILY = Path("data/checkpoints/fx_krw_daily.csv")
OUT_DIR = Path("workbench/day2/outputs")
OUT_CSV = OUT_DIR / "d2_buyers_clean.csv"
OUT_MD = OUT_DIR / "dq_report.md"
ASOF = pd.Timestamp("2026-08-31")

# 1. 통화 표기 → ISO
CCY_MAP = {"USD": "USD", "US$": "USD", "EUR": "EUR", "EURO": "EUR", "JPY": "JPY", "YEN": "JPY",
           "CNY": "CNY", "RMB": "CNY"}
FX_CODE = {"USD": "USD", "EUR": "EUR", "CNY": "CNY", "JPY": "JPY100"}  # fx_at_ref의 ccy 코드
FX_UNIT = {"USD": 1, "EUR": 1, "CNY": 1, "JPY": 100}                   # krw_close가 몇 단위당 원화인지
FX_DAILY_COL = {"USD": "usd_krw", "EUR": "eur_krw", "CNY": "cny_krw", "JPY": "jpy100_krw"}
AGING_RAW = ["ar_current", "ar_1_30", "ar_31_60", "ar_61_90", "ar_91p"]
FIN_KEY = ["current_assets", "current_liabilities", "total_liabilities", "equity", "revenue"]
RATIOS = ["current_ratio", "debt_to_equity", "dso_buyer", "op_margin"]
OUT_COLS = ["buyer_id", "payment_method", "ccy_clean", "amt_num", "ar_balance_usd", "pct_current", "pct_ar_31p",
            "pct_91plus", "max_dpd", "avg_days_late", "late_ratio", "dpd_trend", "dispute_ratio", "current_ratio",
            "debt_to_equity", "dso_buyer", "op_margin", "fin_missing", "neg_equity", "country_risk",
            "crc_unclassified", "unit_flag", "fx_chg_30d", "fx_chg_30d_lag30", "late_30d"]


def to_number(v) -> float:
    """2. 숫자 변환: 공백·쉼표·통화 글자 제거, k = ×1,000. 숫자가 안 되면 오류로 멈춘다."""
    if isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool):
        return float(v)
    s = str(v).strip().replace(",", "")
    mult = 1.0
    m = re.fullmatch(r"(-?[\d.]+)\s*[kK]", s)  # '47.0k' — 통화 글자 제거보다 먼저
    if m:
        s, mult = m.group(1), 1000.0
    else:
        s = re.sub(r"^[A-Za-z$\s]+|[A-Za-z$\s]+$", "", s)  # 앞뒤 통화 글자
    try:
        return float(s) * mult
    except ValueError:
        raise ValueError(f"숫자로 바꿀 수 없는 셀: {v!r}") from None


def safe_div(a: pd.Series, b: pd.Series) -> pd.Series:
    """분모가 0이거나 빈칸이면 빈칸."""
    return a / b.where(b != 0)


def rate_on_or_before(fx: pd.DataFrame, day: pd.Timestamp) -> pd.Series:
    """그날 값이 없으면 직전 영업일 값."""
    return fx.loc[fx.index <= day].iloc[-1]


def main() -> None:
    raw = pd.read_excel(SRC, sheet_name="buyers")
    fx_ref = pd.read_excel(SRC, sheet_name="fx_at_ref")
    fx_ref = fx_ref[pd.to_datetime(fx_ref.ref_date) == ASOF].set_index("ccy")
    fx_daily = pd.read_csv(FX_DAILY, parse_dates=["date"]).set_index("date").sort_index()

    b = pd.DataFrame({"buyer_id": raw.buyer_id, "payment_method": raw.payment_method})

    # 1. 통화
    ccy_key = raw.currency.astype(str).str.strip().str.upper()
    unknown = sorted(set(ccy_key) - set(CCY_MAP))
    if unknown:
        raise ValueError(f"정하지 않은 통화 표기: {unknown}")
    b["ccy_clean"] = ccy_key.map(CCY_MAP)

    # 2. 숫자 변환
    amt = raw.ar_balance.map(to_number)
    aging = {c: raw[c].map(to_number) for c in AGING_RAW}

    # 7. 환율 (기준일 2026-08-31, KRW 교차)
    krw = b.ccy_clean.map(lambda c: fx_ref.loc[FX_CODE[c], "krw_close"])
    unit = b.ccy_clean.map(FX_UNIT)
    usd_krw = fx_ref.loc["USD", "krw_close"]
    to_usd = krw / unit / usd_krw  # 원통화 1단위당 USD

    # 4. 단위 의심: 환산 후 잔액 > 한도 × 10 → ÷1,000
    usd_before = amt * to_usd
    b["unit_flag"] = (usd_before > raw.credit_limit_usd * 10).astype(int)
    b["amt_num"] = amt.where(b.unit_flag == 0, amt / 1000)
    b["ar_balance_usd"] = (b.amt_num * to_usd).round(2)

    # 에이징 비중 (잔액 0이면 빈칸)
    bal = b.amt_num.where(b.amt_num > 0)
    b["pct_current"] = (aging["ar_current"] / bal).round(4)
    b["pct_ar_31p"] = ((aging["ar_31_60"] + aging["ar_61_90"] + aging["ar_91p"]) / bal).round(4)
    b["pct_91plus"] = (aging["ar_91p"] / bal).round(4)

    # 연체 이력 (채우지 않음 — 규칙 3)
    b["max_dpd"] = raw.max_dpd
    b["avg_days_late"] = raw.avg_days_late_12m
    b["late_ratio"] = safe_div(raw.late_invoices_12m, raw.invoices_12m).round(4)
    b["dpd_trend"] = (raw.avg_dpd_last3m - raw.avg_dpd_prev3m).round(1)
    b["dispute_ratio"] = safe_div(raw.dispute_cnt_12m, raw.invoices_12m).round(4)

    # 5. 자본잠식
    b["neg_equity"] = (raw.equity <= 0).astype(int)

    # 3. 결측: 비율 먼저 계산 → 대체 전 150행 중위수로 채움 (자본잠식 D/E는 빈칸 유지)
    ratios = pd.DataFrame({
        "current_ratio": safe_div(raw.current_assets, raw.current_liabilities),
        "debt_to_equity": safe_div(raw.total_liabilities, raw.equity.where(raw.equity > 0)),
        "dso_buyer": safe_div(raw.accounts_receivable, raw.revenue) * 365,
        "op_margin": safe_div(raw.operating_income, raw.revenue),
    })
    medians = ratios.median()
    ratio_na_before = ratios.isna().sum()
    for c in RATIOS:
        fill_mask = ratios[c].isna()
        if c == "debt_to_equity":
            fill_mask &= b.neg_equity == 0
        ratios.loc[fill_mask, c] = medians[c]
    b[RATIOS] = ratios.round(4)
    b["fin_missing"] = raw[FIN_KEY].isna().any(axis=1).astype(int)

    # 6. 국가위험
    crc = raw.oecd_crc.astype(str).str.strip()
    b["crc_unclassified"] = (crc == "-").astype(int)
    b["country_risk"] = pd.to_numeric(crc.replace("-", "0"), errors="raise").astype(int)

    # 7. 환율 변화
    b["fx_chg_30d"] = b.ccy_clean.map(lambda c: fx_ref.loc[FX_CODE[c], "chg_30d"])
    d30, d60 = ASOF - pd.Timedelta(days=30), ASOF - pd.Timedelta(days=60)
    r30, r60 = rate_on_or_before(fx_daily, d30), rate_on_or_before(fx_daily, d60)
    lag = {c: r30[col] / r60[col] - 1 for c, col in FX_DAILY_COL.items()}
    b["fx_chg_30d_lag30"] = b.ccy_clean.map(lag).round(4)

    b["late_30d"] = raw.late_30d
    out = b[OUT_COLS]

    # 검증
    assert len(out) == 150 and out.buyer_id.is_unique and list(out.columns) == OUT_COLS
    assert out.ccy_clean.nunique() == 4
    assert (out.late_30d.values == raw.late_30d.values).all()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    # 전·후 비교 보고서
    str_cells = {c: int(raw[c].map(lambda v: isinstance(v, str)).sum()) for c in ["ar_balance"] + AGING_RAW}
    aging_sum = sum(aging.values())
    mism_before = int(((amt - aging_sum).abs() > 1).sum())
    mism_after = int(((out.amt_num - aging_sum).abs() > 1).sum())
    used_d30, used_d60 = fx_daily.index[fx_daily.index <= d30][-1], fx_daily.index[fx_daily.index <= d60][-1]
    chk30 = {c: rate_on_or_before(fx_daily, ASOF)[col] / r30[col] - 1 for c, col in FX_DAILY_COL.items()}

    L = ["# 정제 전·후 비교 — buyers", "",
         f"- 입력: `{SRC.as_posix()}` (시트 buyers, 읽기만) · `{FX_DAILY.as_posix()}`",
         f"- 출력: `{OUT_CSV.as_posix()}` ({out.shape[0]}행 × {out.shape[1]}열)",
         "- 규칙: `workbench/day2/rules/정제규칙.md` 1–7칸 · 코드: `scripts/clean_buyers.py`", "",
         "## 1. 요약", "", "| 항목 | 전 | 후 |", "|---|---|---|",
         f"| 행 수 | {len(raw)} | {len(out)} |",
         f"| 통화 표기 종류 | {raw.currency.nunique()} ({', '.join(f'{k} {v}' for k, v in raw.currency.value_counts().items())}) | "
         f"{out.ccy_clean.nunique()} ({', '.join(f'{k} {v}' for k, v in out.ccy_clean.value_counts().items())}) |",
         f"| 금액 열의 문자열 셀 | {sum(str_cells.values())} ({', '.join(f'{k} {v}' for k, v in str_cells.items() if v)}) | 0 |",
         f"| 잔액 ≠ 에이징 합계(차이 > 1) | {mism_before} | {mism_after} |",
         f"| oecd_crc `-` | {int((crc == '-').sum())} (문자) | country_risk=0 · crc_unclassified=1: {int(out.crc_unclassified.sum())} |",
         f"| late_30d 분포 (0/1) | {(raw.late_30d == 0).sum()} / {raw.late_30d.sum()} | {(out.late_30d == 0).sum()} / {out.late_30d.sum()} |", "",
         "## 2. 단위 의심 (unit_flag=1)", "",
         "| buyer_id | 통화 | 원본 ar_balance | 환산 전 USD | 한도 USD | 수정 amt_num | 에이징 합계 | 수정 USD |", "|---|---|---|---|---|---|---|---|"]
    for i in out.index[out.unit_flag == 1]:
        L.append(f"| {out.buyer_id[i]} | {out.ccy_clean[i]} | `{raw.ar_balance[i]}` | {usd_before[i]:,.2f} | {raw.credit_limit_usd[i]:,} | "
                 f"{out.amt_num[i]:,.2f} | {aging_sum[i]:,.2f} | {out.ar_balance_usd[i]:,.2f} |")
    left = out.index[(out.amt_num - aging_sum).abs() > 1]
    L += ["", f"수정 뒤에도 잔액과 에이징 합계가 다른 행: "
          + (", ".join(f"{out.buyer_id[i]}({out.amt_num[i]:,.0f} vs {aging_sum[i]:,.0f})" for i in left) or "없음")
          + " — 규칙 2에 따라 그대로 둔다.", "",
          "## 3. 결측: 비율 4열 (규칙 3)", "",
          "| 열 | 계산 후 빈칸 | 채운 값(중위수) | 채운 수 | 채운 뒤 빈칸 |", "|---|---|---|---|---|"]
    for c in RATIOS:
        after = int(out[c].isna().sum())
        L.append(f"| {c} | {ratio_na_before[c]} | {medians[c]:.4f} | {ratio_na_before[c] - after} | {after} |")
    L += ["", f"- fin_missing=1: {int(out.fin_missing.sum())}행 · neg_equity=1: "
          f"{out.loc[out.neg_equity == 1, 'buyer_id'].tolist()} (debt_to_equity 빈칸 유지)",
          "- 채우지 않은 열의 빈칸: " + ", ".join(f"{c} {int(out[c].isna().sum())}" for c in
                                       ["pct_current", "pct_ar_31p", "pct_91plus", "avg_days_late", "late_ratio", "dpd_trend", "dispute_ratio"]),
          "  (잔액 0 → 비중 빈칸, 송장 0건 → 비율 빈칸, 3개월 DPD 한쪽 없음 → dpd_trend 빈칸)", "",
          "## 4. 환율 (규칙 7)", "",
          f"USD 환산: 원통화 금액 × (통화 KRW ÷ 단위) ÷ USD KRW. 기준일 {ASOF.date()}, `fx_at_ref` krw_close.", "",
          "| 통화 | krw_close | 단위 | 1단위 → USD | fx_chg_30d | 30일 전 환율 | 60일 전 환율 | fx_chg_30d_lag30 | 검산: 일별 30일 변화 |",
          "|---|---|---|---|---|---|---|---|---|"]
    for c, code in FX_CODE.items():
        col = FX_DAILY_COL[c]
        L.append(f"| {c} | {fx_ref.loc[code, 'krw_close']} | {FX_UNIT[c]} | {fx_ref.loc[code, 'krw_close'] / FX_UNIT[c] / usd_krw:.6f} | "
                 f"{fx_ref.loc[code, 'chg_30d']} | {r30[col]} | {r60[col]} | {lag[c]:.4f} | {chk30[c]:.4f} |")
    L += ["", f"- 30일 전({d30.date()}) → 실제 사용 {used_d30.date()} · 60일 전({d60.date()}) → 실제 사용 {used_d60.date()} (값이 없으면 직전 영업일)",
          "- '검산' 열은 일별 파일로 다시 계산한 기준일 30일 변화입니다. fx_chg_30d와 비교하는 용도입니다.", "",
          "## 5. 검증", "",
          "- 150행 · buyer_id 고유 · 첫 열 buyer_id · 마지막 열 late_30d · 열 순서 지정대로 → 통과",
          "- 통화 4종 → 통과 · late_30d가 원본과 행마다 같음 → 통과"]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"저장: {OUT_CSV} {out.shape} · {OUT_MD}")


if __name__ == "__main__":
    main()
