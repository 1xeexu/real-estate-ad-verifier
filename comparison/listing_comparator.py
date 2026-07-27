from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any


FIELD_LABELS = {
    "address": "주소",
    "exclusive_area_m2": "전용면적",
    "supply_area_m2": "공급면적",
    "floor": "해당 층",
    "total_floors": "전체 층수",
    "approval_date": "사용승인일",
    "main_use": "주용도",
}


def _is_missing(value: Any) -> bool:
    """값이 없거나 빈 문자열인지 확인한다."""

    return value is None or (
        isinstance(value, str) and not value.strip()
    )


def _normalize_text(value: Any) -> str | None:
    """
    문자열 비교를 위해 공백과 일부 특수문자를 제거한다.

    예:
        '공동 주택' -> '공동주택'
        '경기도 수원시' -> '경기도수원시'
    """

    if _is_missing(value):
        return None

    normalized = str(value).strip().lower()
    normalized = re.sub(r"[\s\-_,./()]", "", normalized)

    return normalized or None


def _normalize_number(value: Any) -> float | None:
    """
    면적 등 숫자 값을 float로 변환한다.

    예:
        '84.5㎡' -> 84.5
        '1,234.5 m2' -> 1234.5
    """

    if _is_missing(value):
        return None

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).replace(",", "")
    match = re.search(r"-?\d+(?:\.\d+)?", text)

    if match is None:
        return None

    try:
        return float(match.group())
    except ValueError:
        return None


def _normalize_floor(value: Any) -> int | None:
    """
    층 정보를 정수로 변환한다.

    예:
        '10층' -> 10
        '지하 1층' -> -1
        'B2' -> -2
    """

    if _is_missing(value):
        return None

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        return int(value)

    text = str(value).strip().lower()

    match = re.search(r"\d+", text)

    if match is None:
        return None

    floor = int(match.group())

    if "지하" in text or text.startswith("b"):
        return -floor

    return floor


def _normalize_date(value: Any) -> str | None:
    """
    날짜를 YYYY-MM-DD 형식으로 변환한다.

    지원 예:
        2020-03-02
        2020.03.02
        2020/03/02
        20200302
    """

    if _is_missing(value):
        return None

    if isinstance(value, datetime):
        return value.date().isoformat()

    if isinstance(value, date):
        return value.isoformat()

    text = str(value).strip()

    formats = (
        "%Y-%m-%d",
        "%Y.%m.%d",
        "%Y/%m/%d",
        "%Y%m%d",
    )

    for date_format in formats:
        try:
            parsed = datetime.strptime(text, date_format)
            return parsed.date().isoformat()
        except ValueError:
            continue

    return None


def _unverifiable_result(
    field: str,
    advertised_value: Any,
    official_value: Any,
    *,
    reason: str,
) -> dict[str, Any]:
    """검증할 수 없는 항목의 결과를 만든다."""

    return {
        "field": field,
        "label": FIELD_LABELS.get(field, field),
        "advertised_value": advertised_value,
        "ledger_value": official_value,
        "normalized_advertised": None,
        "normalized_official": None,
        "match_status": "unverifiable",
        "difference": None,
        "message": reason,
    }


def _compare_number(
    field: str,
    advertised_value: Any,
    official_value: Any,
    *,
    tolerance: float,
) -> dict[str, Any]:
    """면적처럼 오차 허용이 필요한 숫자를 비교한다."""

    advertised = _normalize_number(advertised_value)
    official = _normalize_number(official_value)

    if advertised is None or official is None:
        return _unverifiable_result(
            field,
            advertised_value,
            official_value,
            reason="숫자 값이 없거나 숫자로 변환할 수 없습니다.",
        )

    difference = abs(advertised - official)
    matched = difference <= tolerance

    return {
        "field": field,
        "label": FIELD_LABELS.get(field, field),
        "advertised_value": advertised_value,
        "ledger_value": official_value,
        "normalized_advertised": advertised,
        "normalized_official": official,
        "match_status": "match" if matched else "mismatch",
        "difference": round(difference, 3),
        "message": (
            f"차이가 허용 오차 {tolerance} 이내입니다."
            if matched
            else f"차이가 허용 오차 {tolerance}를 초과합니다."
        ),
    }


def _compare_floor(
    field: str,
    advertised_value: Any,
    official_value: Any,
) -> dict[str, Any]:
    """층수를 비교한다."""

    advertised = _normalize_floor(advertised_value)
    official = _normalize_floor(official_value)

    if advertised is None or official is None:
        return _unverifiable_result(
            field,
            advertised_value,
            official_value,
            reason="층 정보를 확인할 수 없습니다.",
        )

    matched = advertised == official

    return {
        "field": field,
        "label": FIELD_LABELS.get(field, field),
        "advertised_value": advertised_value,
        "ledger_value": official_value,
        "normalized_advertised": advertised,
        "normalized_official": official,
        "match_status": "match" if matched else "mismatch",
        "difference": abs(advertised - official),
        "message": (
            "층 정보가 일치합니다."
            if matched
            else "층 정보가 일치하지 않습니다."
        ),
    }


