"""1일차 A-2: Halden(가상) 연차보고서 재무 비율 계산.

원문: data/day1/reports/halden_fictional_annual_report.md
단위: 재무표 £'000, 본문 £m. 숫자는 원문 [H2]·[H3]·[H6]·[H7]·[H8]에서 옮겼다.
실행: uv run python scripts/d1_halden_ratios.py
"""

# [H6] 손익계산서 (£'000)
pl = {
    2026: dict(revenue=86_420, cogs=68_790, gross=17_630, op=-920, fin=1_240, net=-1_770),
    2025: dict(revenue=92_950, cogs=71_570, gross=21_380, op=3_500, fin=980, net=1_890),
}
# [H7] 재무상태표 (£'000)
bs = {
    2026: dict(inv=19_450, ar=18_700, cash=1_140, ca=40_500, cl=28_920, ta=55_180,
               tl=34_070, eq=21_110, ap=16_580, bank=8_370),
    2025: dict(inv=19_860, ar=14_940, cash=2_860, ca=39_000, cl=16_450, ta=54_650,
               tl=31_770, eq=22_880, ap=12_160, bank=9_000),
}
# [H2] EBITDA (£m), [H3] 영업현금흐름 (£m)
ebitda = {2026: 1.1, 2025: 5.5}
ocf_2026, wc_contrib_2026 = 1.9, 4.4

rows = []
for y in (2026, 2025):
    p, b = pl[y], bs[y]
    nd = b["bank"] - b["cash"]
    rows.append({
        "연도": y,
        "매출총이익률 %": p["gross"] / p["revenue"] * 100,
        "유동비율 (유동자산/유동부채)": b["ca"] / b["cl"],
        "당좌비율 ((유동자산-재고)/유동부채)": (b["ca"] - b["inv"]) / b["cl"],
        "현금비율 (현금/유동부채)": b["cash"] / b["cl"],
        "자기자본비율 % (자본/총자산)": b["eq"] / b["ta"] * 100,
        "부채비율 % (총부채/자본)": b["tl"] / b["eq"] * 100,
        "순차입금 £'000 (차입금-현금)": nd,
        "순차입금/EBITDA (배)": nd / 1000 / ebitda[y],
        "EBITDA/금융비용 (배)": ebitda[y] * 1000 / p["fin"],
        "매출채권회전일 (매출채권/매출x365)": b["ar"] / p["revenue"] * 365,
        "매입채무회전일 (매입채무/매출원가x365)": b["ap"] / p["cogs"] * 365,
    })

print("매출 증감률 %:", round((pl[2026]["revenue"] - pl[2025]["revenue"]) / pl[2025]["revenue"] * 100, 2))
for r in rows:
    print(f"\n[{r.pop('연도')}]")
    for k, v in r.items():
        print(f"  {k}: {v:,.2f}")

print("\n[기타 2026]")
print("  운전자본 효과 제외 영업현금흐름 £m (1.9 - 4.4):", round(ocf_2026 - wc_contrib_2026, 1))
print("  EBITDA 약정(2.5) 대비 FY2026 EBITDA 부족분 £m (2.5 - 1.1):", round(2.5 - ebitda[2026], 1))
print("  한도 축소 후 RCF 미사용 한도 £m (11.0 - 8.4):", round(11.0 - 8.4, 1))
print("  공급자금융 확정액 대비 새 한도 초과분 £m (7.6 - 3.0):", round(7.6 - 3.0, 1))
print("  60일 초과 연체 비중 % (2.6 / (18.7+0.4)):", round(2.6 / (18.7 + 0.4) * 100, 1))
print("  60일 초과 연체 비중 2025 % (0.9 / (14.94+0.3)):", round(0.9 / (14.94 + 0.3) * 100, 1))
print("  자본 감소율 % ((22,880-21,110)/22,880):", round((22_880 - 21_110) / 22_880 * 100, 1))
