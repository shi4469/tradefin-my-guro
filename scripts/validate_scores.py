"""2일차: 뉴스 채점 결과(news_scored.jsonl) 형식 검사 — workbench/day2/prompts/news_score_v1.md 규칙 기준.

검사 항목
  1. 줄 수가 100인가 (d2_news.csv 1–100행)
  2. news_sent_0_10이 0–10 정수인가 (bool · 실수 · 문자열은 위반)
  3. label이 점수 대역과 맞는가: 0–2 severe · 3–4 high · 5 watch · 6–10 low
  4. evidence가 같은 news_id의 원문 headline 또는 body_short 안에 글자 그대로 있는가
  (덧붙임) JSON으로 읽히는가, 키 7개가 있는가, news_id가 원문에 있는가, confidence가 0.0–1.0인가

채점 내용(점수가 맞는지)은 판단하지 않는다 — 형식과 원문 인용만 본다.
원본(data/)은 읽기만 한다. 위반이 있으면 종료 코드 1.
실행: uv run python scripts/validate_scores.py
"""
import csv
import json
import sys
from pathlib import Path

SRC = Path("data/checkpoints/d2_news.csv")
SCORED = Path("workbench/day2/outputs/news_scored.jsonl")
EXPECTED_LINES = 100
KEYS = ["news_id", "buyer_id", "date", "news_sent_0_10", "label", "evidence", "confidence"]


def band(score: int) -> str:
    if score <= 2:
        return "severe"
    if score <= 4:
        return "high"
    if score == 5:
        return "watch"
    return "low"


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows 터미널에서도 한글이 깨지지 않게
        stream.reconfigure(encoding="utf-8", errors="replace")

    # 원문: utf-8-sig — 파일 앞에 BOM이 있어 utf-8로 읽으면 첫 열 이름이 '﻿news_id'가 된다
    with SRC.open(encoding="utf-8-sig", newline="") as f:
        source = {r["news_id"]: r for r in csv.DictReader(f)}

    lines = SCORED.read_text(encoding="utf-8").splitlines()
    problems: list[tuple[int, str, str]] = []  # (줄 번호, news_id, 이유)

    if len(lines) != EXPECTED_LINES:
        problems.append((0, "-", f"줄 수 {len(lines)} ≠ {EXPECTED_LINES}"))

    for no, line in enumerate(lines, start=1):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            problems.append((no, "?", f"JSON으로 읽히지 않음 ({e.msg})"))
            continue
        nid = row.get("news_id", "?")

        missing = [k for k in KEYS if k not in row]
        if missing:
            problems.append((no, nid, f"키 없음: {missing}"))
            continue

        score = row["news_sent_0_10"]
        score_ok = isinstance(score, int) and not isinstance(score, bool) and 0 <= score <= 10
        if not score_ok:
            problems.append((no, nid, f"점수가 0–10 정수가 아님: {score!r}"))
        elif row["label"] != band(score):
            problems.append((no, nid, f"라벨 불일치: 점수 {score} → {band(score)} 이어야 하는데 {row['label']!r}"))

        conf = row["confidence"]
        if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not 0.0 <= conf <= 1.0:
            problems.append((no, nid, f"confidence가 0.0–1.0 숫자가 아님: {conf!r}"))

        src = source.get(nid)
        if src is None:
            problems.append((no, nid, "원문에 없는 news_id"))
            continue
        ev = row["evidence"]
        if not isinstance(ev, str) or not ev.strip():
            problems.append((no, nid, "evidence가 비어 있음"))
        elif ev not in src["headline"] and ev not in src["body_short"]:
            problems.append((no, nid, f"evidence가 원문에 그대로 없음: {ev!r}"))

    print(f"검사 파일: {SCORED} ({len(lines)}줄)")
    if not problems:
        print("위반 0건 — 모든 검사 통과")
        return 0
    print(f"위반 {len(problems)}건")
    print("| 줄 | news_id | 이유 |")
    print("|---|---|---|")
    for no, nid, why in problems:
        print(f"| {no or '-'} | {nid} | {why} |")
    return 1


if __name__ == "__main__":
    sys.exit(main())
