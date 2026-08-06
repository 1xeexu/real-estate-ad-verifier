# backend/app/models/listing.py

import uuid
from sqlalchemy import Column, Integer, String, Float, DateTime, func
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_listing_id():
    return f"lst_{uuid.uuid4().hex[:8]}"

class Listing(Base):
    __tablename__ = "listings"
	
    listing_id         = Column(String(40), primary_key = True, default = generate_listing_id)
    address_road       = Column(String(300), nullable = False)   # 도로명 주소
    advertised_area_m2 = Column(Float)                           # 광고 표시 면적(㎡)
    advertised_floor   = Column(Integer)                         # 광고 표시 층
    deposit_krw        = Column(Integer)                         # 보증금
    monthly_rent_krw   = Column(Integer)                         # 월세
    ad_text            = Column(String(2000))                    # 광고 텍스트 전문
    created_at         = Column(DateTime, server_default = func.now())

    images        = relationship("Image", back_populates = "listing")
    verifications = relationship("Verification", back_populates = "listing")