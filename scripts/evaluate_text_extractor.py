"""
정규식 기반 텍스트 추출기(listing_extractor.py) 실측 성능 측정

배경: 팀 회의에서 "LLM으로 광고 텍스트를 구조화 추출하면 정규식보다 나을 것"이라는
가설이 나왔다. 이 가설을 검증하려면 먼저 "정규식이 지금 실제로 얼마나 잘 하는지"
기준선(baseline)이 있어야 한다. 이 스크립트는 우리가 실제로 수집한 34건의 광고
문구(ad_text_excerpt)에 extract_listing_fields()를 돌려서 그 기준선을 측정한다.

이후 LLM 추출기가 붙으면, 같은 34건에 대해 이 스크립트와 동일한 방식으로 채점해서
"정규식 대비 LLM 정답률"을 숫자로 비교하면 된다 (진주영님 피드백 3 대응).

실행:
  cd 프로젝트 루트
  python scripts/evaluate_text_extractor.py

출력:
  docs/results/text-extractor-baseline-report.md
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))  # backend/app/services/... 를 app.services...로 임포트하기 위함

from app.services.comparison import extract_listing_fields  # noqa: E402

from generate_synthetic_eval_set import LISTINGS_CSV, _canonical_main_use, _parse_floor  # noqa: E402

REPORT_MD = ROOT / "docs" / "results" / "text-extractor-baseline-report.md"

FIELDS = ["exclusive_area_m2", "floor", "approval_date", "main_use"]


def _load_listings() -> list[dict[str, Any]]:
    with open(LISTINGS_CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _ground_truth(row: dict[str, Any]) -> dict[str, Any]:
    """우리가 앱의 구조화된 정보 화면에서 별도로 수집해둔 값 — ad_text_excerpt와는
    다른 소스(캡처)에서 온 값이라, '광고 문구만 보고 이 값을 복원할 수 있는가'를
    공정하게 테스트하는 정답으로 쓸 수 있다."""
    floor, _ = _parse_floor(row["claimed_floor"])
    return {
        "exclusive_area_m2": float(row["claimed_area_exclusive_m2"]),
        "floor": floor,
        "approval_date": row["claimed_built_date"],
        "main_use": _canonical_main_use(row["building_type"]),
    }


def evaluate() -> list[dict[str, Any]]:
    rows = _load_listings()
    results = []
    for row in rows:
        text = row["ad_text_excerpt"]
        truth = _ground_truth(row)
        try:
            extracted = extract_listing_fields(text)
        except (TypeError, ValueError):
            extracted = {}

        field_results = {}
        for field in FIELDS:
            found = field in extracted
            correct = found and extracted[field] == truth[field]
            field_results[field] = {"found": found, "correct": correct}

        results.append(
            {
                "listing_id": row["listing_id"],
                "ad_text_excerpt": text,
                "extracted": extracted,
                "truth": truth,
                "field_results": field_results,
            }
        )
    return results


def write_report(results: list[dict[str, Any]]) -> None:
    total = len(results)

    lines = [
        "# 텍스트 추출기(정규식) 실측 성능 — LLM 비교용 기준선",
        "",
        "대상: `comparison.extract_listing_fields()` (조현호)  ",
        f"입력: `dataset/raw/listings.csv`의 실제 수집 광고 문구 `ad_text_excerpt` {total}건  ",
        "정답: 같은 매물을 앱의 '매물 정보' 구조화 화면에서 별도로 캡처한 값",
        "  (광고 문구와는 다른 소스 — 문구만 보고 복원 가능한지 공정하게 테스트)",
        "",
        "## 필드별 추출률 · 정답률",
        "",
        "| 필드 | 추출 시도(값 찾음) | 추출 성공률 | 찾은 것 중 정답률 |",
        "| --- | --- | --- | --- |",
    ]

    for field in FIELDS:
        found = sum(r["field_results"][field]["found"] for r in results)
        correct = sum(r["field_results"][field]["correct"] for r in results)
        found_rate = found / total * 100
        precision = (correct / found * 100) if found else 0.0
        lines.append(f"| {field} | {found}/{total} | {found_rate:.1f}% | {precision:.1f}% |")

    lines += [
        "",
        "## 해석",
        "",
    ]

    total_found = sum(
        r["field_results"][f]["found"] for r in results for f in FIELDS
    )
    if total_found == 0:
        lines += [
            "**4개 필드 모두 추출 시도 0건.** 원인은 정규식 품질이 아니라 입력 데이터",
            "자체에 있다 — 우리가 캡처한 `ad_text_excerpt`(직방 상세페이지의 짧은",
            "마케팅 문구, 예: \"정남향o 리모델링o 깔끔내부o\")에는 면적·층수·사용승인일",
            "숫자가 원래 들어있지 않는다. 이 값들은 같은 화면의 **별도 구조화 UI",
            "요소**(굵은 글씨 \"전용 23.14m²\" 등)에 있고, 우리는 그걸 이미 구조화된",
            "형태로 직접 수집해뒀다(따로 파싱이 필요 없었음).",
            "",
            "**결론 — LLM을 어디에 써야 하는지가 명확해진다:**",
            "면적/층수/사용승인일처럼 이미 구조화 UI로 제공되는 값은 애초에 텍스트",
            "추출(정규식이든 LLM이든)이 필요 없다 — 우리 파이프라인처럼 구조화 필드를",
            "그대로 읽으면 된다. LLM이 실제로 값을 더하는 지점은 **자유 텍스트에만",
            "있는 질적 신호** — 과장 표현(\"역세권\", \"신축급\"), 명시의무 누락(향 표시",
            "없음), 책임회피 문구(\"실제와 다를 수 있음\") 같은, 애초에 구조화된 값으로",
            "존재하지 않는 것들이다. 즉 LLM 도입의 정당화 근거는 '숫자 재추출'이 아니라",
            "'정성적 텍스트 신호 탐지'로 좁혀야 한다 — 길유림님의 명시의무·과장표현",
            "축과 정확히 일치.",
        ]
    else:
        lines.append(
            "일부 필드는 광고 문구에서 직접 추출됨 — 필드별 정답률을 LLM 추출기와"
            " 동일 조건(같은 34건)으로 비교하면 된다."
        )

    lines += [
        "",
        "## 케이스 예시 (추출 결과 없음)",
        "",
        "| listing_id | ad_text_excerpt |",
        "| --- | --- |",
    ]
    for r in results[:5]:
        lines.append(f"| {r['listing_id']} | {r['ad_text_excerpt']} |")

    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    results = evaluate()
    write_report(results)
    print(f"[완료] {len(results)}건 평가 완료 -> {REPORT_MD}")


if __name__ == "__main__":
    main()
