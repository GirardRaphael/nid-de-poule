from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String

from app.db.database import Base


class AgentLog(Base):
    __tablename__ = "agent_logs"

    id = Column(Integer, primary_key=True, index=True)

    pothole_id = Column(Integer, ForeignKey("potholes.id"), nullable=True, index=True)
    road_id = Column(Integer, ForeignKey("roads.id"), nullable=True, index=True)

    escalation_level = Column(String, index=True)
    summary = Column(String)
    sent_to = Column(String, nullable=True)

    delivery_status = Column(String, default="pending")
    acknowledgement_status = Column(String, default="unacknowledged")

    follow_up_required = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
