"""
합성 라벨(Synthetic Ground Truth) 평가셋 생성 + 대조 엔진 정확도 측정

배경 (7/27 지도교수 면담):
  "허위매물 확정 라벨"은 실제로 구할 수 없고(공개 데이터 없음), 임의로 붙이면
  명예훼손 리스크가 있다. 대신 우리가 수집한 실제 매물(dataset/raw/listings.csv)의
  표시값을 "정답(장부값)"으로 가정하고, 여기에 실제 허위매물 유형(면적 부풀리기·
  층수 오기재·신축 과장)을 우리가 알고 있는 크기만큼 인위적으로 주입해 "광고값"을
  만든다. 라벨(무엇을 얼마나 틀리게 했는지)을 우리가 만들었으므로 100% 정확히 안다.

이 스크립트는:
  1. listings.csv의 34건을 "장부값(ledger_data)"으로 취급
  2. 각 건마다 (a) 왜곡 없는 "정상" 케이스 1개 + (b) 면적/층수/사용승인일 왜곡
     케이스 각 1개, 총 4개의 평가 케이스를 만든다
  3. 조현호님의 실제 comparison.compare_listing_with_ledger()를 그대로 호출해서
     "우리가 주입한 정답"과 "엔진이 실제로 낸 결과"를 비교, 정확도를 계산한다

실행:
  cd 프로젝트 루트
  python scripts/generate_synthetic_eval_set.py

출력:
  - dataset/eval/synthetic_eval_set.csv   (케이스별 상세, 원본 주소 포함 — gitignore됨)
  - docs/results/synthetic-eval-report.md (집계 결과만, 공유용)

참고: 대조 엔진(comparison 패키지)은 backend/app/services/comparison/에 있다
(구 위치 comparison/ 은 진주영님이 backend/app/services/ 하위로 이동시킴,
2026-07-28 "대조 엔진을 app/services 하위로 이동" 커밋). 아래 sys.path 설정은
그 위치를 기준으로 한다.
"""
from __future__ import annotations

import csv
import random
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))  # backend/app/services/... 를 app.services...로 임포트하기 위함

from app.services.comparison import compare_listing_with_ledger  # noqa: E402

LISTINGS_CSV = ROOT / "dataset" / "raw" / "listings.csv"
EVAL_CSV = ROOT / "dataset" / "eval" / "synthetic_eval_set.csv"
REPORT_MD = ROOT / "docs" / "results" / "synthetic-eval-report.md"

random.seed(42)  # 재현성 — 팀 누가 돌려도 같은 결과가 나오게

# comparison/listing_extractor.py의 MAIN_USE_ALIASES와 동일한 축약 규칙.
# 우리 listings.csv의 building_type 표기를 조현호님 파이프라인이 쓰는
# 표준 카테고리로 맞춘다.
MAIN_USE_CANONICAL = {
    "오피스텔": "오피스텔",
    "다가구주택": "다가구주택",
    "다세대주택": "공동주택",
    "다세대주택(도시형생활주택-원룸형)": "공동주택",
    "도시형생활주택": "공동주택",
    "공동주택(도시형생활주택)": "공동주택",
    "공동주택": "공동주택",
    "단독주택": "단독주택",
    "상가주택": "단독주택",
    "주택": "단독주택",
    "생활숙박시설": "숙박시설",
}


def _canonical_main_use(building_type: str) -> str:
    if building_type in MAIN_USE_CANONICAL:
        return MAIN_USE_CANONICAL[building_type]
    if "근린생활시설" in building_type or building_type == "근생":
        return "근린생활시설"
    return building_type


def _parse_floor(floor_text: str) -> tuple[int | None, int | None]:
    """'단일동 2층/4층' -> (2, 4). '반지하/3층' -> (0, 3). 못 읽으면 (None, None)."""
    numbers = [int(n) for n in re.findall(r"(\d+)층", floor_text)]
    if "반지하" in floor_text:
        if len(numbers) >= 1:
            return 0, numbers[-1]
        return 0, None
    if len(numbers) >= 2:
        return numbers[0], numbers[1]
    if len(numbers) == 1:
        return numbers[0], None
    return None, None


