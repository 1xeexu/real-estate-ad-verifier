from __future__ import annotations

import re
from datetime import date
from typing import Any


AREA_UNIT_PATTERN = r"(?:㎡|m²|m2|제곱미터)"

FLOOR_TOKEN_PATTERN = (
    r"(?:지하\s*\d+|지상\s*\d+|b\s*\d+|-?\d+)"
)

MAIN_USE_ALIASES: tuple[tuple[str, str], ...] = (
    ("도시형생활주택", "공동주택"),
    ("다가구주택", "다가구주택"),
    ("다세대주택", "다세대주택"),
    ("연립주택", "연립주택"),
    ("공동주택", "공동주택"),
    ("공동 주택", "공동주택"),
    ("아파트", "공동주택"),
    ("오피스텔", "오피스텔"),
    ("단독주택", "단독주택"),
    ("근린생활시설", "근린생활시설"),
    ("업무시설", "업무시설"),
    ("숙박시설", "숙박시설"),
)


def _extract_area(
    text: str,
    label_pattern: str,
) -> float | None:
    """
    면적 표현에서 숫자를 추출한다.

    예:
        전용 84.5㎡
        전용면적: 59.8m2
        공급 면적 110.2제곱미터
    """

    pattern = re.compile(
        rf"(?:{label_pattern})"
        rf"\s*[:：]?\s*"
        rf"(\d+(?:\.\d+)?)"
        rf"\s*{AREA_UNIT_PATTERN}",
        re.IGNORECASE,
    )

    match = pattern.search(text)

    if match is None:
        return None

    try:
        return float(match.group(1))
    except ValueError:
        return None


def _parse_floor_token(value: str) -> int | None:
    """
    층 표현을 정수로 변환한다.

    예:
        10      -> 10
        지상10  -> 10
        지하1   -> -1
        B2      -> -2
    """

    normalized = re.sub(
        r"\s+",
        "",
        value.strip().lower(),
    )

    match = re.search(r"\d+", normalized)

    if match is None:
        return None

    floor = int(match.group())

    if normalized.startswith("지하"):
        return -floor

    if normalized.startswith("b"):
        return -floor

    return floor


def _extract_floor_data(text: str) -> dict[str, int]:
    """
    광고문구에서 해당 층과 전체 층수를 추출한다.

    지원 예:
        10/25층
        10층/25층
        10층 중 25층
        B1/5층
        해당층: 7층
        총 20층
    """

    result: dict[str, int] = {}

    pair_patterns = (
        re.compile(
            rf"(?P<current>{FLOOR_TOKEN_PATTERN})"
            rf"\s*층?\s*/\s*"
            rf"(?P<total>\d+)\s*층",
            re.IGNORECASE,
        ),
        re.compile(
            rf"(?P<current>{FLOOR_TOKEN_PATTERN})"
            rf"\s*층\s*(?:중|of)\s*"
            rf"(?P<total>\d+)\s*층",
            re.IGNORECASE,
        ),
    )

    for pattern in pair_patterns:
        match = pattern.search(text)

        if match is None:
            continue

        current_floor = _parse_floor_token(
            match.group("current")
        )
        total_floors = int(match.group("total"))

        if current_floor is not None:
            result["floor"] = current_floor

        result["total_floors"] = total_floors
        return result

    current_floor_pattern = re.compile(
        rf"(?:해당\s*층|해당층|매물\s*층)"
        rf"\s*[:：]?\s*"
        rf"(?P<current>{FLOOR_TOKEN_PATTERN})"
        rf"\s*층?",
        re.IGNORECASE,
    )

    current_match = current_floor_pattern.search(text)

    if current_match is not None:
        current_floor = _parse_floor_token(
            current_match.group("current")
        )

        if current_floor is not None:
            result["floor"] = current_floor

    if "floor" not in result:
        generic_floor_pattern = re.compile(
            rf"(?P<current>{FLOOR_TOKEN_PATTERN})"
            rf"\s*층",
            re.IGNORECASE,
        )

        for match in generic_floor_pattern.finditer(text):
            prefix = text[
                max(0, match.start() - 5):match.start()
            ]

            # "총 25층", "전체 25층"은 해당 층으로 보지 않는다.
            if re.search(
                r"(?:총|전체)\s*$",
                prefix,
            ):
                continue

            current_floor = _parse_floor_token(
                match.group("current")
            )

            if current_floor is not None:
                result["floor"] = current_floor
                break

    total_floor_pattern = re.compile(
        r"(?:총|전체)\s*[:：]?\s*(\d+)\s*층"
    )

    total_match = total_floor_pattern.search(text)

    if total_match is not None:
        result["total_floors"] = int(
            total_match.group(1)
        )

    return result


