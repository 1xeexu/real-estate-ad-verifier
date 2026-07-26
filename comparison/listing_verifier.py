from __future__ import annotations

from typing import Any

from .listing_comparator import compare_listing_with_ledger
from .listing_extractor import extract_listing_fields


def _collect_fields_by_status(
    comparisons: list[dict[str, Any]],
    status: str,
) -> list[str]:
    """특정 상태에 해당하는 필드 이름을 모은다."""

    return [
        comparison["field"]
        for comparison in comparisons
        if comparison["status"] == status
    ]


def _build_summary_message(
    overall_status: str,
    match_count: int,
    mismatch_count: int,
    unknown_count: int,
) -> str:
    """비교 결과를 사용자용 한 문장으로 만든다."""

    total_count = match_count + mismatch_count + unknown_count

    if total_count == 0:
        return "비교할 수 있는 광고 정보가 없습니다."

    if overall_status == "match":
        return (
            f"비교한 {total_count}개 항목이 모두 일치합니다."
        )

    if overall_status == "mismatch":
        return (
            f"비교한 {total_count}개 항목 중 "
            f"{mismatch_count}개가 일치하지 않습니다."
        )

    if overall_status == "partial":
        return (
            f"비교한 {total_count}개 항목 중 "
            f"{match_count}개가 일치하고 "
            f"{unknown_count}개는 확인할 수 없습니다."
        )

    return (
        f"비교한 {total_count}개 항목을 "
        "확인할 수 없습니다."
    )


def verify_listing(
    ad_text: str,
    ledger_data: dict[str, Any],
    *,
    area_tolerance_m2: float = 0.5,
) -> dict[str, Any]:
    """
    광고 원문과 건축물대장 데이터를 한 번에 대조한다.

    처리 과정:
        1. 광고 원문에서 면적, 층수 등의 정보를 추출한다.
        2. 추출된 광고 정보와 건축물대장 값을 비교한다.
        3. 불일치 및 확인 불가 항목을 정리한다.

    Args:
        ad_text:
            부동산 광고 원문.

        ledger_data:
            비교할 건축물대장 데이터.

        area_tolerance_m2:
            면적 비교 시 허용할 오차 범위. 기본값은 0.5㎡.

    Returns:
        추출된 광고 정보와 항목별 비교 결과.
    """

    if not isinstance(ledger_data, dict):
        raise TypeError("ledger_data는 dict이어야 합니다.")

    advertised_data = extract_listing_fields(ad_text)

    comparison_result = compare_listing_with_ledger(
        advertised_data=advertised_data,
        ledger_data=ledger_data,
        area_tolerance_m2=area_tolerance_m2,
    )

    comparisons = comparison_result["comparisons"]
    summary = comparison_result["summary"]
    overall_status = comparison_result["overall_status"]

    mismatched_fields = _collect_fields_by_status(
        comparisons,
        "mismatch",
    )

    unknown_fields = _collect_fields_by_status(
        comparisons,
        "unknown",
    )

    summary_message = _build_summary_message(
        overall_status=overall_status,
        match_count=summary["match_count"],
        mismatch_count=summary["mismatch_count"],
        unknown_count=summary["unknown_count"],
    )

    return {
        "overall_status": overall_status,
        "summary_message": summary_message,
        "extracted_advertised_data": advertised_data,
        "summary": summary,
        "mismatched_fields": mismatched_fields,
        "unknown_fields": unknown_fields,
        "comparisons": comparisons,
        "warning": comparison_result["warning"],
    }
