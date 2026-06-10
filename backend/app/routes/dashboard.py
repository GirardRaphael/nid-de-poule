from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.road import RoadSegment

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    roads = db.query(RoadSegment).all()

    total_roads = len(roads)
    urgent_roads = sum(
        1 for r in roads
        if r.urgency_level in ["urgent repair needed", "immediate intervention required"]
    )
    poor_quality_roads = sum(
        1
        for road in roads
        if road.repair_quality_score is not None and road.repair_quality_score < 60
    )
    total_potholes = sum((r.pothole_count or 0) for r in roads)

    avg_damage = 0.0
    if total_roads > 0:
        avg_damage = sum((r.damage_percentage or 0) for r in roads) / total_roads

    return {
        "total_roads": total_roads,
        "urgent_roads": urgent_roads,
        "poor_quality_roads": poor_quality_roads,
        "total_potholes": total_potholes,
        "average_damage_percentage": round(avg_damage, 2),
    }


@router.get("/worst-roads")
def worst_roads(db: Session = Depends(get_db), limit: int = 10):
    roads = (
        db.query(RoadSegment)
        .order_by(RoadSegment.damage_percentage.desc())
        .limit(limit)
        .all()
    )
    return roads


@router.get("/urgent-roads")
def urgent_roads(db: Session = Depends(get_db)):
    roads = (
        db.query(RoadSegment)
        .filter(
            RoadSegment.urgency_level.in_(
                ["urgent repair needed", "immediate intervention required"]
            )
        )
        .order_by(RoadSegment.repair_priority_score.desc())
        .all()
    )
    return roads


@router.get("/poor-repair-quality")
def poor_repair_quality_roads(db: Session = Depends(get_db), threshold: float = 60):
    roads = (
        db.query(RoadSegment)
        .filter(RoadSegment.repair_quality_score < threshold)
        .order_by(RoadSegment.repair_quality_score.asc())
        .all()
    )
    return roads


@router.get("/recurring-failures")
def recurring_failure_roads(db: Session = Depends(get_db)):
    roads = (
        db.query(RoadSegment)
        .filter(RoadSegment.failed_repairs > 0)
        .order_by(RoadSegment.failed_repairs.desc(), RoadSegment.recurrence_rate.desc())
        .all()
    )
    return roads
