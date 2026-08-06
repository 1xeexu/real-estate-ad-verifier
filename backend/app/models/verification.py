# backend/app/models/verification.py

import uuid
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_verification_id():
    return f"vrf_{uuid.uuid4().hex[:8]}"   # 예: "vrf_8f3d2b1c"

class Verification(Base):
    __tablename__ = "verifications"
    
    verification_id    = Column(String(40), primary_key = True, default = generate_verification_id)
    listing_id         = Column(String(40), ForeignKey("listings.listing_id"))
    status             = Column(String(20), default = "pending")       # pending/processing/completed/failed
    price_comparison   = Column(JSON)
    disclosure_check   = Column(JSON)
    mismatch_count     = Column(Integer, default = 0)
    unverifiable_count = Column(Integer, default = 0)
    created_at         = Column(DateTime, server_default = func.now())
    completed_at       = Column(DateTime)

    listing     = relationship("Listing", back_populates = "verifications")
    comparisons = relationship("Comparison", back_populates = "verification")