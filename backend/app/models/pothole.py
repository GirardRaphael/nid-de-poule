from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime
from datetime import datetime
from app.db.database import Base


class Pothole(Base):
    __tablename__ = "potholes"

    id = Column(Integer, primary_key=True, index=True)
    latitude = Column(Float)
    longitude = Column(Float)
    road_name = Column(String)
    city = Column(String)

    severity_label = Column(String)
    severity_score = Column(Integer)

    width_cm = Column(Float, nullable=True)
    depth_cm = Column(Float, nullable=True)

    description = Column(String, nullable=True)
    image_url = Column(String, nullable=True)

    immediate_risk = Column(Boolean, default=False)
    vehicle_damage_risk = Column(Boolean, default=False)

    status = Column(String, default="reported")
    confidence_score = Column(Float, default=50.0)

    created_at = Column(DateTime, default=datetime.utcnow)