def _extract_approval_date(text: str) -> str | None:
    """
    사용승인일 또는 준공일을 YYYY-MM-DD로 변환한다.

    지원 예:
        2020년 3월 2일 사용승인
        사용승인일 2020.03.02
        2020/03/02 준공
        사용승인일 20200302
    """

    keyword_pattern = re.compile(
        r"(?:사용\s*승인|승인일|준공)",
        re.IGNORECASE,
    )

    if keyword_pattern.search(text) is None:
        return None

    date_patterns = (
        re.compile(
            r"(\d{4})\s*년\s*"
            r"(\d{1,2})\s*월\s*"
            r"(\d{1,2})\s*일"
        ),
        re.compile(
            r"(?<!\d)"
            r"(\d{4})[./-]"
            r"(\d{1,2})[./-]"
            r"(\d{1,2})"
            r"(?!\d)"
        ),
        re.compile(
            r"(?<!\d)"
            r"(\d{4})(\d{2})(\d{2})"
            r"(?!\d)"
        ),
    )

    for pattern in date_patterns:
        match = pattern.search(text)

        if match is None:
            continue

        year, month, day = map(
            int,
            match.groups(),
        )

        try:
            return date(
                year,
                month,
                day,
            ).isoformat()
        except ValueError:
            return None

    return None


def _extract_main_use(text: str) -> str | None:
    """광고문구에서 건물의 주용도를 추출한다."""

    compact_text = re.sub(r"\s+", "", text)

    for keyword, normalized_value in MAIN_USE_ALIASES:
        compact_keyword = re.sub(r"\s+", "", keyword)

        if compact_keyword in compact_text:
            return normalized_value

    return None


def extract_listing_fields(
    ad_text: str,
) -> dict[str, Any]:
    """
    부동산 광고 원문에서 비교에 필요한 항목을 추출한다.

    현재 추출 항목:
        exclusive_area_m2
        supply_area_m2
        floor
        total_floors
        approval_date
        main_use

    아직 포함하지 않는 항목:
        주소 자동 추출
        평 단위의 제곱미터 변환
        '고층', '중층', '저층' 같은 상대 표현
    """

    if not isinstance(ad_text, str):
        raise TypeError("ad_text는 문자열이어야 합니다.")

    normalized_text = ad_text.strip()

    if not normalized_text:
        raise ValueError("ad_text가 비어 있습니다.")

    extracted: dict[str, Any] = {}

    exclusive_area = _extract_area(
        normalized_text,
        r"(?:전용\s*면적|전용)",
    )

    if exclusive_area is not None:
        extracted["exclusive_area_m2"] = exclusive_area

    supply_area = _extract_area(
        normalized_text,
        r"(?:공급\s*면적|공급)",
    )

    if supply_area is not None:
        extracted["supply_area_m2"] = supply_area

    floor_data = _extract_floor_data(
        normalized_text
    )
    extracted.update(floor_data)

    approval_date = _extract_approval_date(
        normalized_text
    )

    if approval_date is not None:
        extracted["approval_date"] = approval_date

    main_use = _extract_main_use(
        normalized_text
    )

    if main_use is not None:
        extracted["main_use"] = main_use

    return extracted
