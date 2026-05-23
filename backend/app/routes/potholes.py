from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.pothole import Pothole
from app.services.road_analytics import get_or_create_road, recalculate_road_analytics

router = APIRouter(prefix="/potholes", tags=["Potholes"])


@router.post("/")
def create_pothole(data: dict, db: Session = Depends(get_db)):
    road_name = data.get("road_name")
    city = data.get("city")

    if not road_name or not city:
        raise HTTPException(status_code=400, detail="road_name and city are required")

    pothole = Pothole(**data)
    db.add(pothole)
    db.commit()
    db.refresh(pothole)

    road = get_or_create_road(db, road_name=road_name, city=city)
    recalculate_road_analytics(db, road)

    return pothole


@router.get("/")
def get_potholes(db: Session = Depends(get_db)):
    return db.query(Pothole).all()


@router.patch("/{pothole_id}/status")
def update_pothole_status(pothole_id: int, data: dict, db: Session = Depends(get_db)):
    pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()

    if not pothole:
        raise HTTPException(status_code=404, detail="Pothole not found")

    new_status = data.get("status")
    if not new_status:
        raise HTTPException(status_code=400, detail="status is required")

    pothole.status = new_status
    db.add(pothole)
    db.commit()
    db.refresh(pothole)

    road = get_or_create_road(db, road_name=pothole.road_name, city=pothole.city)
    recalculate_road_analytics(db, road)

    return pothole