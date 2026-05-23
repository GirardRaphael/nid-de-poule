from sqlalchemy import Column, Integer, String, Float
from app.db.database import Base


class RoadSegment(Base):
    __tablename__ = "roads"

    id = Column(Integer, primary_key=True, index=True)
    road_name = Column(String, index=True)
    city = Column(String, index=True)

    pothole_count = Column(Integer, default=0)
    avg_severity = Column(Float, default=0.0)

    damage_percentage = Column(Float, default=0.0)

    traffic_level = Column(String, default="medium")

    repair_priority_score = Column(Float, default=0.0)
    urgency_level = Column(String, default="monitor")

    repair_quality_score = Column(Float, default=100.0)

    total_repairs = Column(Integer, default=0)
    failed_repairs = Column(Integer, default=0)
    recurrence_rate = Column(Float, default=0.0)
    avg_repair_lifespan_days = Column(Float, default=0.0)