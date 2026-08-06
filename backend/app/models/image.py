# backend/app/models/image.py

import uuid
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_image_id():
    return f"img_{uuid.uuid4().hex[:8]}"

class Image(Base):
	__tablename__ = "images"
	
	image_id = Column(String(40), primary_key = True, default = generate_image_id)
	listing_id = Column(String(40), ForeignKey("listings.listing_id"))
	image_url = Column(String(500))
	width = Column(Integer)
	height = Column(Integer)
	created_at = Column(DateTime, server_default = func.now())
	
	listing = relationship("Listing", back_populates = "images")