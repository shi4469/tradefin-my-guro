"""2일차: 바이어 특성 마무리 — 실습 A 정제 결과 + 연체 2열 + 뉴스 30일 특성 → d2_end_features.csv

입력 (모두 읽기만)
  workbench/day2/outputs/d2_buyers_clean.csv     실습 A 결과(150행, buyer_id … fx_chg_30d_lag30, late_30d)
  data/checkpoints/d2_start.xlsx                 buyer_features_raw(ref_date = 2026-08-31 행만) · fx_at_ref
  data/checkpoints/d2_news.csv                   뉴스 원문(news_id · buyer_id · date)
  workbench/day2/outputs/news_scored.jsonl       news_score_v1 채점(news_sent_0_10)

계산
  창: 기준일 2026-08-31, (2026-08-01, 2026-08-31]  → 08-02 ~ 08-31, 기사 date 기준
  news_cnt_30d        = 창 안 기사 수
  news_sent_0_10_30d  = 창 안 점수 평균      (기사 0건 → 5)
  news_sent_min_30d   = 창 안 점수 최솟값    (기사 0건 → 5, 평균과 같은 중립값)
  news_risk_30d       = 10 − news_sent_0_10_30d
  no_news_flag        = 기사 0건이면 1
  overdue_usd         = overdue_amount × krw_close[ccy] / 단위 / krw_close[USD]   (기준일 08-31 fx_at_ref, JPY는 100엔 단위)
  cum_dpd_days        = buyer_features_raw 값 그대로
  모두 buyer_id로 LEFT JOIN (왼쪽 = d2_buyers_clean.csv 150행)

결과: workbench/day2/outputs/d2_end_features.csv (32열, buyer_id 첫 열 · late_30d 끝 열)
실행: uv run python scripts/d2_end_features.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

CLEAN = Path("workbench/day2/outputs/d2_buyers_clean.csv")
START = Path("data/checkpoints/d2_start.xlsx")
NEWS = Path("data/checkpoints/d2_news.csv")
SCORED = Path("workbench/day2/outputs/news_scored.jsonl")
OUT = Path("workbench/day2/outputs/d2_end_features.csv")

ASOF = pd.Timestamp("2026-08-31")
WIN_START = pd.Timestamp("2026-08-01")      # 창 시작(이 날은 빼고) — (WIN_START, ASOF]
NO_NEWS_SENT = 5.0
FX_CODE = {"USD": "USD", "EUR": "EUR", "CNY": "CNY", "JPY": "JPY100"}   # fx_at_ref의 ccy 코드
FX_UNIT = {"USD": 1, "EUR": 1, "CNY": 1, "JPY": 100}                   # krw_close가 몇 단위당 원화인지
NEW_COLS = ["overdue_usd", "cum_dpd_days", "news_cnt_30d", "news_sent_0_10_30d",
            "news_sent_min_30d", "news_risk_30d", "no_news_flag"]
N_BUYERS = 150
N_COLS = 32


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    clean = pd.read_csv(CLEAN)
    base_cols = [c for c in clean.columns if c != "late_30d"]          # buyer_id … fx_chg_30d_lag30
    assert base_cols[0] == "buyer_id" and base_cols[-1] == "fx_chg_30d_lag30", base_cols

    # ---- 1) 연체 2열: buyer_features_raw(08-31) + 기준일 환율
    raw = pd.read_excel(START, sheet_name="buyer_features_raw")
    raw = raw[pd.to_datetime(raw["ref_date"]) == ASOF]
    assert raw["buyer_id"].is_unique, "buyer_features_raw(08-31)에 buyer_id 중복"
    fx = pd.read_excel(START, sheet_name="fx_at_ref")
    fx = fx[pd.to_datetime(fx["ref_date"]) == ASOF].set_index("ccy")["krw_close"]
    ccy = raw["overdue_ccy"].str.strip().str.upper()
    unknown = sorted(set(ccy) - set(FX_CODE))
    assert not unknown, f"환율 표에 없는 통화: {unknown}"
    krw = raw["overdue_amount"] * ccy.map(FX_CODE).map(fx) / ccy.map(FX_UNIT)
    overdue = pd.DataFrame({"buyer_id": raw["buyer_id"],
                            "overdue_usd": (krw / fx["USD"]).round(2),
                            "cum_dpd_days": raw["cum_dpd_days"]})

    # ---- 2) 뉴스 30일 특성
    news = pd.read_csv(NEWS, encoding="utf-8-sig", parse_dates=["date"])  # BOM이 있다
    scored = pd.DataFrame([json.loads(l) for l in SCORED.read_text(encoding="utf-8").splitlines()])
    assert scored["news_id"].is_unique, "news_scored.jsonl에 news_id 중복"
    in_win = news[(news["date"] > WIN_START) & (news["date"] <= ASOF)]
    win = in_win.merge(scored[["news_id", "news_sent_0_10"]], on="news_id", how="left")
    unscored = win.loc[win["news_sent_0_10"].isna(), "news_id"].tolist()
    assert not unscored, f"창 안인데 채점되지 않은 기사: {unscored}"

    agg = (win.groupby("buyer_id")["news_sent_0_10"]
              .agg(news_cnt_30d="count", news_sent_0_10_30d="mean", news_sent_min_30d="min")
              .reset_index())

    # ---- 3) LEFT JOIN + 뉴스 없는 바이어 채우기
    out = (clean[base_cols]
           .merge(overdue, on="buyer_id", how="left", validate="one_to_one")
           .merge(agg, on="buyer_id", how="left", validate="one_to_one"))
    no_news = out["news_cnt_30d"].isna()
    out["no_news_flag"] = no_news.astype(int)
    out["news_cnt_30d"] = out["news_cnt_30d"].fillna(0).astype(int)
    out["news_sent_0_10_30d"] = out["news_sent_0_10_30d"].fillna(NO_NEWS_SENT).round(4)
    out["news_sent_min_30d"] = out["news_sent_min_30d"].fillna(NO_NEWS_SENT).astype(int)
    out["news_risk_30d"] = (10 - out["news_sent_0_10_30d"]).round(4)
    out = out.merge(clean[["buyer_id", "late_30d"]], on="buyer_id", how="left", validate="one_to_one")
    out = out[base_cols + NEW_COLS + ["late_30d"]]

    # ---- 4) 검사 — 하나라도 어기면 저장하지 않는다
    used_dates = win["date"]
    checks = {
        "9월 기사 0건 (창에 쓴 기사 중 date > 2026-08-31)": int((used_dates > ASOF).sum()) == 0,
        "창 시작일(08-01) 기사 0건 사용": int((used_dates <= WIN_START).sum()) == 0,
        f"행 수 = {N_BUYERS}": len(out) == N_BUYERS,
        "buyer_id 중복 없음": out["buyer_id"].is_unique,
        f"열 수 = {N_COLS}": out.shape[1] == N_COLS,
        "첫 열 buyer_id · 끝 열 late_30d": out.columns[0] == "buyer_id" and out.columns[-1] == "late_30d",
        "새 열 결측 없음": not out[NEW_COLS].isna().any().any(),
        "모든 바이어에 08-31 연체 행 있음": out["overdue_usd"].notna().all(),
        "news_cnt 합 = 창 안 기사 수(150명 안의 기사만)":
            out["news_cnt_30d"].sum() == win["buyer_id"].isin(clean["buyer_id"]).sum(),
    }
    print("| 검사 | 결과 |")
    print("|---|---|")
    for name, ok in checks.items():
        print(f"| {name} | {'통과' if ok else '실패'} |")
    if not all(checks.values()):
        print("검사 실패 — 파일을 저장하지 않았습니다.")
        return 1

    out.to_csv(OUT, index=False, encoding="utf-8")
    print()
    print(f"창 ({WIN_START.date()}, {ASOF.date()}]: 기사 {len(win)}건 · 뉴스 있는 바이어 {int((~no_news).sum())}명 · "
          f"없는 바이어 {int(no_news.sum())}명")
    print(f"창 안 기사 중 150명 밖 바이어의 기사: {int((~win['buyer_id'].isin(clean['buyer_id'])).sum())}건")
    print(f"저장: {OUT} ({out.shape[0]}행 × {out.shape[1]}열)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
