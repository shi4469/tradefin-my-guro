"""1일차: 품질 진단(d1_quality_report.md) 결과를 반영해 분석용 바이어 표를 메모리에서 만든다.

사용: from scripts.d1_clean_buyers import build_analysis_table  (노트북 d1_eda.ipynb)
단독 실행: uv run python scripts/d1_clean_buyers.py  → 정리 결과 요약만 출력한다.
입력(읽기만): data/day1/d1_buyers_raw.xlsx, workbench/day1/outputs/d1_code_table.csv
출력: 없음. 파일을 쓰지 않는다(원본 · 사본 모두 그대로).

정리 규칙 (진단 보고서 번호)
 R1 중복  : buyer_id가 같은 행은 첫 행만 남긴다 (B047 · B094 · B114 → 153행 → 150행)        [요약 1, 2-1]
 R2 연체일: '90일' · '381 days'는 숫자만 남긴다. '-' · '확인중'은 결측 + dpd_note='확인 필요'  [2-2]
           연체 바이어 = max_dpd_days > 0. 연체일 결측이면 is_overdue도 결측(비율 분모에서 뺀다)
 R3 결제방식: payment_terms_raw 원문(공백 · 대소문자 그대로)을 d1_code_table.csv에 맞춰 표준 코드로.
           코드표에서 '검토 필요'인 표기는 그대로 '검토 필요'로 둔다(추측해서 코드를 붙이지 않음)  [요약 4, 2-4]
 R4 국가  : 집계 키는 country_code. 표시용 국가명은 코드에서 다시 붙인다(오타 · 별칭 무시)       [요약 6]
 R5 금액  : ar_balance · overdue_amount의 'USD 10,070' · '72,360' · '49.2k' · '약 11만9천'을 숫자로.
           'k' · '약' 표기는 amount_estimated=True                                               [2-2]
 R6 통화  : usd · US$ → USD, € → EUR, ¥ → JPY(확인 필요 — 일본 바이어 2행에만 쓰임)              [요약 5]
 R7 거래시작일: 형식별 명시 포맷으로 파싱. 슬래시형은 DD/MM/YYYY, 둘 다 12 이하면 since_date_ambiguous  [2-3]
 R8 oecd_crc: '-'(분류 대상 아님)는 결측 숫자 + oecd_not_classified=True. 0으로 바꾸지 않는다       [1]
"""
import re
import sys
from pathlib import Path

import pandas as pd

SRC = "data/day1/d1_buyers_raw.xlsx"
CODE_TABLE = "workbench/day1/outputs/d1_code_table.csv"
REVIEW = "검토 필요"

COUNTRY_KO = {
    "ARE": "아랍에미리트", "BRA": "브라질", "CHN": "중국", "DEU": "독일", "EGY": "이집트",
    "GBR": "영국", "IDN": "인도네시아", "IND": "인도", "JPN": "일본", "MEX": "멕시코",
    "MYS": "말레이시아", "NGA": "나이지리아", "NLD": "네덜란드", "POL": "폴란드",
    "SAU": "사우디아라비아", "THA": "태국", "TUR": "튀르키예", "TWN": "대만",
    "USA": "미국", "VNM": "베트남",
}
CURRENCY = {"USD": "USD", "US$": "USD", "EUR": "EUR", "€": "EUR", "JPY": "JPY", "¥": "JPY", "CNY": "CNY"}


def parse_dpd(v):
    """(연체일 숫자 또는 NA, 메모). R2."""
    if isinstance(v, (int, float)) and not pd.isna(v):
        return int(v), ""
    m = re.fullmatch(r"\s*(\d+)\s*(일|days?)\s*", str(v))
    if m:
        return int(m.group(1)), f"원문 '{v}'에서 숫자만"
    return pd.NA, "확인 필요"


