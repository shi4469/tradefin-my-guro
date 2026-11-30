"""1일차: d1_buyers_raw.xlsx 품질 진단 (읽기 전용 — 원본을 바꾸지 않고, 정제도 하지 않는다).

실행: uv run python scripts/d1_quality_check.py
출력: 콘솔에 진단 수치를 찍는다. 보고서(workbench/day1/outputs/d1_quality_report.md)의 숫자 근거.
행 번호(row)는 엑셀 행 번호(머리글 = 1행, 첫 데이터 = 2행)다.
"""
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
SRC = "data/day1/d1_buyers_raw.xlsx"
DICT = "data/data_dictionary.xlsx"
REF_DATE = pd.Timestamp("2026-09-30")

df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
df.insert(0, "row", df.index + 2)
cols = [c for c in df.columns if c != "row"]
print("shape", df[cols].shape)


def section(t):
    print(f"\n===== {t} =====")


# 1) 열별 기본 프로파일 -------------------------------------------------------
section("열별 프로파일")
for c in cols:
    s = df[c]
    types = s.map(lambda v: "NaN" if (isinstance(v, float) and pd.isna(v)) else type(v).__name__)
    strs = s[s.map(lambda v: isinstance(v, str))]
    ws = strs[strs != strs.str.strip()]
    print(f"{c}: 결측={s.isna().sum()} 고유={s.nunique()} 유형={types.value_counts().to_dict()} 앞뒤공백={len(ws)}")

# 2) 중복 -------------------------------------------------------------------
section("중복")
full = df[df[cols].duplicated(keep=False)]
print("완전 중복 행:", full[["row", "buyer_id"]].values.tolist())
dup_id = df[df.buyer_id.duplicated(keep=False)].sort_values(["buyer_id", "row"])
print(dup_id[["row", "buyer_id", "buyer_name"]].to_string(index=False))
rest = [c for c in cols if c != "buyer_name"]
print("buyer_name 빼고 같은 행 쌍:", df[rest].duplicated().sum())


def norm_name(x):
    return re.sub(r"[^a-z0-9]", "", str(x).lower())


nn = df.buyer_name.map(norm_name)
print("이름 정규화 후 중복 그룹:", df[nn.duplicated(keep=False)].groupby(nn)["buyer_id"].apply(lambda s: sorted(set(s))).tolist())
print("고유 buyer_id 수:", df.buyer_id.nunique())

# 3) 숫자처럼 보이는 글자 (숫자 열 안의 문자열) ------------------------------
section("숫자 열 안의 글자")
num_cols = ["ar_balance", "max_dpd_days", "overdue_amount", "pay_score", "oecd_crc",
            "revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025",
            "dso_fy2025", "op_margin_fy2025"]


def kind(v):
    t = v.strip()
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", t):
        return "천단위 쉼표"
    if re.fullmatch(r"(USD|US\$|EUR)\s?[\d,\.]+", t):
        return "통화기호+숫자"
    if re.fullmatch(r"[\d\.]+k", t, re.I):
        return "k 약식"
    if "약" in t or re.search(r"[만천]", t):
        return "한글 단위·어림"
    if re.fullmatch(r"\d+\s?(일|days?)", t):
        return "단위 붙음(일/days)"
    if t in {"-", "확인중"}:
        return "자리표시(-/확인중)"
    return "기타"


for c in num_cols:
    s = df[[isinstance(v, str) for v in df[c]]]
    if c == "oecd_crc":  # '-'는 사전상 정의된 코드라 개수만
        print(c, "문자열", s[c].value_counts().to_dict())
        continue
    for _, r in s.iterrows():
        print(c, r.row, r.buyer_id, repr(r[c]), kind(r[c]))
# float 소수 금액(센트 단위) — 다른 행은 모두 정수
for c in ["ar_balance", "overdue_amount"]:
    f = df[[isinstance(v, float) and not pd.isna(v) for v in df[c]]]
    print(c, "소수 금액:", f[["row", "buyer_id", c]].values.tolist())
print("dso int 행:", df[[isinstance(v, int) for v in df.dso_fy2025]][["row", "buyer_id", "dso_fy2025"]].values.tolist())

# 4) 날짜 형식 ---------------------------------------------------------------
section("since_date 형식")
pats = {
    "YYYY-MM-DD": r"\d{4}-\d{2}-\d{2}",
    "YYYY.M.D": r"\d{4}\.\d{1,2}\.\d{1,2}",
    "DD/MM/YYYY 또는 MM/DD/YYYY": r"\d{2}/\d{2}/\d{4}",
    "Mon D YYYY": r"[A-Z][a-z]{2} \d{1,2} \d{4}",
}


def date_fmt(v):
    for k, p in pats.items():
        if re.fullmatch(p, str(v).strip()):
            return k
    return "기타"


df["_fmt"] = df.since_date.map(date_fmt)
for k, g in df.groupby("_fmt"):
    print(k, len(g), g.since_date.head(3).tolist())
sl = df[df._fmt.str.contains("/")].since_date.str.split("/", expand=True).astype(int)
print("슬래시: 앞>12 =", (sl[0] > 12).sum(), "둘째>12 =", (sl[1] > 12).sum(),
      "둘 다 ≤12(모호) =", ((sl[0] <= 12) & (sl[1] <= 12)).sum())


def parse(v):
    f = date_fmt(v)
    if f.startswith("DD/MM"):
        return pd.to_datetime(v, format="%d/%m/%Y")
    if f == "YYYY.M.D":
        return pd.to_datetime(v, format="%Y.%m.%d")
    if f == "Mon D YYYY":
        return pd.to_datetime(v, format="%b %d %Y")
    return pd.to_datetime(v, format="%Y-%m-%d")


