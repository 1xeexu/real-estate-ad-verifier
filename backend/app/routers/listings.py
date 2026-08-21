# backend/app/routers/listings.py

import uuid
from fastapi import APIRouter, BackgroundTasks, HTTPException
from app.core.response import ok
from datetime import datetime
import concurrent.futures
from app.core.mock_store import store
from app.services.comparison_service import run_structured_comparison, run_disclosure_check
from app.services.ledger_risk_service import analyze_ledger_risk
from app.services.checklist_service import generate_checklist
from app.services.listing_store import load_listings, get_listing as get_listing_data
from app.services.price_service import get_price_comparison, SUWON_SIGUNGU_CODE
from app.services.address_service import resolve_address_to_params
from app.services.ledger_cache_service import get_ledger_data_with_cache
from app.services.ledger_risk_service import analyze_ledger_risk
from app.core.database import SessionLocal

def _resolve_sigungu(address: str) -> str | None:
    """주소에서 수원 구 이름 찾아 시군구 코드 반환."""
    for gu, code in SUWON_SIGUNGU_CODE.items():
        if gu in address:
            return code
    return None

def _get_price_with_timeout(sigungu_code, deposit, rent, timeout=10):
    """실거래가 조회를 timeout 걸어서 실행"""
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
        except Exception:
            return {"note": "실거래가를 조회할 수 없습니다"}
        
def run_verification_task(verification_id: str, listing: dict):
    """백그라운드에서 실제 대장 대조 + 가격 비교 → store에 결과 저장"""
    try:
        store[verification_id]["status"] = "processing"

        # 주소 → 대장 파라미터 변환
        params = resolve_address_to_params(listing["address"])

        # 실제 대장 조회 (캐시 사용)
        ledger_data = None
        if params:
            db = SessionLocal()
            try:
                ledger_data = get_ledger_data_with_cache(
                    db,
                    sigungu_code=params["sigungu_code"],
                    bjdong_code=params["bjdong_code"],
                    bun=params["bun"],
                    ji=params["ji"],
                    dong_ho=None,   # CSV에 호수 없음
                )
            except Exception as e:
                ledger_data = None
                ledger_error = f"대장 조회 실패: {type(e).__name__}"
            finally:
                db.close()

        # 대조 (실제 대장으로)
        if ledger_data:
            result = run_structured_comparison(
                listing,
                ledger_data,
                dong_ho=None,
            )

            result["ledger_risk"] = analyze_ledger_risk(
                ledger_data
            )
        else:
            result = {
                "comparisons": [],
                "matched_count": 0,
                "mismatch_count": 0,
                "unverifiable_count": 0,
                "extraction_method": "structured",
                "note": (
                    "대장 조회 불가 "
                    "(주소 변환 실패 또는 API 오류)"
                ),
                "ledger_risk": {
                    "status": "unavailable",
                    "signals": [],
                    "signal_count": 0,
                    "has_check_required": False,
                    "note": (
                        "대장 조회 불가로 대장 기반 "
                        "위험정보를 확인할 수 없습니다."
                    ),
                },
            }

        # 과장표현/명시의무 탐지 추가
        result["disclosure_check"] = run_disclosure_check(
            listing["ad_text"],
            listing,
        )
        
        # 현장 확인 체크리스트 생성 (대조·과장·명시의무 결과를 재료로 사용)
        result["checklist"] = generate_checklist(listing, result)
        
        # 가격 비교 (timeout 10초)
        sigungu_code = _resolve_sigungu(listing["address"])
        if sigungu_code and listing.get("monthly_rent_krw"):
            result["price_comparison"] = _get_price_with_timeout(
                sigungu_code,
                listing.get("deposit_krw") or 0,
                listing["monthly_rent_krw"],
            )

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

@router.get("/{listing_id}")                                 # 3-2 매물 조회
def get_listing(listing_id: str):
    listing = get_listing_data(listing_id)
    if not listing:
        raise HTTPException(404, "없는 매물입니다")
    return ok(listing)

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