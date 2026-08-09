"""과장 표현 사전 (길유림님 명세 v1 기반, 32개)"""

EXAGGERATION_DICT = [
    # 거리 과장
    {"id": "DIST_01", "phrase": "초역세권", "category": "거리 과장"},
    {"id": "DIST_02", "phrase": "역 도보 3분", "category": "거리 과장"},
    {"id": "DIST_02b", "phrase": "역 5분 거리", "category": "거리 과장"},
    {"id": "DIST_03", "phrase": "강남 20분 컷", "category": "거리 과장"},
    {"id": "DIST_04", "phrase": "버스정류장 바로 앞", "category": "거리 과장"},
    {"id": "DIST_05", "phrase": "더블 역세권", "category": "거리 과장"},
    {"id": "DIST_05b", "phrase": "트리플 역세권", "category": "거리 과장"},
    {"id": "DIST_06", "phrase": "도보권", "category": "거리 과장"},
    {"id": "DIST_07", "phrase": "GTX 수혜", "category": "거리 과장"},
    {"id": "DIST_08", "phrase": "출퇴근 최적", "category": "거리 과장"},
    # 상태 과장
    {"id": "STAT_01", "phrase": "신축급", "category": "상태 과장"},
    {"id": "STAT_01b", "phrase": "신축", "category": "상태 과장"},
    {"id": "STAT_02", "phrase": "풀옵션", "category": "상태 과장"},
    {"id": "STAT_03", "phrase": "올리모델링", "category": "상태 과장"},
    {"id": "STAT_03b", "phrase": "완벽 리모델링", "category": "상태 과장"},
    {"id": "STAT_04", "phrase": "몸만 오면", "category": "상태 과장"},
    {"id": "STAT_05", "phrase": "호텔식 인테리어", "category": "상태 과장"},
    {"id": "STAT_06", "phrase": "최상급 자재", "category": "상태 과장"},
    {"id": "STAT_07", "phrase": "아파트형 원룸", "category": "상태 과장"},
    {"id": "STAT_09", "phrase": "첫 입주", "category": "상태 과장"},
    # 채광/환경 과장
    {"id": "ENV_01", "phrase": "채광 짱짱", "category": "채광/환경 과장"},
    {"id": "ENV_01b", "phrase": "채광 폭발", "category": "채광/환경 과장"},
    {"id": "ENV_02", "phrase": "양지바른", "category": "채광/환경 과장"},
    {"id": "ENV_03", "phrase": "뻥 뚫린 뷰", "category": "채광/환경 과장"},
    {"id": "ENV_03b", "phrase": "뷰 맛집", "category": "채광/환경 과장"},
    {"id": "ENV_06", "phrase": "숲세권", "category": "채광/환경 과장"},
    {"id": "ENV_07", "phrase": "조용하고 쾌적한", "category": "채광/환경 과장"},
    # 책임회피
    {"id": "DISC_01", "phrase": "실제 매물과 사진은 다를 수 있", "category": "책임 회피"},
    {"id": "DISC_02", "phrase": "선착순 마감", "category": "책임 회피"},
    {"id": "DISC_03", "phrase": "전화 문의 필수", "category": "책임 회피"},
    {"id": "DISC_04", "phrase": "거래 완료되었을 수 있", "category": "책임 회피"},
    {"id": "DISC_05", "phrase": "최저가 보장", "category": "책임 회피"},
    {"id": "DISC_06", "phrase": "융자 없는", "category": "책임 회피"},
]

def match_exaggerations(ad_text: str) -> list[dict]:
    """규칙 기반 사전 매칭, 텍스트에 포함된 과장 표현 반환"""
    if not ad_text:
        return []
    
    found = []
    for entry in EXAGGERATION_DICT:
        if entry["phrase"] in ad_text:
            found.append({
                "phrase": entry["phrase"],
                "category": entry["category"],
                "id": entry["id"],
                "method": "rule",
            })
    return found

def check_disclosure_rule(listing: dict) -> dict:
    """CSV 구조화 데이터로 명시의무 항목 확인 (규칙 기반)."""
    checks = {
        "소재지": bool(listing.get("address")),
        "면적": listing.get("advertised_area_m2") is not None,
        "가격": listing.get("deposit_krw") is not None or listing.get("monthly_rent_krw") is not None,
        "용도": bool(listing.get("building_type")),
        "층수": bool(listing.get("claimed_floor")),
        "향": bool(listing.get("orientation")),
        "사용승인일": bool(listing.get("claimed_built_date")),
    }
    return checks