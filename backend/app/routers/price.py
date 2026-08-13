# backend/app/routers/price.py

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.core.response import ok
from app.services.price_service import get_price_comparison

router = APIRouter(prefix="/price", tags=["price"])

@router.get("")
def get_price(
    sigungu_code: str = Query(..., description="시군구 코드 (예: 41117)"),
    deposit_krw: int = Query(0, description="광고 보증금 (원)"),
    monthly_rent_krw: int = Query(0, description="광고 월세 (원)"),
    property_type: Optional[str] = Query(None, description="건물 유형 (오피스텔/단독다가구/연립다세대)"),
    trade_type: Optional[str] = Query(None, description="거래 유형 (월세/전세)"),
    min_area_m2: Optional[float] = Query(None, description="면적 하한"),
    max_area_m2: Optional[float] = Query(None, description="면적 상한"),
    bjdong_name: Optional[str] = Query(None, description="법정동"),
):
    """필터를 적용한 실거래가 비교 결과 반환."""
    try:
        result = get_price_comparison(
            sigungu_code=sigungu_code,
            advertised_deposit_krw=deposit_krw,
            advertised_monthly_rent_krw=monthly_rent_krw,
            property_types=[property_type] if property_type else None,
            trade_type=trade_type,
            min_area_m2=min_area_m2,
            max_area_m2=max_area_m2,
            bjdong_name=bjdong_name,
        )
        return ok(result)
    except Exception as e:
        raise HTTPException(500, f"실거래가 조회 실패: {type(e).__name__}")