def _load_listings() -> list[dict[str, Any]]:
    with open(LISTINGS_CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _build_ledger_data(row: dict[str, Any]) -> dict[str, Any]:
    """우리 수집 데이터의 표시값을 '정답(장부값)'으로 취급해서 ledger_data를 만든다."""
    floor, total_floors = _parse_floor(row["claimed_floor"])
    ledger: dict[str, Any] = {
        "exclusive_area_m2": float(row["claimed_area_exclusive_m2"]),
        "approval_date": row["claimed_built_date"],
        "main_use": _canonical_main_use(row["building_type"]),
    }
    if floor is not None:
        ledger["floor"] = floor
    if total_floors is not None:
        ledger["total_floors"] = total_floors
    if row.get("claimed_area_gross_m2"):
        ledger["supply_area_m2"] = float(row["claimed_area_gross_m2"])
    return ledger


def make_genuine_case(ledger: dict[str, Any]) -> dict[str, Any]:
    """왜곡 없이 표기 형식만 다르게(㎡ 단위 문자열 등) — 정규화 후에도 일치해야 함."""
    advertised = dict(ledger)
    advertised["exclusive_area_m2"] = f"{ledger['exclusive_area_m2']}㎡"
    if "floor" in ledger:
        advertised["floor"] = f"{ledger['floor']}층"
    return {
        "case_type": "genuine",
        "advertised_data": advertised,
        "expected_overall_status": "match",
        "expected_mismatch_fields": [],
        "injected_note": "왜곡 없음(표기 형식만 다름)",
    }


def make_area_inflation_case(ledger: dict[str, Any]) -> dict[str, Any] | None:
    """실제 허위매물 1순위 유형: 면적 부풀리기 (10~35% 과장)."""
    if "exclusive_area_m2" not in ledger:
        return None
    factor = random.uniform(1.10, 1.35)
    inflated = round(ledger["exclusive_area_m2"] * factor, 2)
    advertised = dict(ledger)
    advertised["exclusive_area_m2"] = inflated
    return {
        "case_type": "area_inflation",
        "advertised_data": advertised,
        "expected_overall_status": "mismatch",
        "expected_mismatch_fields": ["exclusive_area_m2"],
        "injected_note": f"면적 {round((factor - 1) * 100, 1)}% 부풀림 ({ledger['exclusive_area_m2']}㎡ -> {inflated}㎡)",
    }


def make_area_boundary_under_case(ledger: dict[str, Any]) -> dict[str, Any] | None:
    """허용오차(0.5㎡) 바로 안쪽 — 반올림/측정 오차 수준. match로 나와야 정상."""
    if "exclusive_area_m2" not in ledger:
        return None
    delta = random.uniform(0.1, 0.4)  # 0.5 미만으로만
    advertised = dict(ledger)
    advertised["exclusive_area_m2"] = round(ledger["exclusive_area_m2"] + delta, 2)
    return {
        "case_type": "area_boundary_under_tolerance",
        "advertised_data": advertised,
        "expected_overall_status": "match",
        "expected_mismatch_fields": [],
        "injected_note": f"허용오차(0.5㎡) 이내 미세 차이 (+{round(delta, 2)}㎡) - match여야 함",
    }


def make_area_boundary_over_case(ledger: dict[str, Any]) -> dict[str, Any] | None:
    """허용오차(0.5㎡) 바로 바깥 — 근소하지만 실제 불일치. mismatch로 나와야 정상."""
    if "exclusive_area_m2" not in ledger:
        return None
    delta = random.uniform(0.55, 0.9)  # 0.5 초과로만
    advertised = dict(ledger)
    advertised["exclusive_area_m2"] = round(ledger["exclusive_area_m2"] + delta, 2)
    return {
        "case_type": "area_boundary_over_tolerance",
        "advertised_data": advertised,
        "expected_overall_status": "mismatch",
        "expected_mismatch_fields": ["exclusive_area_m2"],
        "injected_note": f"허용오차(0.5㎡) 근소 초과 (+{round(delta, 2)}㎡) - mismatch여야 함",
    }


def make_floor_mismatch_case(ledger: dict[str, Any]) -> dict[str, Any] | None:
    """층수 오기재 (반지하를 지상층으로 표기하는 등 실제 적발 유형)."""
    if "floor" not in ledger:
        return None
    shift = random.choice([-3, -2, 2, 3])
    fake_floor = ledger["floor"] + shift
    if fake_floor == ledger["floor"]:
        fake_floor += 1
    advertised = dict(ledger)
    advertised["floor"] = fake_floor
    return {
        "case_type": "floor_mismatch",
        "advertised_data": advertised,
        "expected_overall_status": "mismatch",
        "expected_mismatch_fields": ["floor"],
        "injected_note": f"층수 표기 조작 ({ledger['floor']}층 -> {fake_floor}층)",
    }


def make_approval_date_case(ledger: dict[str, Any]) -> dict[str, Any] | None:
    """'신축급' 과장: 실제 사용승인일보다 몇 년 더 최근인 것처럼 표기."""
    if "approval_date" not in ledger:
        return None
    year, month, day = (int(x) for x in ledger["approval_date"].split("-"))
    shift_years = random.randint(5, 15)
    fake_year = min(year + shift_years, 2026)
    if fake_year == year:
        return None
    advertised = dict(ledger)
    advertised["approval_date"] = f"{fake_year:04d}-{month:02d}-{day:02d}"
    return {
        "case_type": "approval_date_exaggeration",
        "advertised_data": advertised,
        "expected_overall_status": "mismatch",
        "expected_mismatch_fields": ["approval_date"],
        "injected_note": f"신축 과장 (실제 {year}년 준공 -> 광고 {fake_year}년 주장)",
    }


def build_cases(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cases = []
    for row in rows:
        ledger = _build_ledger_data(row)
        generators = [
            make_genuine_case,
            make_area_inflation_case,
            make_area_boundary_under_case,
            make_area_boundary_over_case,
            make_floor_mismatch_case,
            make_approval_date_case,
        ]
        for make_case in generators:
            case = make_case(ledger)
            if case is None:
                continue
            case["listing_id"] = row["listing_id"]
            case["ledger_data"] = ledger
            cases.append(case)
    return cases


def evaluate(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = []
    for case in cases:
        actual = compare_listing_with_ledger(case["advertised_data"], case["ledger_data"])
        actual_mismatch_fields = sorted(
            r["field"] for r in actual["comparisons"] if r["match_status"] == "mismatch"
        )
        expected_mismatch_fields = sorted(case["expected_mismatch_fields"])

        status_correct = actual["overall_status"] == case["expected_overall_status"]
        fields_correct = actual_mismatch_fields == expected_mismatch_fields

        results.append(
            {
                **case,
                "actual_overall_status": actual["overall_status"],
                "actual_mismatch_fields": actual_mismatch_fields,
                "status_correct": status_correct,
                "fields_correct": fields_correct,
                "fully_correct": status_correct and fields_correct,
            }
        )
    return results


def write_eval_csv(results: list[dict[str, Any]]) -> None:
    EVAL_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(EVAL_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "listing_id", "case_type", "injected_note",
                "expected_overall_status", "actual_overall_status",
                "expected_mismatch_fields", "actual_mismatch_fields",
                "fully_correct",
            ]
        )
        for r in results:
            writer.writerow(
                [
                    r["listing_id"], r["case_type"], r["injected_note"],
                    r["expected_overall_status"], r["actual_overall_status"],
                    ";".join(r["expected_mismatch_fields"]), ";".join(r["actual_mismatch_fields"]),
                    r["fully_correct"],
                ]
            )


def write_report(results: list[dict[str, Any]]) -> None:
    total = len(results)
    correct = sum(r["fully_correct"] for r in results)

    by_type: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        by_type.setdefault(r["case_type"], []).append(r)

    lines = [
        "# 합성 라벨 평가셋 — 대조 엔진 정확도 리포트",
        "",
        f"생성 스크립트: `scripts/generate_synthetic_eval_set.py`  ",
        f"대조 엔진: `comparison.compare_listing_with_ledger` (조현호)  ",
        f"평가셋: `dataset/raw/listings.csv` 34건 기반 합성 생성 (random.seed=42, 재현 가능)",
        "",
        "## 왜 '합성' 라벨인가",
        "",
        "실제 허위매물 확정 라벨은 공개 데이터로 존재하지 않고, 임의로 붙이면 명예훼손",
        "리스크가 있다(README 표현 가이드라인). 대신 우리가 수집한 매물의 표시값을",
        "'정답(장부값)'으로 가정하고, 실제 허위매물 1순위 유형(면적 부풀리기·층수",
        "오기재·신축 과장)을 알고 있는 크기만큼 주입해 '광고값'을 만들었다. 라벨은",
        "우리가 주입했으므로 100% 확실하다 — 대조 엔진이 이 주입값을 정확히 잡아내는지",
        "측정한다.",
        "",
        "## 전체 정확도",
        "",
        f"**{correct} / {total} 건 정답 ({correct / total * 100:.1f}%)**",
        "",
        "## 케이스 유형별 정확도",
        "",
        "| 케이스 유형 | 건수 | 정답 | 정확도 |",
        "| --- | --- | --- | --- |",
    ]
    for case_type, items in by_type.items():
        n = len(items)
        n_correct = sum(i["fully_correct"] for i in items)
        lines.append(f"| {case_type} | {n} | {n_correct} | {n_correct / n * 100:.1f}% |")

    wrong = [r for r in results if not r["fully_correct"]]
    if wrong:
        lines += ["", "## 틀린 케이스", "", "| listing_id | 유형 | 주입 내용 | 기대 | 실제 |", "| --- | --- | --- | --- | --- |"]
        for r in wrong:
            lines.append(
                f"| {r['listing_id']} | {r['case_type']} | {r['injected_note']} | "
                f"{r['expected_overall_status']}/{r['expected_mismatch_fields']} | "
                f"{r['actual_overall_status']}/{r['actual_mismatch_fields']} |"
            )
    else:
        lines += ["", "## 틀린 케이스", "", "없음 — 전체 케이스 정답."]

    lines += [
        "",
        "## 참고",
        "",
        "- 상세 케이스별 원자료(원본 주소 포함)는 `dataset/eval/synthetic_eval_set.csv`에 있음(gitignore, 공유 필요 시 팀 드라이브로 전달)",
        "- 이 리포트는 대조 엔진(규칙 기반)의 정확도를 측정한 것. LLM 텍스트 추출과의",
        "  비교는 동일한 평가셋에 추출 단계를 추가해 별도로 측정 예정.",
    ]

    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    rows = _load_listings()
    cases = build_cases(rows)
    results = evaluate(cases)
    write_eval_csv(results)
    write_report(results)

    total = len(results)
    correct = sum(r["fully_correct"] for r in results)
    print(f"[완료] 평가 케이스 {total}건 중 {correct}건 정답 ({correct / total * 100:.1f}%)")
    print(f"  - 상세: {EVAL_CSV}")
    print(f"  - 리포트: {REPORT_MD}")


if __name__ == "__main__":
    main()
