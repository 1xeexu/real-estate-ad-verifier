# backend/app/models/lising.py

from sqlalchemy import Column, Integer, String, Float, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Listing(Base):
    __tablename__ = "listings"
	
    listing_id         = Column(Integer, primary_key = True, index = True)
    address_road       = Column(String(300), nullable = False)   # 도로명 주소
    advertised_area_m2 = Column(Float)                           # 광고 표시 면적(㎡)
    advertised_floor   = Column(Integer)                         # 광고 표시 층
    deposit_krw        = Column(Integer)                         # 보증금
    monthly_rent_krw   = Column(Integer)                         # 월세
    ad_text            = Column(String(2000))                    # 광고 텍스트 전문
    created_at         = Column(DateTime, server_default = func.now())

    images        = relationship("Image", back_populates = "listing")
    verifications = relationship("Verification", back_populates = "listing")