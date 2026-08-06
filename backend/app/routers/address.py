# backend/app/routers/address.py

from fastapi import APIRouter
from app.core.response import ok

router = APIRouter(prefix="/address", tags=["address"])

@router.post("/resolve")                                   # 1-1 주소 변환
def resolve_address():
    return ok({"TODO": "주소 변환"})