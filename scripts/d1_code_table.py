"""1일차: payment_terms_raw 표기 → 표준 결제조건 코드 7개 매핑표 만들기.

실행: uv run python scripts/d1_code_table.py
입력: data/day1/d1_buyers_raw.xlsx (읽기만 한다)
출력: workbench/day1/outputs/d1_code_table.csv (utf-8-sig)

규칙은 '어느 단어가 들어 있나'로만 정한다. 단어만으로 정할 수 없으면 '검토 필요'.
원래 표기는 앞뒤 공백 · 대소문자까지 원문 그대로 둔다(같은 뜻이라도 표기가 다르면 다른 행).
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
SRC = "data/day1/d1_buyers_raw.xlsx"
OUT = Path("workbench/day1/outputs/d1_code_table.csv")
REVIEW = "검토 필요"


def classify(raw: str) -> tuple[str, str, str]:
    """(표준 코드, 판단 근거, 확신)을 돌려준다. 규칙은 위에서부터 먼저 맞는 것을 쓴다."""
    t = raw.strip().upper()
    days = re.search(r"(\d+)\s*(?:DAYS?|D\b)", t)

    # 1) 한글 표기
    if t == "신용장 일람불":
        return "LC_SIGHT", "'신용장'(= L/C) + '일람불'(= at sight)", "높음"

    # 2) 신용장
    if re.search(r"\bL/?C\b", t):
        if "SIGHT" in t:
            return "LC_SIGHT", "'L/C' 또는 'LC' + 'at sight'", "높음"
        if "USANCE" in t:
            return "LC_USANCE", "'Usance L/C' + 기한 일수", "높음"
        if days:
            return "LC_USANCE", f"'L/C' + '{days.group(1)} days'(기한 있음) — 'usance' 단어는 없음", "낮음"
        return REVIEW, "'L/C'만 있고 일람불/기한 표시 없음", "낮음"

    # 3) 추심
    if re.fullmatch(r"D/?P\b.*", t) or "DOCUMENTS AGAINST PAYMENT" in t:
        return "DP", "'D/P' 또는 'DP'(지급인도)", "높음"
    if re.fullmatch(r"D/?A\b.*|DA\d+", t) or "DOCUMENTS AGAINST ACCEPTANCE" in t:
        return "DA", "'D/A' · 'DA' · 'Documents against acceptance'(인수인도)", "높음"

    # 4) 분할 송금(선수 + 잔금)
    if "%" in t and "ADVANCE" in t:
        if re.search(r"\b30\s*%.*\b70\s*%", t):
            return "TT_SPLIT_30_70", "'30% T/T advance' + '70% … after B/L'", "높음"
        return REVIEW, "선수 비율이 30/70이 아님(예: 10% 선수 + 90% O/A) — 7개 코드에 맞는 것이 없음", "낮음"
    if re.fullmatch(r"T/?T\s*30\s*[/:]\s*70", t):
        return "TT_SPLIT_30_70", "'T/T 30/70'(또는 30:70) 비율 표기 — 잔금 시점은 적혀 있지 않음", "낮음"

    # 5) 선수금
    if re.search(r"\bIN ADVANCE\b|BEFORE SHIPMENT", t):
        return "TT_ADV", "'in advance' 또는 'before shipment'(선적 전 송금)", "높음"

    # 6) 사후송금
    if re.search(r"\bO/?A\b|OA\d+|O/A\d+|OPEN (ACCOUNT|ACCT)", t):
        return "OA", "'O/A' · 'OA' · 'Open account'", "높음"
    if t.startswith("NET"):
        return "OA", "'Net N'(송장 후 N일 지급 = 사후송금)", "높음"
    if re.match(r"T/?T", t) and days:
        why = "'T/T' + 'N days after B/L'(선적 후 송금)" if "AFTER B/L" in t else "'T/T' + 'N days'(선적 후 N일 송금)"
        return "OA", why, "높음"

    # 7) 단어만으로는 못 정함
    if re.fullmatch(r"T/?T", t):
        return REVIEW, "'TT'만 있음 — 선수(TT_ADV)인지 사후(OA)인지 단어가 없음", "낮음"
    return REVIEW, "규칙에 맞는 단어 없음", "낮음"


raw = pd.read_excel(SRC, sheet_name="buyers", dtype=object)["payment_terms_raw"]
variants = raw.value_counts()
rows = []
for v, n in variants.items():
    code, why, conf = classify(v)
    rows.append({"원래 표기": v, "표준 코드": code, "판단 근거(어느 단어로)": why, "확신(높음/낮음)": conf, "_n": n})

order = ["TT_ADV", "TT_SPLIT_30_70", "LC_SIGHT", "LC_USANCE", "DP", "DA", "OA", REVIEW]
tbl = pd.DataFrame(rows)
tbl["_o"] = tbl["표준 코드"].map(order.index)
tbl["_k"] = tbl["원래 표기"].str.strip().str.upper()
tbl = tbl.sort_values(["_o", "_k", "원래 표기"]).reset_index(drop=True)

print("표기 종류:", len(tbl), "| 행 합계:", tbl._n.sum())
print(tbl.groupby("표준 코드", sort=False).agg(표기=("원래 표기", "size"), 행=("_n", "sum")).to_string())
print(tbl.groupby("확신(높음/낮음)").size().to_dict())
print(tbl[tbl["확신(높음/낮음)"] == "낮음"][["원래 표기", "표준 코드", "_n"]].to_string(index=False))

# 사전 payment_terms_map 과 대조 (참고용 — 내 표는 바꾸지 않는다)
m = pd.read_excel("data/data_dictionary.xlsx", sheet_name="payment_terms_map", header=2, dtype=str)
ref = dict(zip(m["raw_upper"], m["payment_method"]))
tbl["_ref"] = tbl["_k"].map(ref)
diff = tbl[tbl["_ref"].notna() & (tbl["_ref"] != tbl["표준 코드"])]
print("사전과 다른 표기:", diff[["원래 표기", "표준 코드", "_ref"]].values.tolist())
print("사전에 없는 표기:", tbl[tbl["_ref"].isna()][["원래 표기", "표준 코드"]].values.tolist())

if OUT.exists():
    sys.exit(f"{OUT} 이 이미 있습니다 — 덮어쓰지 않고 멈춥니다.")
tbl[["원래 표기", "표준 코드", "판단 근거(어느 단어로)", "확신(높음/낮음)"]].to_csv(OUT, index=False, encoding="utf-8-sig")
print("저장:", OUT)
