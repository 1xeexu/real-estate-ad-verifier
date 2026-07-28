# backend/app/services/comparison_service.py

from app.services.comparison import verify_listing

# 명세서 4-2 기준 항목별 메타데이터
FIELD_META = {
    "exclusive_area_m2": {"label": "전용면적",   "unit": "m2", "ledger_field": "전유공용면적 · 전유면적"},
    "floor":             {"label": "층수",       "unit": None, "ledger_field": "층별개요 · 층구분"},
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
        target = next((area for area in areas if area.get("dong_ho") == dong_ho), areas[0])
        flat["exclusive_area_m2"] = target.get("exclusive_area_m2")
        if target.get("floor"):
            flat["floor"] = target.get("floor")
            
    # 건물 기본정보
    info = ledger_data.get("building_info", {})
    if info.get("main_purpose"):
        flat["main_use"] = info["main_purpose"]
    if info.get("approval_date"):
        flat["approval_date"] = info["approval_date"]
        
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
    
def run_comparison(ad_text: str, ledger_data: dict, dong_ho: str | None = None) -> dict:
    """
    전체 파이프라인: 대장 변환 → 엔진 호출 → 명세서 형식 변환
    """
    flat_ledger = flatten_ledger(ledger_data, dong_ho)
    engine_result = verify_listing(ad_text, flat_ledger)
    
    comparisons = [to_spec_comparison(item) for item in engine_result["comparisons"]]
    summary = engine_result["summary"]
    
    return {
        "comparisons": comparisons,
        "matched_count": summary["match_count"],
        "mismatch_count": summary["mismatch_count"],
        "unverifiable_count": summary["unverifiable_count"],
    }