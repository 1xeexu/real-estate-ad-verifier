# backend/app/models/comparison.py

from sqlalchemy import Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class Comparison(Base):
    __tablename__ = "comparisons"

    comparison_id        = Column(Integer, primary_key = True, index = True)
    verification_id      = Column(String(40), ForeignKey("verifications.verification_id"))
    field                = Column(String(50))                   # 예: "exclusive_area_m2"
    label                = Column(String(50))                   # 예: "전용면적"
    advertised_value     = Column(String(100))                  # 광고 표시값
    advertised_value_raw = Column(String(100), nullable = True) # 광고 표시값 (원본 표기)
    ledger_value         = Column(String(100))                  # 대장(장부)값
    unit                 = Column(String(20), nullable = True)  # 단위 
    ledger_field         = Column(String(100))                  # 대장 필드명
    match_status         = Column(String(20))                   # 일치 여부: match, mismatch, unverifiable
    difference           = Column(Float, nullable = True)       # 차이값
    difference_percent   = Column(Float, nullable = True)       # 차이율
    note                 = Column(String(300), nullable = True) # 대조 불가 등 비고

    verification = relationship("Verification", back_populates = "comparisons")