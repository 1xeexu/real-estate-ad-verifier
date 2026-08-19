# backend/app/routers/verification.py

from fastapi import APIRouter, HTTPException
from app.core.response import ok
from app.core.mock_store import store

router = APIRouter(prefix="/verifications", tags=["verifications"])

@router.get("/{verification_id}")                          # 4-2 대조 상태/결과 조회
def get_verification(verification_id: str):
    task = store.get(verification_id)
    if not task:
        raise HTTPException(404, "없는 대조 요청입니다")
    
    # 아직 처리 중
    if task["status"] != "completed":
        return ok({
            "verification_id": verification_id,
            "status": task["status"],   # pending / processing / failed
            "error": task.get("error"),
        })
    
    result = task["result"]
    return ok({
        "verification_id": verification_id,
        "listing_id": task["listing_id"],
        "status": "completed",
        "comparisons": result["comparisons"],
        "matched_count": result["matched_count"],
        "mismatch_count": result["mismatch_count"],
        "unverifiable_count": result["unverifiable_count"],
        "extraction_method": result.get("extraction_method"),
        "price_comparison": result.get("price_comparison"),
        "disclosure_check": result.get("disclosure_check"),
        "ledger_risk": result.get("ledger_risk"),
        "checklist": result.get("checklist"),
    })