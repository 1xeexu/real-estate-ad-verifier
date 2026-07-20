# backend/app/models/comparison.py

from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Comparison(Base):
    __tablename__ = "comparisons"

    comparison_id      = Column(Integer, primary_key = True, index = True)
    verification_id    = Column(Integer, ForeignKey("verifications.verification_id"))
    field              = Column(String(50))     # 예: "exclusive_area_m2"
    label              = Column(String(50))     # 예: "전용면적"
    advertised_value   = Column(Float)          # 광고 표시값
    ledger_value       = Column(Float)          # 대장(장부)값
    unit               = Column(String(20))
    match              = Column(Boolean)        # 일치 여부 (판단 아님, 사실)
    difference         = Column(Float)          # 차이값
    difference_percent = Column(Float)
    note               = Column(String(300))    # 대조 불가 등 비고

    verification = relationship("Verification", back_populates = "comparisons")