def parse_amount(v):
    """(금액 또는 NA, 어림 여부). R5."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return pd.NA, False
    if isinstance(v, (int, float)):
        return float(v), False
    t = str(v).strip()
    t = re.sub(r"^(USD|US\$|EUR)\s*", "", t)
    if re.fullmatch(r"-?[\d,]+(\.\d+)?", t):
        return float(t.replace(",", "")), False
    m = re.fullmatch(r"([\d.]+)\s*k", t, re.I)
    if m:
        return float(m.group(1)) * 1_000, True
    m = re.fullmatch(r"약\s*(?:(\d+)만)?\s*(?:(\d+)천)?", t)
    if m and any(m.groups()):
        return float(int(m.group(1) or 0) * 10_000 + int(m.group(2) or 0) * 1_000), True
    return pd.NA, False


def parse_since(v):
    """(날짜, 일/월 모호 여부). R7."""
    t = str(v).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        return pd.to_datetime(t, format="%Y-%m-%d"), False
    if re.fullmatch(r"\d{4}\.\d{1,2}\.\d{1,2}", t):
        return pd.to_datetime(t, format="%Y.%m.%d"), False
    if re.fullmatch(r"[A-Z][a-z]{2} \d{1,2} \d{4}", t):
        return pd.to_datetime(t, format="%b %d %Y"), False
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", t):
        d, m, _ = map(int, t.split("/"))
        return pd.to_datetime(t, format="%d/%m/%Y"), (d <= 12 and m <= 12)
    return pd.NaT, False


def build_analysis_table(src: str = SRC, code_table: str = CODE_TABLE) -> pd.DataFrame:
    """원본을 읽어 분석용 표(바이어 1곳 = 1행)를 돌려준다. 파일은 쓰지 않는다."""
    raw = pd.read_excel(src, sheet_name="buyers", dtype=object)
    raw.insert(0, "excel_row", raw.index + 2)

    # R1 중복
    df = raw.drop_duplicates(subset="buyer_id", keep="first").reset_index(drop=True).copy()

    # R2 연체일
    dpd = df["max_dpd_days"].map(parse_dpd)
    df["max_dpd_days_raw"] = df["max_dpd_days"].astype(str)
    df["max_dpd_days"] = pd.array([x[0] for x in dpd], dtype="Int64")
    df["dpd_note"] = [x[1] for x in dpd]
    df["is_overdue"] = (df["max_dpd_days"] > 0).astype("boolean")  # 결측이면 결측 그대로

    # R3 결제방식
    ct = pd.read_csv(code_table, encoding="utf-8-sig", keep_default_na=False)
    code_map = dict(zip(ct["원래 표기"], ct["표준 코드"]))
    df["payment_method"] = df["payment_terms_raw"].map(code_map)
    unmapped = df.loc[df["payment_method"].isna(), "payment_terms_raw"].tolist()
    if unmapped:
        raise ValueError(f"코드표에 없는 결제조건 표기: {unmapped!r} — d1_code_table.csv 를 먼저 보완")

    # R4 국가
    df["country_raw"] = df["country"]
    df["country"] = df["country_code"].map(COUNTRY_KO)

    # R5 금액
    for c in ["ar_balance", "overdue_amount"]:
        parsed = df[c].map(parse_amount)
        df[f"{c}_raw"] = df[c]
        df[c] = pd.array([x[0] for x in parsed], dtype="Float64")
        df[f"{c}_estimated"] = [x[1] for x in parsed]
    df["amount_estimated"] = df["ar_balance_estimated"] | df["overdue_amount_estimated"]
    df = df.drop(columns=["ar_balance_estimated", "overdue_amount_estimated"])

    # R6 통화
    df["ar_currency_raw"] = df["ar_currency"]
    df["ar_currency"] = df["ar_currency"].str.strip().str.upper().map(lambda x: CURRENCY.get(x, x))
    df["currency_check"] = df["ar_currency_raw"].eq("¥")

    # R7 거래 시작일
    since = df["since_date"].map(parse_since)
    df["since_date_raw"] = df["since_date"]
    df["since_date"] = pd.to_datetime([x[0] for x in since])
    df["since_date_ambiguous"] = [x[1] for x in since]

    # R8 oecd_crc
    df["oecd_not_classified"] = df["oecd_crc"].astype(str).str.strip().eq("-")
    df["oecd_crc"] = pd.to_numeric(df["oecd_crc"].where(~df["oecd_not_classified"]), errors="coerce").astype("Int64")

    # 숫자 열 형식 통일
    for c in ["pay_score"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    for c in ["revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025", "op_margin_fy2025"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Float64")
    return df


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t = build_analysis_table()
    print("행:", len(t), "| 고유 buyer_id:", t.buyer_id.nunique())
    print("연체일 확인 필요:", t.loc[t.dpd_note == "확인 필요", ["buyer_id", "max_dpd_days_raw"]].values.tolist())
    print("연체 바이어:", int(t.is_overdue.sum()), "/ 연체일 아는 바이어", int(t.is_overdue.notna().sum()))
    print(t.payment_method.value_counts().to_dict())
    print("금액 변환 실패:", t.loc[t.ar_balance.isna() & t.ar_balance_raw.notna(), "ar_balance_raw"].tolist(),
          t.loc[t.overdue_amount.isna() & t.overdue_amount_raw.notna(), "overdue_amount_raw"].tolist())
