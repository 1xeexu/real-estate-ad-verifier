# backend/app/services/checklist_service.py

from app.services.checklist_templates import (get_common_checklist, TIER_META, TIER_ORDER)
from app.services.comparison_service import parse_claimed_floor
from app.services.llm_extractor import generate_checklist_llm, detect_no_move_in_llm

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
TIER_RANK = {t: i for i, t in enumerate(TIER_ORDER)}

# 전입신고 불가 규칙 패턴
_NO_MOVE_IN_PATTERNS = [
    "전입신고불가", "전입불가", "전입안됨", "전입안되", "전입안돼",
    "전입신고안", "전입신고어려", "전입어려", "전입x", "전입X",
    "전입신고협의", "잠만자", "잠만주무",
]

def _detect_no_move_in_rule(ad_text: str) -> bool:
    """광고 문구에서 전입신고 불가 패턴을 규칙으로 탐지"""
    if not ad_text:
        return False
    normalized = ad_text.replace(" ", "")
    return any(p in normalized for p in _NO_MOVE_IN_PATTERNS)

def _extract_signals(listing: dict, comparison_result: dict | None) -> list[dict]:
    signals = []

    # building_type: 근생/고시원 → 주거 가능 여부
    building_type = (listing.get("building_type") or "").replace(" ", "")
    if "고시원" in building_type:
        signals.append({
            "type": "residence_gosiwon",
            "tier": "tier1",
            "fact": f"건물 용도가 '{listing.get('building_type')}'(고시원)입니다.",
            "reason_hint": "고시원은 주거용이 아니어서 전입신고·확정일자·전세대출이 제한될 수 있음",
        })
    elif "근린생활" in building_type or "근생" in building_type:
        signals.append({
            "type": "residence_geunsaeng",
            "tier": "tier1",
            "fact": f"건물 용도가 '{listing.get('building_type')}'(근린생활시설)입니다.",
            "reason_hint": "근린생활시설은 주거용이 아니어서 전입신고·전세대출이 제한될 수 있음(근생빌라 위험)",
        })

    # 전입신고 불가 명시 (계약 위험) : 규칙 매칭 + LLM 보조
    ad_text = listing.get("ad_text") or ""
    no_move_in = _detect_no_move_in_rule(ad_text)
    if not no_move_in and ad_text.strip():
        # 규칙이 못 잡았을 때만 LLM 보조
        llm_move = detect_no_move_in_llm(ad_text)
        no_move_in = llm_move.get("no_move_in", False)
    if no_move_in:
        signals.append({
            "type": "no_move_in",
            "tier": "tier1",
            "fact": "광고에 전입신고가 불가하거나 제한된다는 내용이 있습니다.",
            "reason_hint": "전입신고가 안 되면 확정일자·우선변제권을 확보할 수 없어 보증금 보호가 어려움",
        })
    
    # claimed_floor: 1층/반지하
    floor = parse_claimed_floor(listing.get("claimed_floor"))
    floor_str = listing.get("claimed_floor") or ""
    if "반지하" in floor_str or "지하" in floor_str:
        signals.append({
            "type": "floor_semibasement",
            "tier": "tier2",
            "fact": "반지하 매물입니다.",
            "reason_hint": "반지하는 침수·습기·방범·사생활 노출에 취약",
        })
    elif floor == 1:
        signals.append({
            "type": "floor_first",
            "tier": "tier2",
            "fact": "1층 매물입니다.",
            "reason_hint": "1층은 방범·사생활·침수에 상대적으로 취약",
        })

    # orientation: 북향
    orientation = listing.get("orientation") or ""
    if "북" in orientation:
        signals.append({
            "type": "orientation_north",
            "tier": "tier2",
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
                    "tier": "tier2",
                    "fact": f"{label} 관련 확인 필요 신호가 있습니다. ({note})",
                    "reason_hint": "광고 면적과 실제 사용 면적(전용) 기준이 다를 수 있음",
                })
            # mismatch 항목
            elif status == "mismatch":
                signals.append({
                    "type": "mismatch",
                    "tier": "tier2",
                    "fact": f"{label}: 광고값과 건축물대장 값이 다릅니다. ({note})",
                    "reason_hint": f"{label}의 광고 표시와 공적 장부가 불일치",
                })

    return signals

def _sort_by_tier(items: list[dict]) -> list[dict]:
    """맞춤 항목을 tier 순(계약위험 > 미끼의심 > 표기미비)으로 정렬"""
    return sorted(items, key=lambda x: TIER_RANK.get(x.get("tier"), len(TIER_ORDER)))

def _sort_by_priority(items: list[dict]) -> list[dict]:
    """공통 항목을 priority 순(중요 > 권장 > 참고)으로 정렬"""
    return sorted(items, key=lambda x: PRIORITY_ORDER.get(x.get("priority"), 3))

def _group_by_tier(items: list[dict]) -> list[dict]:
    """맞춤 항목을 tier별로 묶어 반환"""
    groups = []
    for tier in TIER_ORDER:
        tier_items = [it for it in items if it.get("tier") == tier]
        if tier_items:
            groups.append({
                "tier": tier,
                "label": TIER_META[tier]["label"],
                "desc": TIER_META[tier]["desc"],
                "items": tier_items,
            })
    return groups

def _repair_tiers(custom_items: list[dict], signals: list[dict]) -> None:
    """
    LLM 출력의 tier가 규칙이 정한 값과 다르거나 비었으면 보정
    유효한 tier 값이 아니면 tier2(미끼 의심)로 기본 처리
    """
    valid = set(TIER_ORDER)
    signal_tiers = [s.get("tier") for s in signals]

    for i, it in enumerate(custom_items):
        tier = it.get("tier")
        if tier not in valid:
            it["tier"] = signal_tiers[i] if i < len(signal_tiers) else "tier2"
            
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
        _repair_tiers(custom_items, signals)
        
    # 공통 항목
    custom_groups = _group_by_tier(_sort_by_tier(custom_items))
    common_items = _sort_by_priority(get_common_checklist())

    return {
        "custom_groups": custom_groups,
        "common_items": common_items,
        "signal_count": len(signals),
    }