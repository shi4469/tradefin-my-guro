# Halden Industrial Supplies Ltd. — 대금 지급 위험 신호 점검 (가상 기업 · 교육용)

| 항목 | 내용 |
|---|---|
| 원문 | `data/day1/reports/halden_fictional_annual_report.md` (FY2026: 2025-07-01 ~ 2026-06-30) |
| 관점 | 수출기업 신용관리 분석가 — 이 바이어에게 **60일 O/A(사후송금)** 로 수출할 때의 대금 회수 위험 |
| 정보 기준일 | 감사보고서일 2026-09-24. 그 뒤의 상황(약정 재협상·추가 waiver 등)은 **확인 필요** |
| 비율 계산 코드 | `scripts/d1_halden_ratios.py` (`uv run python scripts/d1_halden_ratios.py`) |
| 결정 | 이 문서는 판단 보조 자료이며, 거래 여부는 사람이 결정한다 |

---

## 1. 체크리스트 8개 유형 점검 결과

| # | 유형 | 해당 여부 | 심각도 |
|---|---|---|---|
| 1 | 계속기업 불확실성 | 있음 | 상 |
| 2 | 유동성 부족 | 있음 | 상 |
| 3 | 차입 약정 위반 | 있음 | 상 |
| 4 | 차입 만기 | 있음 | 상 |
| 5 | 매출 감소·영업손실 | 있음 | 중 |
| 6 | 자본잠식 | **명시되지 않음** | — |
| 7 | 결제조건 변경 | 있음 | 상 |
| 8 | 구조조정 | **명시되지 않음** | — |

## 2. 위험 신호 표

| 유형 | 신호 | 원문 인용 | 위치 | 심각도 |
|---|---|---|---|---|
| 1. 계속기업 불확실성 | 감사인이 계속기업 관련 중요한 불확실성을 강조 | "these events or conditions, along with the other matters set out in note 2, indicate that a material uncertainty exists that may cast significant doubt on the Company's ability to continue as a going concern." | [H5] p.14 | 상 |
| 1. 계속기업 불확실성 | 이사회 전망도 은행 한도 갱신·EBITDA 약정 충족·공급사 결제조건 유지를 **모두 전제** | "The forecasts assume that the revolving credit facility, which expires on 31 March 2027, is renewed on similar terms, that the Company meets the minimum EBITDA covenant at 31 December 2026 and that current supplier payment terms are maintained." | [H8] Note 2, p.21 | 상 |
| 2. 유동성 부족 | 기본 시나리오(£4.0m 증자 반영 후)에서도 최저 여유자금이 £0.9m, 시점은 2026년 11월 | "In the base case the Company operates within its facilities, with minimum headroom of £0.9 million in November 2026." | [H8] Note 2, p.21 | 상 |
| 2. 유동성 부족 | 공급자금융 한도가 £10.0m → £3.0m로 축소. 확정된 공급자금융 잔액은 £7.6m | "Following its annual review, the bank reduced the programme limit from £10.0 million to £3.0 million with effect from 1 August 2026." | [H8] Note 16, p.31 | 상 |
| 2. 유동성 부족 | 현금 £2,860k → £1,140k로 감소 (재무상태표 "Cash and cash equivalents \| 1,140 \| 2,860") | "Cash and cash equivalents \| 1,140 \| 2,860" | [H7] p.19 | 중 |
| 3. 차입 약정 위반 | 2026-03-31 레버리지 약정 미충족(순차입금/EBITDA 3.0배 이하) | "The Company did not meet the leverage covenant (net debt to EBITDA of not more than 3.0 times) at the 31 March 2026 test date." | [H8] Note 15, p.30 | 상 |
| 3. 차입 약정 위반 | waiver 조건: 한도 축소·가산금리 인상·최저 EBITDA £2.5m 약정. FY2026 EBITDA는 £1.1m | "(i) the facility limit was reduced from £15.0 million to £11.0 million; (ii) the margin increased from 2.25% to 3.75% over SONIA; (iii) until the facility is refinanced, the leverage covenant is replaced by a minimum EBITDA covenant of £2.5 million for the twelve months to 31 December 2026" | [H8] Note 15, p.30 | 상 |
| 3. 차입 약정 위반 | 매출이 기본 시나리오보다 5%만 낮아도 2026-12-31 약정 미충족 | "In a reasonably possible downside scenario, in which revenue is 5% below the base case, the Company would not meet the minimum EBITDA covenant at 31 December 2026 and would require a further waiver from the bank." | [H8] Note 2, p.21 | 상 |
| 4. 차입 만기 | 회전한도(RCF) 2027-03-31 만기, 갱신 조건 미합의 → 차입금이 유동부채로 재분류 | "the Company's revolving credit facility, of which £8.4 million was drawn at 30 June 2026, expires on 31 March 2027, that terms for its renewal had not been agreed at the date of this report" | [H5] p.14 | 상 |
| 4. 차입 만기 | 은행 담보가 전 자산에 설정 — 무담보 상거래채권자(수출기업)는 후순위 | "is secured by a fixed and floating charge over all of the Company's assets." | [H8] Note 15, p.30 | 중 |
| 5. 매출 감소·영업손실 | 매출 7.0% 감소, 영업이익 → 영업손실 전환 | "Revenue was £86.4 million (2025: £93.0 million), a decrease of 7.0%" / "we reported an operating loss of £0.9 million (2025: operating profit of £3.5 million)." | [H1] p.3 | 중 |
| 5. 매출 감소·영업손실 | 매출총이익률 하락(가격경쟁·달러 매입원가) | "Gross margin was 20.4% (2025: 23.0%), reflecting price competition and the higher cost of US dollar-denominated purchases." | [H1] p.3 | 중 |
| 6. 자본잠식 | **명시되지 않음** — 순자산 £21,110k로 양(+), 자본금 £2,000k 대비 잠식 없음. 다만 당기순손실로 자본 7.7% 감소 | "**Net assets** \| 21,110 \| 22,880" | [H7] p.19 | — |
| 7. 결제조건 변경 | 아시아 공급사 결제기간 60일 → 90일 연장, 신용장(L/C) → O/A 전환 — **수출기업 입장에서 가장 직접적인 신호** | "extending standard payment terms from 60 to 90 days from the bill of lading date and replacing documentary letters of credit with open account terms for suppliers representing approximately 35% of our purchases. Creditor days increased to 88 (2025: 62)." | [H3] p.5 | 상 |
| 7. 결제조건 변경 | 공급사는 공급자금융(조기지급)을 전제로 결제기간 연장에 동의 → 한도 축소로 그 전제가 흔들림 | "Certain suppliers agreed to extended payment terms on the basis that early payment would be available under the programme." | [H8] Note 16, p.31 | 상 |
| 7. 결제조건 변경 | 최대 고객이 90일 결제로 전환 → 회수 지연(매출채권회전일 59 → 79일) | "mainly reflecting the move of our largest customer to 90-day payment terms from January 2026" | [H3] p.5 | 중 |
| 8. 구조조정 | **명시되지 않음** — 인원 감축·사업장 폐쇄·채무 재조정 언급 없음. 비용 조치는 추상적 표현만 있음(관리비는 오히려 증가: £11,870k → £12,310k) | "We have taken decisive action on costs and working capital" | [H1] p.3 | — |

