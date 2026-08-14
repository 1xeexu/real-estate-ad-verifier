# backend/app/routers/price.py

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.core.response import ok
from app.services.price_service import get_price_comparison
from app.services.listing_store import get_listing
from app.services.address_service import resolve_address_to_params

router = APIRouter(prefix="/price", tags=["price"])

@router.get("")
def get_price(
    listing_id: str = Query(..., description="매물 ID (예: R001)"),
    property_type: Optional[str] = Query(None, description="건물 유형 (오피스텔/단독다가구/연립다세대)"),
    trade_type: Optional[str] = Query(None, description="거래 유형 (월세/전세)"),
    min_area_m2: Optional[float] = Query(None, description="면적 하한"),
    max_area_m2: Optional[float] = Query(None, description="면적 상한"),
    bjdong_name: Optional[str] = Query(None, description="법정동"),
):
    """필터를 적용한 실거래가 비교 결과 반환."""
    listing = get_listing(listing_id)
    if not listing:
        raise HTTPException(404, "없는 매물입니다")

    # 주소 → 시군구 코드
    params = resolve_address_to_params(listing["address"])
    if not params:
        raise HTTPException(422, "주소에서 지역 코드를 추출할 수 없습니다")
    
    try:
        result = get_price_comparison(
            sigungu_code=params["sigungu_code"],
            advertised_deposit_krw=listing.get("deposit_krw") or 0,
            advertised_monthly_rent_krw=listing.get("monthly_rent_krw") or 0,
            property_types=[property_type] if property_type else None,
            trade_type=trade_type,
            min_area_m2=min_area_m2,
            max_area_m2=max_area_m2,
            bjdong_name=bjdong_name,
        )
        return ok(result)
    except Exception as e:
        raise HTTPException(500, f"실거래가 조회 실패: {type(e).__name__}")