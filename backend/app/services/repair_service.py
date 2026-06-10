from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.status import PotholeStatus
from app.models.pothole import Pothole
from app.models.repair import Repair
from app.models.road import RoadSegment


def _utc_now_for_column() -> datetime:
    # SQLite returns naive datetimes even when values represent UTC.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def mark_as_repaired(db: Session, pothole: Pothole, road: RoadSegment) -> Repair:
    pothole.status = PotholeStatus.REPAIRED.value
    repair = Repair(
        pothole_id=pothole.id,
        road_id=road.id,
        repaired_at=_utc_now_for_column(),
        repair_type="unknown",
        confirmed_fixed=True,
    )
    db.add_all([pothole, repair])
    db.flush()
    return repair


def mark_as_reappeared(db: Session, pothole: Pothole) -> Repair | None:
    pothole.status = PotholeStatus.REAPPEARED.value
    repair = (
        db.query(Repair)
        .filter(Repair.pothole_id == pothole.id)
        .order_by(Repair.repaired_at.desc())
        .first()
    )
    if repair:
        repair.recurrence_detected = True
        repair.lifespan_days = max(0, (_utc_now_for_column() - repair.repaired_at).days)
        db.add(repair)

    db.add(pothole)
    db.flush()
    return repair
