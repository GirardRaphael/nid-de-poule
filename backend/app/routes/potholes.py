from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.status import ACTIVE_POTHOLE_STATUSES
from app.db.database import get_db
from app.models.pothole import Pothole
from app.schemas.pothole import PotholeCreate, PotholeStatusUpdate
from app.services.road_analytics import get_or_create_road, recalculate_road_analytics

router = APIRouter(prefix="/potholes", tags=["Potholes"])


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_pothole(data: PotholeCreate, db: Session = Depends(get_db)):
    road = get_or_create_road(db, data.road_name, data.city)
    values = data.model_dump(mode="json")
    values["road_name"] = road.road_name
    values["city"] = road.city

    pothole = Pothole(**values)
    db.add(pothole)
    db.flush()
    recalculate_road_analytics(db, road)
    db.commit()
    db.refresh(pothole)
    return pothole


@router.get("/")
def get_potholes(
    active_only: bool = Query(default=True),
    city: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    query = db.query(Pothole)
    if active_only:
        query = query.filter(Pothole.status.in_(ACTIVE_POTHOLE_STATUSES))
    if city:
        query = query.filter(Pothole.city == city)
    return query.order_by(Pothole.created_at.desc()).all()


@router.patch("/{pothole_id}/status")
def update_pothole_status(
    pothole_id: int,
    data: PotholeStatusUpdate,
    db: Session = Depends(get_db),
):
    pothole = db.query(Pothole).filter(Pothole.id == pothole_id).first()
    if not pothole:
        raise HTTPException(status_code=404, detail="Pothole not found")

    pothole.status = data.status.value
    road = get_or_create_road(db, pothole.road_name, pothole.city)
    recalculate_road_analytics(db, road)
    db.commit()
    db.refresh(pothole)
    return pothole
