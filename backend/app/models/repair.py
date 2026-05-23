from sqlalchemy import Column, Integer, ForeignKey, DateTime, Boolean, String, Float
from datetime import datetime
from app.db.database import Base


class Repair(Base):
    __tablename__ = "repairs"

    id = Column(Integer, primary_key=True, index=True)

    pothole_id = Column(Integer, ForeignKey("potholes.id"))
    road_id = Column(Integer, ForeignKey("roads.id"))

    repaired_at = Column(DateTime, default=datetime.utcnow)

    repair_type = Column(String, default="unknown")

    confirmed_fixed = Column(Boolean, default=False)
    recurrence_detected = Column(Boolean, default=False)

    lifespan_days = Column(Float, nullable=True)

    notes = Column(String, nullable=True)