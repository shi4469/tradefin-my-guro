# 뉴스 채점 평가 — news_score_v1 vs 정답 20건

- 채점: `workbench/day2/outputs/news_scored.jsonl` (규칙 `workbench/day2/prompts/news_score_v1.md`, d2_news.csv 1–100행)
- 정답: `data/checkpoints/d2_news_answer.csv` (20건) · 맞춘 건수 n = 20
- 계산 코드: `scripts/eval_scores.py` (`uv run python scripts/eval_scores.py`)

## 지표

| 지표 | 값 | 계산식 |
|---|---|---|
| MAE | **0.40** | Σ\|pred − true\| / n = 8 / 20 |
| ±2 이내 비율 | **100%** | #(\|pred − true\| ≤ 2) / n = 20 / 20 |
| 라벨 일치율 | **95%** | #(label = label_true) / n = 19 / 20 |

차이 분포(|pred − true|): 0점 12건 · 1점 8건 · 방향: 정답보다 낮게 6건, 높게 2건

## 차이가 가장 큰 2건

> 최대 차이 1점이 8건으로 동점입니다. 동점은 라벨 불일치 → confidence 낮은 순 → news_id 순으로 골랐습니다.

| news_id | buyer | 내 점수 → 정답 | 라벨(내 → 정답) | 원문 (headline / body_short) | 이유 |
|---|---|---|---|---|---|
| N01339 | B032 | 4 → 5 | high → watch | "Nilora Water & Wastewater Authority warns margins will narrow on higher input costs" / "Management expects operating margin to fall by about 19 points this year." | "원가 상승·실적 둔화 전망"은 v1 척도의 5점(경계) 정의에 그대로 해당하는데, 마진 19포인트 하락의 '크기'를 보고 4점으로 한 칸 내렸다 — 척도의 사건 유형보다 숫자 크기를 더 무겁게 본 것이 원인. |
| N01314 | B088 | 4 → 3 | high → high | "Tareon Contracting LLC loses its largest customer contract" / "The contract accounted for about 5% of revenue." | '주요 고객 이탈'은 v1 척도의 3–4 구간에 명시된 사건인데, 본문의 '매출 약 5%'를 보고 덜 심각하다고 여겨 구간 안에서 덜 나쁜 쪽(4)을 골랐다 — 정답은 헤드라인의 '최대 고객'을 우선했다. |

## 20건 전체

| news_id | 내 점수 | 정답 | 차이 | 내 라벨 | 정답 라벨 | 라벨 일치 | confidence |
|---|---|---|---|---|---|---|---|
| N01383 | 7 | 7 | +0 | low | low | O | 0.85 |
| N01381 | 9 | 9 | +0 | low | low | O | 0.9 |
| N01374 | 2 | 2 | +0 | severe | severe | O | 0.8 |
| N01371 | 4 | 3 | +1 | high | high | O | 0.6 |
| N01361 | 7 | 8 | -1 | low | low | O | 0.85 |
| N01360 | 8 | 9 | -1 | low | low | O | 0.6 |
| N01357 | 7 | 7 | +0 | low | low | O | 0.6 |
| N01356 | 7 | 8 | -1 | low | low | O | 0.8 |
| N01354 | 0 | 0 | +0 | severe | severe | O | 0.85 |
| N01351 | 9 | 9 | +0 | low | low | O | 0.75 |
| N01347 | 9 | 10 | -1 | low | low | O | 0.85 |
| N01343 | 5 | 5 | +0 | watch | watch | O | 0.6 |
| N01339 | 4 | 5 | -1 | high | watch | X | 0.55 |
| N01334 | 5 | 5 | +0 | watch | watch | O | 0.75 |
| N01327 | 7 | 7 | +0 | low | low | O | 0.55 |
| N01321 | 7 | 8 | -1 | low | low | O | 0.85 |
| N01311 | 0 | 0 | +0 | severe | severe | O | 0.9 |
| N01312 | 7 | 7 | +0 | low | low | O | 0.55 |
| N01314 | 4 | 3 | +1 | high | high | O | 0.6 |
| N01295 | 7 | 7 | +0 | low | low | O | 0.6 |
