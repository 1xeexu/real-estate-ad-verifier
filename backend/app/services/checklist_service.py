# backend/app/services/checklist_service.py

from app.services.checklist_templates import get_common_checklist, CATEGORY_ORDER
from app.services.comparison_service import parse_claimed_floor
from app.services.llm_extractor import generate_checklist_llm

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

def _extract_signals(listing: dict, comparison_result: dict | None) -> list[dict]:
    signals = []

    # building_type: 근생/고시원 → 주거 가능 여부
    building_type = (listing.get("building_type") or "").replace(" ", "")
    if "고시원" in building_type:
        signals.append({
            "type": "residence_gosiwon",
            "fact": f"건물 용도가 '{listing.get('building_type')}'(고시원)입니다.",
            "reason_hint": "고시원은 주거용이 아니어서 전입신고·확정일자·전세대출이 제한될 수 있음",
        })
    elif "근린생활" in building_type or "근생" in building_type:
        signals.append({
            "type": "residence_geunsaeng",
            "fact": f"건물 용도가 '{listing.get('building_type')}'(근린생활시설)입니다.",
            "reason_hint": "근린생활시설은 주거용이 아니어서 전입신고·전세대출이 제한될 수 있음(근생빌라 위험)",
        })

    # claimed_floor: 1층/반지하
    floor = parse_claimed_floor(listing.get("claimed_floor"))
    floor_str = listing.get("claimed_floor") or ""
    if "반지하" in floor_str or "지하" in floor_str:
        signals.append({
            "type": "floor_semibasement",
            "fact": "반지하 매물입니다.",
            "reason_hint": "반지하는 침수·습기·방범·사생활 노출에 취약",
        })
    elif floor == 1:
        signals.append({
            "type": "floor_first",
            "fact": "1층 매물입니다.",
            "reason_hint": "1층은 방범·사생활·침수에 상대적으로 취약",
        })

    # orientation: 북향
    orientation = listing.get("orientation") or ""
    if "북" in orientation:
        signals.append({
            "type": "orientation_north",
            "fact": f"향이 '{orientation}'입니다.",
            "reason_hint": "북향은 일조량이 적어 결로·곰팡이·난방비 부담이 커질 수 있음",
        })

    # 대조 결과 기반 신호
    if comparison_result:
        for c in comparison_result.get("comparisons", []):
            status = c.get("match_status")
            label = c.get("label", "항목")
            note = c.get("note") or ""

            # 면적 기준 확인 필요 (계약 vs 전용 등)
            if c.get("field") == "exclusive_area_m2" and "면적" in note:
                signals.append({
                    "type": "area_check",
                    "fact": f"{label} 관련 확인 필요 신호가 있습니다. ({note})",
                    "reason_hint": "광고 면적과 실제 사용 면적(전용) 기준이 다를 수 있음",
                })
            # mismatch 항목
            elif status == "mismatch":
                signals.append({
                    "type": "mismatch",
                    "fact": f"{label}: 광고값과 건축물대장 값이 다릅니다. ({note})",
                    "reason_hint": f"{label}의 광고 표시와 공적 장부가 불일치",
                })

    return signals

def _sort_custom(items: list[dict]) -> list[dict]:
    """맞춤 항목은 priority 우선 정렬 (high가 위)"""
    return sorted(items, key=lambda x: PRIORITY_ORDER.get(x.get("priority"), 3))

def generate_checklist(listing: dict, comparison_result: dict | None = None) -> dict:
    """
    맞춤 체크리스트(LLM) + 공통 체크리스트(템플릿)를 합쳐 반환
    """
    # 규칙으로 신호 추출
    signals = _extract_signals(listing, comparison_result)

    # LLM으로 맞춤 항목 생성 (신호가 있을 때만 호출)
    custom_items = []
    if signals:
        payload = {
            "building_type": listing.get("building_type"),
            "claimed_floor": listing.get("claimed_floor"),
            "orientation": listing.get("orientation"),
            "ad_text": listing.get("ad_text"),
            "signals": signals,
        }
        llm_result = generate_checklist_llm(payload)
        custom_items = llm_result.get("custom_items", [])

    # 공통 항목
    common_items = _sort_custom(get_common_checklist())

    return {
        "custom_items": _sort_custom(custom_items),
        "common_items": common_items,
        "signal_count": len(signals),
    }