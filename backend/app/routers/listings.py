# backend/app/routers/listings.py

import uuid
from fastapi import APIRouter, BackgroundTasks, HTTPException
from app.core.response import ok
from datetime import datetime
import concurrent.futures
from app.core.mock_store import store
from app.services.comparison_service import run_structured_comparison
from app.services.listing_store import load_listings, get_listing as get_listing_data
from app.services.price_service import get_price_comparison, SUWON_SIGUNGU_CODE

# 임시 대장 데이터
SAMPLE_LEDGER = {
    "exclusive_areas": [
        {"dong_ho": "201", "exclusive_area_m2": 22.4, "floor": "2층"}
    ],
    "building_info": {
        "main_purpose": "단독주택-다가구주택",
        "approval_date": "2011-03-15",
    },
}

def _resolve_sigungu(address: str) -> str | None:
    """주소에서 수원 구 이름 찾아 시군구 코드 반환."""
    for gu, code in SUWON_SIGUNGU_CODE.items():
        if gu in address:
            return code
    return None

def _get_price_with_timeout(sigungu_code, deposit, rent, timeout=10):
    """실거래가 조회를 timeout 걸어서 실행"""
    from app.services.price_service import get_price_comparison
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(
            get_price_comparison,
            sigungu_code=sigungu_code,
            advertised_deposit_krw=deposit,
            advertised_monthly_rent_krw=rent,
        )
        try:
            return future.result(timeout=timeout)   # 10초 안에 안 오면 예외
        except concurrent.futures.TimeoutError:
            return {"note": "시세 조회 시간 초과 (10초)"}
        except Exception as e:
            return {"note": f"시세 조회 실패: {type(e).__name__}"}
        
def run_verification_task(verification_id: str, listing: dict):
    """백그라운드에서 면적 대조 + 가격 비교 → store에 결과 저장"""
    try:
        store[verification_id]["status"] = "processing"
        
        # 면적/용도 대조
        result = run_structured_comparison(listing, SAMPLE_LEDGER, dong_ho="201")
        
        # 가격 비교 (10초 제한)
        sigungu_code = _resolve_sigungu(listing["address"])
        if sigungu_code and listing.get("monthly_rent_krw"):
            try:
                result["price_comparison"] = get_price_comparison(
                    sigungu_code=sigungu_code,
                    advertised_deposit_krw=listing.get("deposit_krw") or 0,
                    advertised_monthly_rent_krw=listing["monthly_rent_krw"],
                )
            except Exception as e:
                result["price_comparison"] = {"note": f"시세 조회 실패: {type(e).__name__}"}
                
        store[verification_id].update({
            "status": "completed", "result": result,
            "completed_at": datetime.now(),
        })
    except Exception as e:
        store[verification_id]["status"] = "failed"
        store[verification_id]["error"] = str(e)

router = APIRouter(prefix="/listings", tags=["listings"])

@router.get("")                                              # 매물 목록 (34건)
def list_all_listings():
    return ok({"listings": load_listings()})

@router.post("", status_code=201)                            # 3-1 매물 등록
def create_listing():
    return ok({"TODO": "매물 등록"})

@router.get("/{listing_id}")                                 # 3-2 매물 조회
def get_listing(listing_id: str):
    listing = get_listing_data(listing_id)
    if not listing:
        raise HTTPException(404, "없는 매물입니다")
    return ok(listing)

@router.delete("/{listing_id}", status_code=204)             # 3-2 매물 삭제
def delete_listing(listing_id: str):
    return

@router.post("/{listing_id}/images", status_code=201)        # 3-3 이미지 업로드
def upload_image(listing_id: str):
    return ok({"TODO": "이미지 업로드"})

@router.post("/{listing_id}/verification", status_code=202)  # 4-1 대조 요청
def request_verification(listing_id: str, background_tasks: BackgroundTasks):
    listing = get_listing_data(listing_id)
    if not listing:
        raise HTTPException(404, "없는 매물입니다")
    
    verification_id = f"vrf_{uuid.uuid4().hex[:8]}"
    
    store[verification_id] = {
        "listing_id": listing_id,
        "status": "pending",
        "requested_at": datetime.now(),
    }
    
    background_tasks.add_task(run_verification_task, verification_id, listing)
    
    return ok({
        "verification_id": verification_id,
        "listing_id": listing_id,
        "status": "pending",
    })

@router.get("/{listing_id}/report")                          # 5-1 리포트 조회
def get_report(listing_id: str):
    return ok({"TODO": "리포트"})