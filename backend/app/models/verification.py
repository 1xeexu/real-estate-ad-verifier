# backend/app/models/verification.py

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import relationship
from app.database import Base

class Verification(Base):
    __tablename__ = "verifications"
    
    verification_id    = Column(Integer, primary_key = True, index = True)
    listing_id         = Column(Integer, ForeignKey("listings.listing_id"))
    status             = Column(String(20), default = "pending")       # pending/processing/done/failed
    price_comparison   = Column(JSON)
    disclosure_check   = Column(JSON)
    mismatch_count     = Column(Integer, default = 0)
    unverifiable_count = Column(Integer, default = 0)
    created_at         = Column(DateTime, server_default = func.now())
    completed_at       = Column(DateTime)

    listing     = relationship("Listing", back_populates = "verifications")
    comparisons = relationship("Comparison", back_populates = "verification")