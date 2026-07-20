# app/routers/verification.py

from fastapi import APIRouter
from app.core.response import ok

router = APIRouter(prefix="/verifications", tags=["verifications"])

@router.get("/{verification_id}")                          # 4-2 대조 상태/결과 조회
def get_verification(verification_id: str):
    return ok({"verification_id": verification_id, "status": "pending"})