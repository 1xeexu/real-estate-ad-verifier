# app/routers/listings.py

from fastapi import APIRouter
from app.core.response import ok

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

@router.post("/{listing_id}/verification", status_code=202)  # 4-1 대조 요청(202)
def request_verification(listing_id: str):
    return ok({"TODO": "대조 요청", "status": "pending"})

@router.get("/{listing_id}/report")                          # 5-1 리포트 조회
def get_report(listing_id: str):
    return ok({"TODO": "리포트"})