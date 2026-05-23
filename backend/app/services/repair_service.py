from datetime import datetime
from sqlalchemy.orm import Session

from app.models.repair import Repair
from app.models.pothole import Pothole
from app.models.road import RoadSegment


def mark_as_repaired(db: Session, pothole: Pothole, road: RoadSegment) -> Repair:
    pothole.status = "repaired"
    db.add(pothole)

    repair = Repair(
        pothole_id=pothole.id,
        road_id=road.id,
        repaired_at=datetime.utcnow(),
        repair_type="unknown",
        confirmed_fixed=True,
    )

    db.add(repair)
    db.commit()
    db.refresh(repair)

    return repair


def mark_as_reappeared(db: Session, pothole: Pothole):
    pothole.status = "reappeared"

    repair = (
        db.query(Repair)
        .filter(Repair.pothole_id == pothole.id)
        .order_by(Repair.repaired_at.desc())
        .first()
    )

    if repair:
        repair.recurrence_detected = True
        repair.lifespan_days = (datetime.utcnow() - repair.repaired_at).days
        db.add(repair)

    db.add(pothole)
    db.commit()