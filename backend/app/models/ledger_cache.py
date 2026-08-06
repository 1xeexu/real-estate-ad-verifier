# backend/app/models/ledger_cache.py

from sqlalchemy import Column, Integer, String, DateTime, JSON, func
from app.core.database import Base

class LedgerCache(Base):
    __tablename__ = "ledger_cache"

    cache_id    = Column(Integer, primary_key = True, index = True)
    address_key = Column(String(300), unique = True, index = True)   # 주소 기준 캐시 키
    ledger_json = Column(JSON)                                       # 건축물대장 원본 응답
    fetched_at  = Column(DateTime, server_default = func.now())