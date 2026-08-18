# backend/app/services/comparison_service.py

import re
from app.services.comparison import compare_listing_with_ledger, extract_listing_fields
from app.services.llm_extractor import extract_with_llm, detect_disclosure_llm
from app.services.exaggeration_dict import check_disclosure_rule, match_exaggerations

# 명세서 4-2 기준 항목별 메타데이터
FIELD_META = {
    "exclusive_area_m2": {"label": "전용면적",   "unit": "㎡", "ledger_field": "전유공용면적 · 전유면적"},
    "floor":             {"label": "해당 층",     "unit": None, "ledger_field": "층별개요 · 층구분"},
    "total_floors":      {"label": "전체 층수",   "unit": None, "ledger_field": "표제부 · 지상층수"},
    "approval_date":     {"label": "사용승인일", "unit": None, "ledger_field": "표제부 · 사용승인일"},
    "main_use":          {"label": "주용도",     "unit": None, "ledger_field": "표제부 · 주용도"},
}

def flatten_ledger(ledger_data: dict, dong_ho: str | None = None) -> dict:
    """
    ledger_data를 평탄화하여 비교에 필요한 필드만 추출합니다.
    """
    flat = {}
    
    # 전용면적
    areas = ledger_data.get("exclusive_areas", [])
    if areas:
        target = next((area for area in areas if area.get("dong_ho") == dong_ho), None)
        if target:
            flat["exclusive_area_m2"] = target.get("exclusive_area_m2")
            if target.get("floor"):
                flat["floor"] = target["floor"]
            if target.get("supply_area_m2"):
                flat["supply_area_m2"] = target["supply_area_m2"]
            
    # 건물 기본정보
    info = ledger_data.get("building_info", {})

    normalized_main_use = normalize_ledger_main_use(
    info
    )

    if normalized_main_use:
        flat["main_use"] = normalized_main_use
    if info.get("approval_date"):
        flat["approval_date"] = info["approval_date"]
    if info.get("total_floors_above"):
        flat["total_floors"] = info["total_floors_above"]
        
    return flat

def to_spec_comparison(engine_item: dict) -> dict:
    """
    엔진에서 추출한 항목을 명세서 4-2 기준 항목별 메타데이터에 맞게 변환합니다.
    """
    field = engine_item["field"]
    meta = FIELD_META.get(field, {})
    
    advertised = engine_item.get("advertised_value")
    ledger = engine_item.get("ledger_value")
    diff = engine_item.get("difference")
    
    # difference_percent 계산
    diff_percent = None
    try:
        if diff is not None and ledger not in (None, 0):
            diff_percent = round(abs(diff) / float(ledger) * 100, 1)
    except (TypeError, ValueError):
        diff_percent = None
        
    return {
        "field": field,
        "label": engine_item.get("label") or meta.get("label", field),
        "advertised_value": advertised,
        "advertised_value_raw": advertised,
        "ledger_value": ledger,
        "unit": meta.get("unit"),
        "ledger_field": meta.get("ledger_field"),
        "match_status": engine_item.get("match_status"),
        "difference": diff,
        "difference_percent": diff_percent,
        "note": engine_item.get("message")
    }
    
def run_comparison(ad_text, ledger_data, dong_ho=None, use_llm=True):
    """
    광고 문구 → LLM 또는 규칙 추출 → 대장 대조 → 명세서 형식 변환
    """
    # 1. 광고 문구에서 항목 추출
    if use_llm:
        advertised = extract_with_llm(ad_text)
        if advertised:
            method = "llm"
        else:  # LLM 실패 → 규칙 기반 폴백
            advertised = extract_listing_fields(ad_text)
            method = "rule_based_fallback"
    else:
        advertised = extract_listing_fields(ad_text)
        method = "rule"
        
    # 2. 대장 평탄화
    flat_ledger = flatten_ledger(ledger_data, dong_ho)
    
    # 3. 대조
    comparison_result = compare_listing_with_ledger(advertised, flat_ledger)
    
    # 4. 명세서 형식 변환
    comparisons = [to_spec_comparison(c) for c in comparison_result["comparisons"]]
    summary = comparison_result["summary"]

    return {
        "comparisons": comparisons,
        "matched_count": summary["match_count"],
        "mismatch_count": summary["mismatch_count"],
        "unverifiable_count": summary["unverifiable_count"],
        "extraction_method": method,  # 어느 방식인지 기록
    }
    
