from sqlalchemy import Column, Float, Integer, String, UniqueConstraint

from app.db.database import Base


class RoadSegment(Base):
    __tablename__ = "roads"
    __table_args__ = (
        UniqueConstraint("road_name_key", "city_key", name="uq_road_name_city_key"),
    )

    id = Column(Integer, primary_key=True, index=True)
    road_name = Column(String(160), index=True, nullable=False)
    city = Column(String(120), index=True, nullable=False)
    road_name_key = Column(String(160), index=True, nullable=False)
    city_key = Column(String(120), index=True, nullable=False)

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
