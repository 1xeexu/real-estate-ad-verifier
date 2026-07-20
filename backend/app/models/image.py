# backend/app/models/image.py

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base

class Image(Base):
	__tablename__ = "images"
	
	image_id = Column(Integer, primary_key = True, index = True)
	listing_id = Column(Integer, ForeignKey("listings.listing_id"))
	image_url = Column(String(500))
	width = Column(Integer)
	height = Column(Integer)
	created_at = Column(DateTime, server_default = func.now())
	
	listing = relationship("Listing", back_populates = "images")