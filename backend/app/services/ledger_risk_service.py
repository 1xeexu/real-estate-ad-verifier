from __future__ import annotations

import re


NON_RESIDENTIAL_KEYWORDS = (
    "근린생활시설",
    "근생",
    "교육연구시설",
    "숙박시설",
    "고시원",
)


def _normalize_text(value: str | None) -> str:
    if not value:
        return ""

    return re.sub(r"\s+", "", str(value))


def _purpose_text(building_info: dict) -> str:
    main_purpose = _normalize_text(
        building_info.get("main_purpose")
    )
    detail_purpose = _normalize_text(
        building_info.get("detail_purpose")
    )

    return f"{main_purpose} {detail_purpose}".strip()


def is_multifamily_house(building_info: dict) -> bool:
    """
    건축물대장 주용도/세부용도에 '다가구'가 포함되어 있는지 확인한다.
    """
    return "다가구" in _purpose_text(building_info)


def detect_non_residential_use(
    building_info: dict,
) -> dict | None:
    """
    건축물대장 주용도를 기준으로
    주거용도 확인이 필요한 경우를 탐지한다.

    세부용도에 근린생활시설이 일부 포함되어 있다는 이유만으로
    주거 건물 전체를 비주거 용도로 판정하지 않는다.
    """
    main_purpose = _normalize_text(
        building_info.get("main_purpose")
    )
    detail_purpose = _normalize_text(
        building_info.get("detail_purpose")
    )

    if not main_purpose and not detail_purpose:
        return None

    # 오피스텔은 대장상 업무시설로 등록되는 경우가 있으므로 제외
    if "오피스텔" in detail_purpose:
        return None

    matched_keyword = next(
        (
            keyword
            for keyword in NON_RESIDENTIAL_KEYWORDS
            if keyword in main_purpose
        ),
        None,
    )

    # 주용도가 비어 있는 경우에만 세부용도를 보조적으로 사용
    if (
        matched_keyword is None
        and not main_purpose
    ):
        matched_keyword = next(
            (
                keyword
                for keyword in NON_RESIDENTIAL_KEYWORDS
                if keyword in detail_purpose
            ),
            None,
        )

    if matched_keyword is None:
        return None

    return {
        "code": "NON_RESIDENTIAL_USE",
        "category": "contract_risk",
        "status": "check_required",
        "message": (
            "건축물대장상 주거용이 아닌 용도가 확인되어 "
            "계약 전 실제 용도 확인이 필요합니다."
        ),
        "evidence": {
            "main_purpose": building_info.get(
                "main_purpose"
            ),
            "detail_purpose": building_info.get(
                "detail_purpose"
            ),
            "matched_keyword": matched_keyword,
        },
    }


def detect_multifamily_house(
    building_info: dict,
) -> dict | None:
    """
    건축물대장에서 다가구주택 여부를 확인한다.
    """
    if not is_multifamily_house(building_info):
        return None

    return {
        "code": "MULTIFAMILY_HOUSE",
        "category": "contract_risk",
        "status": "check_required",
        "message": (
            "건축물대장상 다가구주택으로 확인되어 "
            "계약 전 권리관계와 보증금 관련 추가 확인이 필요합니다."
        ),
        "evidence": {
            "main_purpose": building_info.get(
                "main_purpose"
            ),
            "detail_purpose": building_info.get(
                "detail_purpose"
            ),
        },
    }


def analyze_ledger_risk(
    ledger_data: dict,
) -> dict:
    """
    건축물대장 데이터를 기반으로 확인 필요 신호를 생성한다.

    현재 자동 판별 항목:
    - 주거용이 아닌 용도
    - 다가구주택

    위반건축물 여부는 데이터 출처 확인 후 별도 추가한다.
    """
    building_info = ledger_data.get(
        "building_info",
        {},
    )

    signals = []

    non_residential = detect_non_residential_use(
        building_info
    )
    if non_residential:
        signals.append(non_residential)

    multifamily = detect_multifamily_house(
        building_info
    )
    if multifamily:
        signals.append(multifamily)

    return {
    "status": "available",
    "signals": signals,
    "signal_count": len(signals),
    "has_check_required": bool(signals),
    }