def _compare_date(
    field: str,
    advertised_value: Any,
    official_value: Any,
) -> dict[str, Any]:
    """사용승인일과 같은 날짜를 비교한다."""

    advertised = _normalize_date(advertised_value)
    official = _normalize_date(official_value)

    if advertised is None or official is None:
        return _unverifiable_result(
            field,
            advertised_value,
            official_value,
            reason="날짜가 없거나 지원하지 않는 형식입니다.",
        )

    matched = advertised == official

    return {
        "field": field,
        "label": FIELD_LABELS.get(field, field),
        "advertised_value": advertised_value,
        "ledger_value": official_value,
        "normalized_advertised": advertised,
        "normalized_official": official,
        "match_status": "match" if matched else "mismatch",
        "difference": None,
        "message": (
            "날짜가 일치합니다."
            if matched
            else "날짜가 일치하지 않습니다."
        ),
    }


def _compare_text(
    field: str,
    advertised_value: Any,
    official_value: Any,
) -> dict[str, Any]:
    """주소와 주용도 같은 문자열을 비교한다."""

    advertised = _normalize_text(advertised_value)
    official = _normalize_text(official_value)

    if advertised is None or official is None:
        return _unverifiable_result(
            field,
            advertised_value,
            official_value,
            reason="문자열 값이 없어 비교할 수 없습니다.",
        )

    matched = advertised == official

    return {
        "field": field,
        "label": FIELD_LABELS.get(field, field),
        "advertised_value": advertised_value,
        "ledger_value": official_value,
        "normalized_advertised": advertised,
        "normalized_official": official,
        "match_status": "match" if matched else "mismatch",
        "difference": None,
        "message": (
            "문자열 값이 일치합니다."
            if matched
            else "문자열 값이 일치하지 않습니다."
        ),
    }


def compare_listing_with_ledger(
    advertised_data: dict[str, Any],
    ledger_data: dict[str, Any],
    *,
    area_tolerance_m2: float = 0.5,
) -> dict[str, Any]:
    """
    광고 정보와 건축물대장 정보를 항목별로 비교한다.

    현재 지원 항목:
        address
        exclusive_area_m2
        supply_area_m2
        floor
        total_floors
        approval_date
        main_use

    주의:
        이 함수의 mismatch는 '값이 다르다'는 의미이며,
        허위 매물이나 불법 광고를 확정하는 판정은 아니다.
    """

    if not isinstance(advertised_data, dict):
        raise TypeError("advertised_data는 dict이어야 합니다.")

    if not isinstance(ledger_data, dict):
        raise TypeError("ledger_data는 dict이어야 합니다.")

    supported_fields = (
        "address",
        "exclusive_area_m2",
        "supply_area_m2",
        "floor",
        "total_floors",
        "approval_date",
        "main_use",
    )

    comparisons: list[dict[str, Any]] = []

    for field in supported_fields:
        advertised_value = advertised_data.get(field)
        official_value = ledger_data.get(field)

        # 양쪽 모두 없는 항목은 결과에서 제외한다.
        if _is_missing(advertised_value) and _is_missing(official_value):
            continue

        if field in {"exclusive_area_m2", "supply_area_m2"}:
            result = _compare_number(
                field,
                advertised_value,
                official_value,
                tolerance=area_tolerance_m2,
            )
        elif field in {"floor", "total_floors"}:
            result = _compare_floor(
                field,
                advertised_value,
                official_value,
            )
        elif field == "approval_date":
            result = _compare_date(
                field,
                advertised_value,
                official_value,
            )
        else:
            result = _compare_text(
                field,
                advertised_value,
                official_value,
            )

        comparisons.append(result)

    match_count = sum(
        result["match_status"] == "match"
        for result in comparisons
    )
    mismatch_count = sum(
        result["match_status"] == "mismatch"
        for result in comparisons
    )
    unverifiable_count = sum(
        result["match_status"] == "unverifiable"
        for result in comparisons
    )

    if mismatch_count > 0:
        overall_status = "mismatch"
    elif match_count > 0 and unverifiable_count == 0:
        overall_status = "match"
    elif match_count > 0 and unverifiable_count > 0:
        overall_status = "partial"
    else:
        overall_status = "unverifiable"

    return {
        "overall_status": overall_status,
        "summary": {
            "total_compared_fields": len(comparisons),
            "match_count": match_count,
            "mismatch_count": mismatch_count,
            "unverifiable_count": unverifiable_count,
        },
        "comparisons": comparisons,
        "warning": (
            "이 결과는 데이터 값의 일치 여부만 나타내며 "
            "허위 광고 여부를 법적으로 확정하지 않습니다."
        ),
    }