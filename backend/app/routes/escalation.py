from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.pothole import Pothole
from app.models.agent_log import AgentLog
from app.services.road_analytics import get_or_create_road
from app.services.escalation_service import create_escalation_for_pothole

router = APIRouter(prefix="/escalation", tags=["Escalation"])


@router.post("/pothole/{pothole_id}")
def escalate_pothole(pothole_id: int, data: dict | None = None, db: Session = Depends(get_db)):
    pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()

    if not pothole:
        raise HTTPException(status_code=404, detail="Pothole not found")

    road = get_or_create_road(db, pothole.road_name, pothole.city)

    sent_to = None
    if data:
        sent_to = data.get("sent_to")

    log = create_escalation_for_pothole(
        db=db,
        pothole=pothole,
        road=road,
        sent_to=sent_to,
    )

    return log


@router.get("/logs")
def get_escalation_logs(db: Session = Depends(get_db)):
    return db.query(AgentLog).order_by(AgentLog.created_at.desc()).all()


@router.get("/logs/{log_id}")
def get_escalation_log(log_id: int, db: Session = Depends(get_db)):
    log = db.query(AgentLog).filter(AgentLog.id == log_id).first()

    if not log:
        raise HTTPException(status_code=404, detail="Escalation log not found")

    return log


@router.patch("/logs/{log_id}")
def update_escalation_log(log_id: int, data: dict, db: Session = Depends(get_db)):
    log = db.query(AgentLog).filter(AgentLog.id == log_id).first()

    if not log:
        raise HTTPException(status_code=404, detail="Escalation log not found")

    if "delivery_status" in data:
        log.delivery_status = data["delivery_status"]

    if "acknowledgement_status" in data:
        log.acknowledgement_status = data["acknowledgement_status"]

    if "follow_up_required" in data:
        log.follow_up_required = data["follow_up_required"]

    if "sent_to" in data:
        log.sent_to = data["sent_to"]

    db.add(log)
    db.commit()
    db.refresh(log)

    return log