def parse_claimed_floor(floor_str: str) -> int | None:
    """
    claimed_floor에서 해당 층을 추출한다.

    예:
    - "단일동 3층/7층" -> 3
    - "반지하/3층" -> -1
    - "B1/5층" -> -1
    - "지하 2층/5층" -> -2
    """
    if not floor_str:
        return None

    # "/" 앞부분만 '해당 층'으로 해석한다.
    current_floor_part = floor_str.split("/", 1)[0].strip()

    # 현재 프로젝트에서는 지하층을 음수로 표현한다.
    if "반지하" in current_floor_part:
        return -1

    basement_match = re.search(
        r"B\s*(\d+)",
        current_floor_part,
        re.IGNORECASE,
    )
    if basement_match:
        return -int(basement_match.group(1))

    basement_match = re.search(
        r"지하\s*(\d+)층",
        current_floor_part,
    )
    if basement_match:
        return -int(basement_match.group(1))

    floor_match = re.search(r"(\d+)층", current_floor_part)
    return int(floor_match.group(1)) if floor_match else None


def parse_claimed_total_floors(floor_str: str) -> int | None:
    """
    claimed_floor에서 "/" 뒤의 전체 층수를 추출한다.

    예:
    - "단일동 3층/7층" -> 7
    - "반지하/3층" -> 3
    - "B1/5층" -> 5
    """
    if not floor_str or "/" not in floor_str:
        return None

    total_floor_part = floor_str.split("/", 1)[1].strip()
    total_floor_match = re.search(r"(\d+)층", total_floor_part)

    return (
        int(total_floor_match.group(1))
        if total_floor_match
        else None
    )

def run_structured_comparison(listing: dict, ledger_data: dict, dong_ho=None) -> dict:
    """
    CSV 정형 광고값을 직접 사용해 대장과 대조
    """
    advertised = {}
    
    if listing.get("advertised_area_m2") is not None:
        advertised["exclusive_area_m2"] = listing["advertised_area_m2"]
    floor = parse_claimed_floor(listing.get("claimed_floor"))
    if floor is not None:
        advertised["floor"] = floor

    total_floors = parse_claimed_total_floors(
        listing.get("claimed_floor")
    )
    if total_floors is not None:
        advertised["total_floors"] = total_floors

    if listing.get("building_type"):
        advertised["main_use"] = normalize_main_use(
            listing["building_type"]
        )
    if listing.get("claimed_built_date"):
        advertised["approval_date"] = listing["claimed_built_date"]

    flat_ledger = flatten_ledger(ledger_data, dong_ho)
    if flat_ledger.get("main_use"):
        flat_ledger["main_use"] = normalize_main_use(flat_ledger["main_use"])
    comparison_result = compare_listing_with_ledger(advertised, flat_ledger)
    comparisons = [to_spec_comparison(c) for c in comparison_result["comparisons"]]
    summary = comparison_result["summary"]

    return {
        "comparisons": comparisons,
        "matched_count": summary["match_count"],
        "mismatch_count": summary["mismatch_count"],
        "unverifiable_count": summary["unverifiable_count"],
        "extraction_method": "structured",
    }
    
