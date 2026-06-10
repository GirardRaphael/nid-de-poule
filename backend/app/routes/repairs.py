from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.pothole import Pothole
from app.services.repair_service import mark_as_reappeared, mark_as_repaired
from app.services.road_analytics import get_or_create_road, recalculate_road_analytics

router = APIRouter(prefix="/repairs", tags=["Repairs"])


@router.post("/{pothole_id}/mark-repaired")
def repair_pothole(pothole_id: int, db: Session = Depends(get_db)):
    pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()
    if not pothole:
        raise HTTPException(status_code=404, detail="Pothole not found")

    road = get_or_create_road(db, pothole.road_name, pothole.city)
    repair = mark_as_repaired(db, pothole, road)
    recalculate_road_analytics(db, road)
    db.commit()
    db.refresh(repair)
    return repair


@router.post("/{pothole_id}/mark-reappeared")
def pothole_reappeared(pothole_id: int, db: Session = Depends(get_db)):
    pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()
    if not pothole:
        raise HTTPException(status_code=404, detail="Pothole not found")

    repair = mark_as_reappeared(db, pothole)
    road = get_or_create_road(db, pothole.road_name, pothole.city)
    recalculate_road_analytics(db, road)
    db.commit()
    return {
        "message": "Pothole marked as reappeared",
        "repair_id": repair.id if repair else None,
    }
