# buyers 시트 진단 — `data/checkpoints/d2_start.xlsx`

- 행 × 열: 150 × 28 · buyer_id 중복: 0건
- 원본은 읽기만 했고 수정하지 않았다. 계산 코드: `scripts/d2_buyers_diagnose.py`

## 1. 열별 타입 · 결측 · 표기 종류

| 열 | pandas 타입 | 셀 타입 | 결측 | 고유값 수 | 표기(상위) |
|---|---|---|---|---|---|
| buyer_id | str | str 150 | 0 | 150 | (다양) |
| country_code | str | str 150 | 0 | 20 | (다양) |
| region | str | str 150 | 0 | 6 | `동남아·남아` 38, `동아시아` 29, `북미·중남미` 28, `서유럽` 23, `중동·아프리카` 19, `중동부유럽` 13 |
| payment_method | str | str 150 | 0 | 7 | `OA` 88, `DA` 24, `TT_ADV` 12, `LC_SIGHT` 10, `TT_SPLIT_30_70` 8, `DP` 4, `LC_USANCE` 4 |
| oecd_crc | object | int 93, str 57 | 0 | 6 | `-` 57, `3` 40, `2` 35, `6` 7, `5` 7, `4` 4 |
| currency | str | str 150 | 0 | 9 | `USD` 81, `EUR` 18, `US$` 15, `usd` 14, `JPY` 8, `CNY` 5, `euro` 5, `RMB` 2, `yen` 2 |
| ar_balance | object | int 140, str 9, float 1 | 0 | 100 | (다양) |
| ar_current | object | int 148, str 2 | 0 | 92 | (다양) |
| ar_1_30 | object | int 148, str 2 | 0 | 19 | (다양) |
| ar_31_60 | float64 | float 150 | 0 | 8 | `0.0` 143, `21007.68` 1, `4270.0` 1, `8720.0` 1, `9640.0` 1, `3580.0` 1, `4710.0` 1, `38190.0` 1 |
| ar_61_90 | int64 | int 150 | 0 | 2 | `0` 149, `2610` 1 |
| ar_91p | int64 | int 150 | 0 | 5 | `0` 146, `13330` 1, `65000` 1, `2200` 1, `33520` 1 |
| max_dpd | int64 | int 150 | 0 | 22 | (다양) |
| avg_days_late_12m | float64 | float 139 | 11 | 73 | (다양) |
| invoices_12m | int64 | int 150 | 0 | 33 | (다양) |
| late_invoices_12m | int64 | int 150 | 0 | 14 | (다양) |
| dispute_cnt_12m | int64 | int 150 | 0 | 9 | `0` 57, `1` 35, `2` 19, `3` 14, `4` 9, `6` 7, `7` 4, `5` 4, `10` 1 |
| avg_dpd_last3m | float64 | float 117 | 33 | 49 | (다양) |
| avg_dpd_prev3m | float64 | float 108 | 42 | 46 | (다양) |
| current_assets | float64 | float 132 | 18 | 132 | (다양) |
| current_liabilities | float64 | float 111 | 39 | 111 | (다양) |
| total_liabilities | float64 | float 132 | 18 | 132 | (다양) |
| equity | float64 | float 116 | 34 | 116 | (다양) |
| accounts_receivable | float64 | float 111 | 39 | 111 | (다양) |
| revenue | float64 | float 132 | 18 | 132 | (다양) |
| operating_income | float64 | float 113 | 37 | 112 | (다양) |
| credit_limit_usd | int64 | int 150 | 0 | 19 | (다양) |
| late_30d | int64 | int 150 | 0 | 2 | `0` 137, `1` 13 |

## 2. 숫자 열에 섞인 문자열 · 비정수

| 열 | buyer_id | 원본 값 |
|---|---|---|
| ar_balance | B005 | `' 195900 '` |
| ar_balance | B009 | `'CNY 317,000'` |
| ar_balance | B015 | `'7,680'` |
| ar_balance | B029 | `60187.68` |
| ar_balance | B034 | `'200,520'` |
| ar_balance | B043 | `'155,200 CNY'` |
| ar_balance | B083 | `'2,200'` |
| ar_balance | B086 | `'EUR 143,620'` |
| ar_balance | B114 | `' 1458000 '` |
| ar_balance | B141 | `'47.0k'` |
| ar_current | B076 | `'51,970'` |
| ar_current | B091 | `'7,980'` |
| ar_1_30 | B008 | `'6,850'` |
| ar_1_30 | B072 | `'8,320'` |

## 3. ar_balance ≠ 구간 합계 (ar_current+ar_1_30+ar_31_60+ar_61_90+ar_91p)

| buyer_id | currency | 원본 ar_balance | 숫자 변환 | 구간 합계 | 차이 |
|---|---|---|---|---|---|
| B072 | euro | `8320000` | 8,320,000 | 8,320.00 | 8,311,680.00 |
| B141 | EUR | `47.0k` | 47,000 | 47,030.00 | -30.00 |

## 4. 기타 점검

| 점검 | 결과 |
|---|---|
| currency 표기 | `USD` 81, `EUR` 18, `US$` 15, `usd` 14, `JPY` 8, `CNY` 5, `euro` 5, `RMB` 2, `yen` 2 |
| oecd_crc `-` | 57건 · 국가 ['DEU', 'GBR', 'JPN', 'NLD', 'POL', 'USA'] |
| invoices_12m=0 | 11건 · 그중 avg_days_late_12m 결측 11건 |
| avg_dpd_last3m / prev3m 결측 | 33 / 42건 (송장 0건 11개 포함) |
| 재무 7열 전부 결측 | 18건 · 일부 결측 54건 |
| equity < 0 | ['B013', 'B048'] |
| operating_income < 0 | 19건 |
| max_dpd > 200 | [['B044', 325], ['B071', 239], ['B083', 275], ['B147', 351]] |
| late_30d=0 & max_dpd≥30 | 7건 |
| late_30d=1 & max_dpd<30 | 9건 (정의 확인 필요) |
| late_invoices > invoices | 0건 |
| 잔액 > 한도×3 (통화 미환산) | 18건 — JPY·CNY 등은 환산 전 비교 불가 |
