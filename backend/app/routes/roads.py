from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.road import RoadSegment
from app.models.pothole import Pothole
from app.models.repair import Repair
from app.services.road_analytics import recalculate_road_analytics
from app.services.road_explainer import (
    build_road_recommendation,
    build_road_explanation,
)

router = APIRouter(prefix="/roads", tags=["Roads"])


@router.get("/")
def get_roads(db: Session = Depends(get_db)):
    return db.query(RoadSegment).all()


@router.get("/{road_id}")
def get_road(road_id: int, db: Session = Depends(get_db)):
    road = db.query(RoadSegment).filter(RoadSegment.id == road_id).first()

    if not road:
        raise HTTPException(status_code=404, detail="Road not found")

    potholes = (
        db.query(Pothole)
        .filter(
            Pothole.road_name == road.road_name,
            Pothole.city == road.city,
        )
        .all()
    )

    repairs = db.query(Repair).filter(Repair.road_id == road.id).all()

    recommendation = build_road_recommendation(road)
    explanation = build_road_explanation(road)

    return {
        "road": road,
        "potholes": potholes,
        "repairs": repairs,
        "recommendation": recommendation,
        "explanation": explanation,
    }


@router.post("/{road_id}/recalculate")
def recalculate_road(road_id: int, db: Session = Depends(get_db)):
    road = db.query(RoadSegment).filter(RoadSegment.id == road_id).first()

    if not road:
        raise HTTPException(status_code=404, detail="Road not found")

    updated_road = recalculate_road_analytics(db, road)
    db.commit()
    db.refresh(updated_road)
    return updated_road
