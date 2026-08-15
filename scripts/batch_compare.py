"""
규칙 기반 vs LLM 기반 광고 텍스트 추출 — 정답률 비교표

배경: "이번 주 실행 계획서"의 핵심 산출물 #2("정확도 비교표")이자 지도교수 피드백 3
("기존 방식보다 정답률이 높다는 걸 숫자로 증명해라")에 대응하는 스크립트. 아무도
만들지 않은 상태였고, scripts/evaluate_text_extractor.py에서 이미 만든 정답셋
인프라(dataset/raw/listings.csv의 구조화 필드를 정답으로 사용)를 그대로 재사용해서
진주영님의 backend/app/services/llm_extractor.py만 추가로 채점한다.

⚠️ 중요 — 실행 전에 알아야 할 것:
  scripts/evaluate_text_extractor.py의 기존 결과(docs/results/text-extractor-baseline-report.md)에
  따르면, 우리가 수집한 ad_text_excerpt(직방 상세페이지의 짧은 마케팅 문구)에는
  면적·층수·사용승인일 숫자가 애초에 들어있지 않다. 정규식이든 LLM이든, 텍스트에
  없는 값을 만들어낼 수는 없다(만들어내면 그게 바로 환각이라 가드레일 위반).
  따라서 이 비교도 "0% vs 0%"로 나올 가능성이 높다 — 이는 LLM 성능 문제가 아니라
  입력 텍스트의 정보량 문제다. 만약 실제 서비스가 더 긴 광고 원문(예: '더보기' 확장
  텍스트)을 사용한다면 그 텍스트로 다시 측정해야 의미 있는 비교가 된다.

실행:
  cd 프로젝트 루트
  export GEMINI_API_KEY=...   (또는 backend/.env에 설정)
  python scripts/batch_compare.py

GEMINI_API_KEY가 없으면 LLM 호출은 건너뛰고 규칙 기반 결과만 출력한다(API 비용 방지).

출력:
  docs/results/regex-vs-llm-comparison.md
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.services.comparison import extract_listing_fields  # noqa: E402

from generate_synthetic_eval_set import LISTINGS_CSV, _canonical_main_use, _parse_floor  # noqa: E402

REPORT_MD = ROOT / "docs" / "results" / "regex-vs-llm-comparison.md"

FIELDS = ["exclusive_area_m2", "floor", "approval_date", "main_use"]


def _load_listings() -> list[dict[str, Any]]:
    with open(LISTINGS_CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _ground_truth(row: dict[str, Any]) -> dict[str, Any]:
    """evaluate_text_extractor.py와 동일한 정답 — 앱의 구조화 정보 화면에서
    별도로 캡처한 값(ad_text_excerpt와는 다른 소스)."""
    floor, _ = _parse_floor(row["claimed_floor"])
    return {
        "exclusive_area_m2": float(row["claimed_area_exclusive_m2"]),
        "floor": floor,
        "approval_date": row["claimed_built_date"],
        "main_use": _canonical_main_use(row["building_type"]),
    }


def _score(extracted: dict[str, Any], truth: dict[str, Any]) -> dict[str, dict[str, bool]]:
    result = {}
    for field in FIELDS:
        found = field in extracted and extracted[field] is not None
        correct = found and extracted[field] == truth[field]
        result[field] = {"found": found, "correct": correct}
    return result


def run() -> None:
    rows = _load_listings()
    gemini_available = bool(os.environ.get("GEMINI_API_KEY"))

    if gemini_available:
        from app.services.llm_extractor import extract_with_llm
    else:
        extract_with_llm = None

    rule_results = []
    llm_results = []
    llm_errors = 0

    for row in rows:
        text = row["ad_text_excerpt"]
        truth = _ground_truth(row)

        try:
            rule_extracted = extract_listing_fields(text)
        except (TypeError, ValueError):
            rule_extracted = {}
        rule_results.append(_score(rule_extracted, truth))

        if gemini_available:
            try:
                llm_extracted = extract_with_llm(text)
            except Exception:
                llm_extracted = {}
                llm_errors += 1
            llm_results.append(_score(llm_extracted, truth))

    write_report(rows, rule_results, llm_results if gemini_available else None, llm_errors)
    print(f"[완료] {len(rows)}건 비교 -> {REPORT_MD}")
    if not gemini_available:
        print("[안내] GEMINI_API_KEY가 없어 LLM 호출은 건너뛰었습니다. 규칙 기반 결과만 리포트에 포함됩니다.")


def write_report(
    rows: list[dict[str, Any]],
    rule_results: list[dict[str, dict[str, bool]]],
    llm_results: list[dict[str, dict[str, bool]]] | None,
    llm_errors: int,
) -> None:
    total = len(rows)

    lines = [
        "# 규칙 기반 vs LLM 기반 광고 텍스트 추출 — 정답률 비교표",
        "",
        "규칙 기반: `app.services.comparison.extract_listing_fields` (조현호)  ",
        "LLM 기반: `app.services.llm_extractor.extract_with_llm` (진주영, Gemini)  ",
        f"평가 대상: `dataset/raw/listings.csv`의 실제 수집 광고 문구 `ad_text_excerpt` {total}건  ",
        "정답: 같은 매물을 앱의 구조화 정보 화면에서 별도로 캡처한 값",
        "",
    ]

    if llm_results is None:
        lines += [
            "## ⚠️ LLM 결과 없음",
            "",
            "GEMINI_API_KEY가 설정되지 않아 LLM 호출을 건너뛰었습니다. 아래는 규칙 기반",
            "결과만 포함합니다. 비교표를 완성하려면 GEMINI_API_KEY를 설정하고 다시",
            "실행해주세요.",
            "",
        ]

    lines += ["## 필드별 정답률", ""]

    if llm_results is not None:
        lines.append("| 필드 | 규칙 기반 | LLM 기반 | 차이 |")
        lines.append("| --- | --- | --- | --- |")
        for field in FIELDS:
            rule_correct = sum(r[field]["correct"] for r in rule_results)
            llm_correct = sum(r[field]["correct"] for r in llm_results)
            rule_pct = rule_correct / total * 100
            llm_pct = llm_correct / total * 100
            diff = llm_pct - rule_pct
            sign = "+" if diff >= 0 else ""
            lines.append(
                f"| {field} | {rule_correct}/{total} ({rule_pct:.1f}%) | "
                f"{llm_correct}/{total} ({llm_pct:.1f}%) | {sign}{diff:.1f}%p |"
            )
        if llm_errors:
            lines.append("")
            lines.append(f"LLM 호출 실패(예외 발생): {llm_errors}건 — 규칙 기반으로 자동 폴백되는 케이스에 해당")
    else:
        lines.append("| 필드 | 규칙 기반 |")
        lines.append("| --- | --- |")
        for field in FIELDS:
            rule_correct = sum(r[field]["correct"] for r in rule_results)
            rule_pct = rule_correct / total * 100
            lines.append(f"| {field} | {rule_correct}/{total} ({rule_pct:.1f}%) |")

    lines += [
        "",
        "## 해석",
        "",
        "이 비교는 `docs/results/text-extractor-baseline-report.md`의 결론과 이어진다:",
        "우리가 수집한 `ad_text_excerpt`(직방 상세페이지의 짧은 마케팅 문구)에는 면적·",
        "층수·사용승인일 정보가 원문에 없는 경우가 대부분이다. 정규식이든 LLM이든",
        "텍스트에 없는 값을 만들어내면 안 되므로(가드레일: 환각 방지), 두 방식 모두",
        "낮은 정답률이 나오는 것이 오히려 정상이다. 이 결과가 낮게 나온다면 LLM의",
        "결함이 아니라 **입력 텍스트 자체에 정보가 없다는 것**으로 해석해야 하며,",
        "실제 서비스에서 더 풍부한 광고 원문(예: '더보기' 확장 텍스트)을 입력으로",
        "쓸 수 있다면 그 텍스트로 재측정이 필요하다.",
        "",
        "LLM의 실질적 강점은 이 4개 필드(구조화 UI로 이미 제공되는 값)가 아니라,",
        "과장 표현·명시의무 누락 같은 정성적 신호 탐지에 있다는 것이 기존 결론이며,",
        "이 비교표는 그 결론을 반박하지 않고 뒷받침하는 근거로 함께 제시해야 한다.",
    ]

    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    run()
