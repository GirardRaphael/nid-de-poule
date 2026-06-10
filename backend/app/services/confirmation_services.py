from sqlalchemy.orm import Session

from app.core.status import ConfirmationAction, status_for_confirmation
from app.models.confirmation import Confirmation
from app.models.pothole import Pothole


CONFIDENCE_WEIGHTS = {
    ConfirmationAction.CONFIRM.value: 10,
    ConfirmationAction.REAPPEARED.value: 12,
    ConfirmationAction.FIXED.value: -8,
    ConfirmationAction.DENY.value: -12,
}


def calculate_confidence_score(db: Session, pothole_id: int) -> float:
    actions = (
        db.query(Confirmation.action)
        .filter(Confirmation.pothole_id == pothole_id)
        .all()
    )
    score = 50.0 + sum(CONFIDENCE_WEIGHTS.get(action, 0) for (action,) in actions)
    return max(0.0, min(score, 100.0))


def add_or_update_confirmation(
    db: Session,
    pothole: Pothole,
    action: ConfirmationAction,
    user_id: str,
) -> tuple[Confirmation, bool]:
    confirmation = (
        db.query(Confirmation)
        .filter(
            Confirmation.pothole_id == pothole.id,
            Confirmation.user_id == user_id,
        )
        .first()
    )
    created = confirmation is None
    if confirmation is None:
        confirmation = Confirmation(pothole_id=pothole.id, user_id=user_id)

    confirmation.action = action.value
    db.add(confirmation)
    db.flush()

    pothole.confidence_score = calculate_confidence_score(db, pothole.id)
    pothole.status = status_for_confirmation(action, pothole.confidence_score)
    db.add(pothole)
    db.flush()
    return confirmation, created


# Backward-compatible import for integrations using the original service name.
add_confirmation = add_or_update_confirmation
