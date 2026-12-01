"""2일차: 뉴스 채점(news_scored.jsonl)을 정답 20건(d2_news_answer.csv)과 비교한다.

지표 (n = 정답과 news_id가 맞는 건수)
  MAE        = Σ|pred − true| / n
  ±2 이내    = #(|pred − true| ≤ 2) / n
  라벨 일치율 = #(label == label_true) / n
차이가 가장 큰 2건: |차이| 큰 순 → 라벨 불일치 먼저 → confidence 낮은 순 → news_id 순.

원본(data/)은 읽기만 한다. 결과: workbench/day2/outputs/eval.md
실행: uv run python scripts/eval_scores.py
"""
import csv
import json
import sys
from pathlib import Path

NEWS = Path("data/checkpoints/d2_news.csv")
ANSWER = Path("data/checkpoints/d2_news_answer.csv")
SCORED = Path("workbench/day2/outputs/news_scored.jsonl")
OUT = Path("workbench/day2/outputs/eval.md")
PROMPT = "workbench/day2/prompts/news_score_v1.md"

# 상위 2건의 '이유' 한 줄 — 사람이 원문과 규칙을 읽고 쓴 해석(계산 결과가 아님). 없으면 '확인 필요'.
REASONS = {
    "N01339": "\"원가 상승·실적 둔화 전망\"은 v1 척도의 5점(경계) 정의에 그대로 해당하는데, 마진 19포인트 하락의 '크기'를 보고 4점으로 한 칸 내렸다 — 척도의 사건 유형보다 숫자 크기를 더 무겁게 본 것이 원인.",
    "N01314": "'주요 고객 이탈'은 v1 척도의 3–4 구간에 명시된 사건인데, 본문의 '매출 약 5%'를 보고 덜 심각하다고 여겨 구간 안에서 덜 나쁜 쪽(4)을 골랐다 — 정답은 헤드라인의 '최대 고객'을 우선했다.",
}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    with NEWS.open(encoding="utf-8-sig", newline="") as f:      # BOM이 있다
        news = {r["news_id"]: r for r in csv.DictReader(f)}
    with ANSWER.open(encoding="utf-8-sig", newline="") as f:
        answer = list(csv.DictReader(f))
    pred = {}
    for line in SCORED.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        pred[r["news_id"]] = r

    rows, missing = [], []
    for a in answer:
        p = pred.get(a["news_id"])
        if p is None:
            missing.append(a["news_id"])
            continue
        t, s = int(a["news_sent_0_10_true"]), int(p["news_sent_0_10"])
        rows.append({
            "news_id": a["news_id"], "buyer_id": p["buyer_id"], "pred": s, "true": t,
            "diff": s - t, "abs": abs(s - t), "label": p["label"], "label_true": a["label_true"],
            "label_ok": p["label"] == a["label_true"], "conf": p["confidence"],
            "evidence": p["evidence"], "note": a["note_ko"],
        })

    n = len(rows)
    sum_abs = sum(r["abs"] for r in rows)
    within2 = sum(r["abs"] <= 2 for r in rows)
    label_ok = sum(r["label_ok"] for r in rows)
    mae = sum_abs / n

    top = sorted(rows, key=lambda r: (-r["abs"], r["label_ok"], r["conf"], r["news_id"]))[:2]
    tied = sum(r["abs"] == top[0]["abs"] for r in rows)

    md = []
    md.append("# 뉴스 채점 평가 — news_score_v1 vs 정답 20건\n")
    md.append(f"- 채점: `{SCORED.as_posix()}` (규칙 `{PROMPT}`, d2_news.csv 1–100행)")
    md.append(f"- 정답: `{ANSWER.as_posix()}` ({len(answer)}건) · 맞춘 건수 n = {n}"
              + (f" · 채점 결과에 없는 정답 {len(missing)}건: {', '.join(missing)}" if missing else ""))
    md.append("- 계산 코드: `scripts/eval_scores.py` (`uv run python scripts/eval_scores.py`)\n")

    md.append("## 지표\n")
    md.append("| 지표 | 값 | 계산식 |")
    md.append("|---|---|---|")
    md.append(f"| MAE | **{mae:.2f}** | Σ\\|pred − true\\| / n = {sum_abs} / {n} |")
    md.append(f"| ±2 이내 비율 | **{within2 / n:.0%}** | #(\\|pred − true\\| ≤ 2) / n = {within2} / {n} |")
    md.append(f"| 라벨 일치율 | **{label_ok / n:.0%}** | #(label = label_true) / n = {label_ok} / {n} |")
    md.append("")
    dist = {d: sum(r["abs"] == d for r in rows) for d in sorted({r["abs"] for r in rows})}
    md.append("차이 분포(|pred − true|): " + " · ".join(f"{d}점 {c}건" for d, c in dist.items())
              + f" · 방향: 정답보다 낮게 {sum(r['diff'] < 0 for r in rows)}건, 높게 {sum(r['diff'] > 0 for r in rows)}건\n")

    md.append("## 차이가 가장 큰 2건\n")
    if tied > 2:
        md.append(f"> 최대 차이 {top[0]['abs']}점이 {tied}건으로 동점입니다. "
                  "동점은 라벨 불일치 → confidence 낮은 순 → news_id 순으로 골랐습니다.\n")
    md.append("| news_id | buyer | 내 점수 → 정답 | 라벨(내 → 정답) | 원문 (headline / body_short) | 이유 |")
    md.append("|---|---|---|---|---|---|")
    for r in top:
        src = news[r["news_id"]]
        reason = REASONS.get(r["news_id"], "확인 필요")
        md.append(f"| {r['news_id']} | {r['buyer_id']} | {r['pred']} → {r['true']} | {r['label']} → {r['label_true']} | "
                  f"\"{src['headline']}\" / \"{src['body_short']}\" | {reason} |")
    md.append("")

    md.append("## 20건 전체\n")
    md.append("| news_id | 내 점수 | 정답 | 차이 | 내 라벨 | 정답 라벨 | 라벨 일치 | confidence |")
    md.append("|---|---|---|---|---|---|---|---|")
    for r in rows:
        md.append(f"| {r['news_id']} | {r['pred']} | {r['true']} | {r['diff']:+d} | {r['label']} | {r['label_true']} | "
                  f"{'O' if r['label_ok'] else 'X'} | {r['conf']} |")
    md.append("")

    OUT.write_text("\n".join(md), encoding="utf-8")
    print(f"MAE {mae:.2f} ({sum_abs}/{n}) · ±2 이내 {within2}/{n} · 라벨 일치 {label_ok}/{n}")
    print("상위 2건:", ", ".join(f"{r['news_id']}({r['pred']}→{r['true']})" for r in top), f"· 최대 차이 동점 {tied}건")
    print(f"저장: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