### 체크리스트 밖 추가 신호

| 신호 | 원문 인용 | 위치 | 심각도 |
|---|---|---|---|
| 고객 집중도 상승 (최대 고객 31%, 상위 3사 52%) | "Our largest customer accounted for 31% of revenue (2025: 24%) and our three largest customers for 52% (2025: 44%)." | [H4] p.7 | 중 |
| 60일 초과 연체 매출채권 약 2.9배 증가 | "Trade receivables more than 60 days past due were £2.6 million (2025: £0.9 million)." | [H8] Note 13, p.28 | 중 |
| 영업현금흐름 대부분이 운전자본(공급사 결제 지연) 효과 — 이를 빼면 약 −£2.5m | "Net cash generated from operating activities was £1.9 million (2025: £4.6 million), of which working capital initiatives contributed £4.4 million." | [H3] p.5 | 상 |
| 공급사 결제조건 변화가 유동성 위험임을 회사 스스로 인정 | "Changes to the payment terms or to the availability of credit offered by our suppliers could affect our liquidity." | [H4] p.7 | 중 |

## 3. 주요 비율 (계산식 · 코드: `scripts/d1_halden_ratios.py`)

| 지표 | 계산식 (£'000) | FY2026 | FY2025 |
|---|---|---:|---:|
| 매출 증감률 | (86,420 − 92,950) / 92,950 | −7.0% | — |
| 매출총이익률 | 17,630 / 86,420 | 20.4% | 23.0% |
| 유동비율 | 40,500 / 28,920 | 1.40배 | 2.37배 |
| 당좌비율 | (40,500 − 19,450) / 28,920 | 0.73배 | 1.16배 |
| 현금비율 | 1,140 / 28,920 | 0.04배 | 0.17배 |
| 자기자본비율 | 21,110 / 55,180 | 38.3% | 41.9% |
| 부채비율 | 34,070 / 21,110 | 161.4% | 138.9% |
| 순차입금(리스 제외) | 8,370 − 1,140 | 7,230 | 6,140 |
| 순차입금/EBITDA | 7.23 / 1.1 (£m) | 6.6배 (약정 3.0배) | 1.1배 |
| EBITDA/금융비용 | 1,100 / 1,240 | 0.89배 | 5.61배 |
| 매출채권회전일 | 18,700 / 86,420 × 365 | 79일 | 59일 |
| 매입채무회전일 | 16,580 / 68,790 × 365 | 88일 | 62일 |
| 최저 EBITDA 약정 부족분 | 2.5 − 1.1 (£m) | £1.4m | — |
| RCF 미사용 한도 | 11.0 − 8.4 (£m) | £2.6m | — |
| 공급자금융 새 한도 초과분 | 7.6 − 3.0 (£m) | £4.6m | — |
| 60일 초과 연체 비중 | 2.6 / (18.7 + 0.4) (£m, 총액 기준 근사) | 13.6% | 5.9% |

> 주: EBITDA/금융비용, 순차입금/EBITDA는 원문 KPI의 EBITDA(£m, 반올림값)를 사용했다. 연체 비중의 분모(총매출채권 = 순액 + 손실충당금)는 반올림값 기반 근사치다.

## 4. 안심 요소 표

| 안심 요소 | 원문 인용 | 위치 | 한계 |
|---|---|---|---|
| 모회사 £4.0m 현금 증자 완료 | "On 5 September 2026, Altmoor Holdings Ltd, the Company's parent company, subscribed £4.0 million in cash for 4,000,000 new ordinary shares of £1 each. The proceeds were received on that date and will be used for working capital." | [H8] Note 24, p.34 | 증자를 반영한 기본 시나리오에서도 최저 여유자금은 £0.9m |
| 은행이 3·6월 약정 위반을 면제(waiver) | "On 12 May 2026 the bank agreed to waive the covenant breach for the March and June 2026 test dates" | [H3] p.5 | 한도 축소·금리 인상·더 까다로운 EBITDA 약정이 대가 |
| 감사의견은 적정(비변형) | "Our opinion is not modified in respect of this matter." | [H5] p.14 | 계속기업 불확실성 강조 문단이 함께 있음 |
| 순자산이 양(+), 자본잠식 없음 | "**Net assets** \| 21,110 \| 22,880" | [H7] p.19 | 자산 중 재고·매출채권 비중이 크고 은행 담보로 잡혀 있음 |
| 자기 매출채권의 91%가 신용보험으로 보호, 손상차손 소액 | "At 30 June 2026, 91% of gross trade receivables (2025: 89%) were covered by trade credit insurance with Arcbridge Credit Insurance Ltd." | [H8] Note 13, p.28 | Halden의 회수를 보호할 뿐, **수출기업의 Halden 앞 채권은 보호하지 않음** |
| 영업현금흐름은 양(+) | "Net cash generated from operating activities was £1.9 million (2025: £4.6 million)" | [H3] p.5 | 운전자본 효과 £4.4m를 빼면 음(−) |
| 이사회는 한도 갱신을 합리적으로 기대 | "The directors nevertheless have a reasonable expectation that the facility will be renewed" | [H8] Note 2, p.21 | 경영진 기대일 뿐 합의된 조건 없음 |

## 5. 60일 O/A 관점의 시점 점검 (참고)

| 일자 | 사건 (원문) | O/A 채권과의 관계 |
|---|---|---|
| 2026-08-01 | 공급자금융 한도 £10.0m → £3.0m (Note 16) | 공급사 조기지급 축소 → 공급사들의 결제기간 단축 요구 가능 |
| 2026-11 | 기본 시나리오 최저 여유자금 £0.9m (Note 2) | 오늘(2026-11-30) 기준 이미 가장 빠듯한 구간 |
| 2026-12-31 | 최저 EBITDA £2.5m 약정 테스트 (Note 15) | 지금 선적분의 만기(B/L 후 60일 ≈ 2027-01 말) 이전에 테스트 도래 |
| 2027-03-31 | RCF 만기, 갱신 조건 미합의 (Note 15) | 2027-01 말 이후 선적분은 만기가 RCF 만기 이후로 넘어감 |

> 감사보고서일(2026-09-24) 이후의 약정 충족 여부·갱신 협상 결과·추가 waiver 여부는 원문에 없으므로 **확인 필요**.

## 6. 세 줄 요약

1. 감사인이 **계속기업 중요한 불확실성**을 강조했고, 은행 차입은 **약정 위반(waiver로 유예) + 2027-03-31 만기·갱신 미합의**로 생존이 은행 결정에 달려 있다.
2. 유동성은 **£4.0m 증자 후에도 최저 여유 £0.9m(2026-11)** 로 빠듯하며, 공급사 결제를 60→90일로 늦추고 L/C를 O/A로 바꿔 버텨 왔는데 **공급자금융 한도가 £10m→£3m로 줄어** 그 버팀목이 약해졌다.
3. 60일 O/A는 2026-12-31 약정 테스트와 2027-03-31 만기를 가로지르므로 **무보험 O/A 연장은 위험이 크다**. 수출보험 인수 가능 여부·한도 축소·L/C 또는 선수금 전환 같은 보완책 검토가 필요하며, 최종 결정은 사람이 한다.
