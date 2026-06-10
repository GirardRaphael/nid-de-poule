from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.confirmation import Confirmation
from app.models.pothole import Pothole
from app.schemas.confirmation import ConfirmationCreate
from app.services.confirmation_service import add_or_update_confirmation
from app.services.road_analytics import get_or_create_road, recalculate_road_analytics

router = APIRouter(prefix="/confirmations", tags=["Confirmations"])


@router.put("/{pothole_id}")
@router.post("/{pothole_id}", status_code=status.HTTP_200_OK)
def confirm_pothole(
    pothole_id: int,
    data: ConfirmationCreate,
    db: Session = Depends(get_db),
):
    pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()
    if not pothole:
        raise HTTPException(status_code=404, detail="Pothole not found")

    confirmation, created = add_or_update_confirmation(
        db,
        pothole,
        action=data.action,
        user_id=data.user_id,
    )
    road = get_or_create_road(db, pothole.road_name, pothole.city)
    recalculate_road_analytics(db, road)
    db.commit()
    db.refresh(confirmation)
    db.refresh(pothole)

    return {
        "confirmation": confirmation,
        "created": created,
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
        .order_by(Confirmation.updated_at.desc())
        .all()
    )
    return {
        "pothole_id": pothole_id,
        "confidence_score": pothole.confidence_score,
        "status": pothole.status,
        "unique_confirmation_count": len(confirmations),
        "confirmations": confirmations,
    }