def normalize_main_use(value: str) -> str | None:
    """
    광고/대장의 용도 표현을 '주용도' 비교용 상위 범주로 정규화한다.

    세부 유형 자체를 비교하는 것이 아니라,
    건축물대장 표제부의 주용도 수준에서 비교한다.
    """
    if not value:
        return None

    v = re.sub(r"\s+", "", str(value))

    # 너무 포괄적이거나 복합적인 광고 표기는
    # 특정 주용도로 단정하지 않는다.
    if v in {"주택", "상가주택"}:
        return None

    # 오피스텔은 업무시설과 구분해서 처리
    if "오피스텔" in v:
        return "오피스텔"

    # 근린생활시설의 세부 유형
    # 고시원도 주용도 비교에서는 근린생활시설 계열로 본다.
    if (
        "근린생활" in v
        or "근생" in v
        or "고시원" in v
    ):
        return "근린생활시설"

    if "교육연구시설" in v:
        return "교육연구시설"

    # 생활숙박시설, 가족호텔 등
    if (
        "숙박시설" in v
        or "생활숙박" in v
        or "생활형숙박" in v
        or "관광숙박" in v
        or "가족호텔" in v
    ):
        return "숙박시설"

    # 공동주택의 세부 유형
    if (
        "도시형생활주택" in v
        or "다세대" in v
        or "공동주택" in v
        or "아파트" in v
    ):
        return "공동주택"

    # 단독주택의 세부 유형
    if (
        "다가구" in v
        or "단독주택" in v
    ):
        return "단독주택"

    if "업무시설" in v:
        return "업무시설"

    return v


def normalize_ledger_main_use(
    building_info: dict,
) -> str | None:
    """
    대장 주용도를 광고와 비교할 상위 범주로 정규화한다.

    원칙적으로 main_purpose를 사용한다.
    단, 오피스텔은 대장 main_purpose가 업무시설이고
    detail_purpose에 오피스텔이 표시되는 경우가 있어
    해당 경우만 세부용도를 보조적으로 사용한다.
    """
    main_purpose = (
        building_info.get("main_purpose")
        or ""
    )

    detail_purpose = (
        building_info.get("detail_purpose")
        or ""
    )

    detail = re.sub(
        r"\s+",
        "",
        str(detail_purpose),
    )

    normalized_main = normalize_main_use(
        main_purpose
    )

    if (
        normalized_main == "업무시설"
        and "오피스텔" in detail
    ):
        return "오피스텔"

    return normalized_main

def run_disclosure_check(ad_text: str, listing: dict = None) -> dict:
    """과장 표현, 명시의무 확인: 규칙 기반 + LLM 이중 체크"""
    # 1. 과장 표현
    rule_matches = match_exaggerations(ad_text)

    llm_result = detect_disclosure_llm(ad_text)
    llm_exaggerations = llm_result.get("exaggeration_phrases", [])

    merged = {}
    for e in rule_matches:
        merged[e["phrase"]] = {**e, "method": "rule"}
    for e in llm_exaggerations:
        phrase = e["phrase"]
        if phrase not in merged:   # 규칙에 없는 것만 LLM으로 추가
            merged[phrase] = {
                "phrase": phrase,
                "category": e.get("category", ""),
                "method": "llm",
            }
        else:
            merged[phrase]["method"] = "rule+llm"

    exaggerations = list(merged.values())
    
    # 2. 명시의무
    llm_items = {r["item"]: r["present"] for r in llm_result.get("required_items", [])}
    rule_items = check_disclosure_rule(listing) if listing else {}
    
    required_items = []
    for item in ["소재지", "면적", "가격", "용도", "거래형태", "방/욕실 수",
                 "층수", "사용승인일", "주차", "향"]:
        if item in rule_items:
            # CSV로 확인 가능한 항목 → 규칙 우선
            present = rule_items[item]
            method = "rule"
        else:
            # CSV에 없는 항목(거래형태, 방/욕실, 주차) → LLM 판단
            present = llm_items.get(item, False)
            method = "llm"
        required_items.append({"item": item, "present": present, "method": method})
    
    missing = [r for r in required_items if not r["present"]]

    return {
        "exaggeration_phrases": exaggerations,
        "required_items": required_items,
        "missing_count": len(missing),
        "risk_level": "확인 필요" if exaggerations or missing else "특이사항 없음",
    }