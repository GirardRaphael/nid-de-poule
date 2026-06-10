from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String

from app.db.database import Base


class Repair(Base):
    __tablename__ = "repairs"

    id = Column(Integer, primary_key=True, index=True)

    pothole_id = Column(Integer, ForeignKey("potholes.id"), nullable=False, index=True)
    road_id = Column(Integer, ForeignKey("roads.id"), nullable=False, index=True)

    repaired_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    repair_type = Column(String, default="unknown")

    confirmed_fixed = Column(Boolean, default=False)
    recurrence_detected = Column(Boolean, default=False)

    lifespan_days = Column(Float, nullable=True)

    notes = Column(String, nullable=True)
