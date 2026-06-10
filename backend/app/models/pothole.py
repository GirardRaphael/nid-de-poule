from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, Float, Integer, String

from app.core.status import PotholeStatus
from app.db.database import Base


class Pothole(Base):
    __tablename__ = "potholes"
    __table_args__ = (
        CheckConstraint("latitude >= -90 AND latitude <= 90", name="ck_pothole_latitude"),
        CheckConstraint("longitude >= -180 AND longitude <= 180", name="ck_pothole_longitude"),
        CheckConstraint("severity_score >= 1 AND severity_score <= 5", name="ck_pothole_severity"),
    )

    id = Column(Integer, primary_key=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    road_name = Column(String(160), nullable=False, index=True)
    city = Column(String(120), nullable=False, index=True)

    severity_label = Column(String(80), nullable=False)
    severity_score = Column(Integer, nullable=False)

    width_cm = Column(Float, nullable=True)
    depth_cm = Column(Float, nullable=True)

    description = Column(String(1000), nullable=True)
    image_url = Column(String(2048), nullable=True)

    immediate_risk = Column(Boolean, default=False)
    vehicle_damage_risk = Column(Boolean, default=False)

    status = Column(String(24), default=PotholeStatus.REPORTED.value, nullable=False, index=True)
    confidence_score = Column(Float, default=50.0, nullable=False)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
