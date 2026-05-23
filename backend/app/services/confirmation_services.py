from sqlalchemy.orm import Session

from app.models.confirmation import Confirmation
from app.models.pothole import Pothole


def calculate_confidence_score(db: Session, pothole_id: int) -> float:
    confirmations = (
        db.query(Confirmation)
        .filter(Confirmation.pothole_id == pothole_id)
        .all()
    )

    score = 50.0

    for c in confirmations:
        if c.action == "confirm":
            score += 10
        elif c.action == "reappeared":
            score += 12
        elif c.action == "fixed":
            score -= 8
        elif c.action == "deny":
            score -= 12

    return max(0.0, min(score, 100.0))


def add_confirmation(
    db: Session,
    pothole: Pothole,
    action: str,
    user_id: int | None = None,
) -> Confirmation:
    confirmation = Confirmation(
        pothole_id=pothole.id,
        user_id=user_id,
        action=action,
    )
    db.add(confirmation)
    db.commit()
    db.refresh(confirmation)

    pothole.confidence_score = calculate_confidence_score(db, pothole.id)

    if action == "fixed":
        pothole.status = "fixed_reported"
    elif action == "reappeared":
        pothole.status = "reappeared"
    elif action == "deny" and pothole.confidence_score < 30:
        pothole.status = "disputed"
    elif action == "confirm":
        pothole.status = "confirmed"

    db.add(pothole)
    db.commit()
    db.refresh(pothole)

    return confirmation