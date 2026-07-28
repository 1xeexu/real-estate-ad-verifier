# backend/app/routers/stats.py

from fastapi import APIRouter
from app.core.response import ok

router = APIRouter(prefix="/stats", tags=["stats"])

@router.get("/mismatch")                                   # 6-1 불일치 분포 조회
def get_mismatch_stats(region: str | None = None):
    return ok({"TODO": "불일치 분포", "region": region})