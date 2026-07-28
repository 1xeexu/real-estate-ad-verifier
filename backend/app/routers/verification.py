# backend/app/routers/verification.py

from datetime import datetime
from fastapi import APIRouter, HTTPException
from app.core.response import ok
from app.core.mock_store import store

router = APIRouter(prefix="/verifications", tags=["verifications"])

# 명세서 4-2 형식의 목 대조 결과
MOCK_COMPARISONS = [
    {"field": "exclusive_area_m2", "label": "전용면적",
     "advertised_value": "28.10", "advertised_value_raw": "8.5평",
     "ledger_value": "22.40", "unit": "m2", "ledger_field": "전유공용면적 · 전유면적",
     "match_status": "mismatch", "difference": 5.70, "difference_percent": 25.4, "note": None},
    {"field": "floor", "label": "층수",
     "advertised_value": "2층", "advertised_value_raw": None,
     "ledger_value": "지하1층", "unit": None, "ledger_field": "층별개요 · 층구분",
     "match_status": "mismatch", "difference": None, "difference_percent": None, "note": None},
    {"field": "approval_date", "label": "사용승인일",
     "advertised_value": "신축", "advertised_value_raw": None,
     "ledger_value": "2011-03-15", "unit": None, "ledger_field": "표제부 · 사용승인일",
     "match_status": "mismatch", "difference": None, "difference_percent": None,
     "note": "사용승인일로부터 15년 경과"},
    {"field": "main_purpose", "label": "주용도",
     "advertised_value": "원룸", "advertised_value_raw": None,
     "ledger_value": "단독주택-다가구주택", "unit": None, "ledger_field": "표제부 · 주용도",
     "match_status": "match", "difference": None, "difference_percent": None,
     "note": "다가구주택 내 원룸은 통상적 표기로 일치 처리"},
]

@router.get("/{verification_id}")                          # 4-2 대조 상태/결과 조회
def get_verification(verification_id: str):
    task = store.get(verification_id)
    if not task:
        raise HTTPException(404, "없는 대조 요청입니다")
    
    elapsed = (datetime.now() - task["requested_at"]).total_seconds()
    if elapsed < 3:
        return ok({"verification_id": verification_id, "status": "processing"})

    return ok({
        "verification_id": verification_id,
        "listing_id": task["listing_id"],
        "status": "completed",
        "address": {
            "road_address": "경기도 수원시 영통구 월드컵로 206",
            "jibun_address": "경기도 수원시 영통구 원천동 산5",
        },
        "comparisons": MOCK_COMPARISONS,
        "matched_count": 1,
        "mismatch_count": 3,
        "unverifiable_count": 0,
    })