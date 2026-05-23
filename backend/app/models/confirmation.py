from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from datetime import datetime
from app.db.database import Base


class Confirmation(Base):
    __tablename__ = "confirmations"

    id = Column(Integer, primary_key=True, index=True)
    pothole_id = Column(Integer, ForeignKey("potholes.id"), index=True)
    user_id = Column(Integer, nullable=True)
    action = Column(String, index=True)  # confirm, deny, fixed, reappeared
    created_at = Column(DateTime, default=datetime.utcnow)