d = df.since_date.map(parse)
print("범위(슬래시=DD/MM 가정):", d.min().date(), "~", d.max().date(), "기준일 이후:", (d > REF_DATE).sum())

# 5) 범주 · 일관성 -----------------------------------------------------------
section("국가 표기 ↔ 코드")
for code, g in df.groupby("country_code"):
    print(code, g.country.value_counts().to_dict())
print(df.groupby("region")["country_code"].apply(lambda s: sorted(set(s))).to_string())

section("통화")
print(df.ar_currency.value_counts().to_dict())
print(pd.crosstab(df.country_code, df.ar_currency).to_string())

section("segment · buyer_type · industry")
print(pd.crosstab([df.segment, df.buyer_type], df.industry.fillna("<결측>")).to_string())
print("industry 결측 행:", df[df.industry.isna()][["row", "buyer_id", "segment", "buyer_type"]].values.tolist())

section("oecd_crc '-' 국가")
for code, g in df.groupby("country_code"):
    print(code, sorted(set(map(str, g.oecd_crc))))

section("결제조건")
pt = df.payment_terms_raw
print("원천 표기 종류:", pt.nunique(), "| 앞뒤공백 정리 후:", pt.str.strip().nunique(),
      "| 대소문자까지 무시:", pt.str.strip().str.lower().nunique())
# 사전의 payment_terms_map: 3행이 머리글, raw_upper(= TRIM·UPPER) 가 조회 키
m = pd.read_excel(DICT, sheet_name="payment_terms_map", header=2, dtype=str)
known = set(m["raw_upper"].dropna())
up = pt.str.strip().str.upper()
miss = sorted(set(up) - known)
print("map 표기 수:", len(known), "| TRIM·UPPER 후 원천 종류:", up.nunique(), "| map에 없는 표기:", len(miss), miss)
print("map에 없는 표기의 행 수:", up.isin(miss).sum())
print("TRIM·UPPER 후 상위:", up.value_counts().head(10).to_dict())


section("연체 관련 교차 점검")


def num(v):
    return v if isinstance(v, (int, float)) and not pd.isna(v) else None


a = df.ar_balance.map(num)
o = df.overdue_amount.map(num)
p = df.max_dpd_days.map(num)
both = a.notna() & o.notna()
print("overdue > ar_balance:", df[both & (o > a)][["row", "buyer_id", "ar_balance", "overdue_amount"]].values.tolist())
print("dpd>0 인데 overdue=0:", df[(p > 0) & (o == 0)][["row", "buyer_id", "max_dpd_days", "overdue_amount"]].values.tolist())
print("dpd=0 인데 overdue>0:", df[(p == 0) & (o > 0)][["row", "buyer_id", "max_dpd_days", "overdue_amount"]].values.tolist())
print("ar_balance=0 인데 overdue>0:", df[(a == 0) & (o > 0)][["row", "buyer_id"]].values.tolist())
print("ar_balance 상위 5:", df.assign(_a=a).nlargest(5, "_a")[["row", "buyer_id", "ar_balance", "ar_currency"]].values.tolist())
print("pay_score 범위:", df.pay_score.min(), df.pay_score.max(), "| 결측", df.pay_score.isna().sum())
print("pay_score 60 미만:", df[df.pay_score.map(lambda v: num(v) is not None and v < 60)][["row", "buyer_id", "pay_score"]].values.tolist())

section("재무 열")
fin = ["revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025", "op_margin_fy2025"]
nr = df.fin_summary_text.str.contains("not received")
print("'not received' 행:", nr.sum(), "| 그 행의 재무 5열 모두 결측:", df[nr][fin].isna().all(axis=1).sum())
print("'not disclosed' 언급 행:", df.fin_summary_text.str.contains("not disclosed").sum())
print("재무 결측 패턴(수령 행만):", df[~nr][fin].isna().sum().to_dict())
for c in fin:
    v = pd.to_numeric(df[c], errors="coerce")
    print(c, "min", v.min(), "max", v.max(), "음수", (v < 0).sum())
neg_de = df[pd.to_numeric(df.debt_to_equity_fy2025, errors="coerce") < 0]
print("D/E 음수:", neg_de[["row", "buyer_id", "debt_to_equity_fy2025"]].values.tolist(),
      "| 요약문 'equity is negative':", df.fin_summary_text.str.contains("equity is negative").sum())

# 요약문 숫자 ↔ 열 숫자 대조
rev_txt = df.fin_summary_text.str.extract(r"USD ([\d\.]+)M")[0].astype(float)
rev_col = pd.to_numeric(df.revenue_usd_fy2025, errors="coerce") / 1e6
mis = df[rev_txt.notna() & rev_col.notna() & ((rev_txt - rev_col).abs() > 0.051)]
print("매출 요약문≠열:", mis[["row", "buyer_id"]].values.tolist())
print("요약문에 매출 있는데 열 결측:", df[rev_txt.notna() & rev_col.isna()][["row", "buyer_id"]].values.tolist())
om_txt = df.fin_summary_text.str.extract(r"(?:operating margin |operating loss \()(-?[\d\.]+)%")[0].astype(float) / 100
om_col = pd.to_numeric(df.op_margin_fy2025, errors="coerce")
mis = df[om_txt.notna() & om_col.notna() & ((om_txt - om_col).abs() > 0.0006)]
print("영업이익률 요약문≠열:", mis[["row", "buyer_id", "op_margin_fy2025"]].values.tolist())
print("요약문에 이익률 있는데 열 결측:", df[om_txt.notna() & om_col.isna()][["row", "buyer_id"]].values.tolist())
