from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.pothole import Pothole
from app.models.confirmation import Confirmation
from app.services.confirmation_service import add_confirmation
from app.services.road_analytics import get_or_create_road, recalculate_road_analytics

router = APIRouter(prefix="/confirmations", tags=["Confirmations"])


@router.post("/{pothole_id}")
def confirm_pothole(pothole_id: int, data: dict, db: Session = Depends(get_db)):
    pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()

    if not pothole:
        raise HTTPException(status_code=404, detail="Pothole not found")

    action = data.get("action")
    user_id = data.get("user_id")

    allowed_actions = {"confirm", "deny", "fixed", "reappeared"}
    if action not in allowed_actions:
        raise HTTPException(
            status_code=400,
            detail="action must be one of: confirm, deny, fixed, reappeared",
        )

    confirmation = add_confirmation(db, pothole, action=action, user_id=user_id)

    road = get_or_create_road(db, pothole.road_name, pothole.city)
    recalculate_road_analytics(db, road)

    return {
        "confirmation": confirmation,
        "updated_pothole": pothole,
    }


@router.get("/{pothole_id}")
def get_confirmations_for_pothole(pothole_id: int, db: Session = Depends(get_db)):
    pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()

    if not pothole:
        raise HTTPException(status_code=404, detail="Pothole not found")

    confirmations = (
        db.query(Confirmation)
        .filter(Confirmation.pothole_id == pothole_id)
        .all()
    )

    return {
        "pothole_id": pothole_id,
        "confidence_score": pothole.confidence_score,
        "status": pothole.status,
        "confirmations": confirmations,
    }