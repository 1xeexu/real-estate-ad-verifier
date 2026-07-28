# backend/app/routers/listings.py

import uuid
from fastapi import APIRouter, BackgroundTasks
from app.core.response import ok
from datetime import datetime
from app.core.mock_store import store
from app.services.comparison_service import run_comparison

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

def run_verification_task(verification_id: str, ad_text: str):
    """백그라운드에서 실제 대조 실행 → store에 결과 저장"""
    try:
        store[verification_id]["status"] = "processing"
        result = run_comparison(ad_text, SAMPLE_LEDGER, dong_ho="201")
        store[verification_id].update({
            "status": "completed",
            "result": result,
            "completed_at": datetime.now(),
        })
    except Exception as e:
        store[verification_id]["status"] = "failed"
        store[verification_id]["error"] = str(e)

router = APIRouter(prefix="/listings", tags=["listings"])

@router.post("", status_code=201)                            # 3-1 매물 등록
def create_listing():
    return ok({"TODO": "매물 등록"})

@router.get("/{listing_id}")                                 # 3-2 매물 조회
def get_listing(listing_id: str):
    return ok({"TODO": "매물 조회", "listing_id": listing_id})

@router.delete("/{listing_id}", status_code=204)             # 3-2 매물 삭제
def delete_listing(listing_id: str):
    return

@router.post("/{listing_id}/images", status_code=201)        # 3-3 이미지 업로드
def upload_image(listing_id: str):
    return ok({"TODO": "이미지 업로드"})

@router.post("/{listing_id}/verification", status_code=202)  # 4-1 대조 요청
def request_verification(listing_id: str, background_tasks: BackgroundTasks):
    verification_id = f"vrf_{uuid.uuid4().hex[:8]}"
    
    # 임시 광고 텍스트 (listings 테이블의 ad_text)
    ad_text = "전용 28.1㎡, 2층, 다가구주택, 2011년 3월 15일 사용승인 원룸입니다"
    
    store[verification_id] = {
        "listing_id": listing_id,
        "status": "pending",
        "requested_at": datetime.now(),
    }
    
    background_tasks.add_task(run_verification_task, verification_id, ad_text)
    
    return ok({
        "verification_id": verification_id,
        "listing_id": listing_id,
        "status": "pending",
    })

@router.get("/{listing_id}/report")                          # 5-1 리포트 조회
def get_report(listing_id: str):
    return ok({"TODO": "리포트"})