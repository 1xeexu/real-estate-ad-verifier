# backend/app/routers/ledger.py

from fastapi import APIRouter
from app.core.response import ok

router = APIRouter(prefix="/ledger", tags=["ledger"])

@router.get("")                                            # 2-1 대장 조회
def get_ledger(sigungu_code: str, 
               bjdong_code: str, 
               bun: str, 
               ji: str,
               plat_gb_cd: str = "0"):
    return ok({"TODO": "대장 조회"})