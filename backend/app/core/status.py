from enum import StrEnum


class PotholeStatus(StrEnum):
    REPORTED = "reported"
    CONFIRMED = "confirmed"
    DISPUTED = "disputed"
    REPAIRED = "repaired"
    REAPPEARED = "reappeared"


class ConfirmationAction(StrEnum):
    CONFIRM = "confirm"
    DENY = "deny"
    FIXED = "fixed"
    REAPPEARED = "reappeared"


# All user-facing lists, alerts, and road-condition calculations use this same set.
ACTIVE_POTHOLE_STATUSES = {
    PotholeStatus.REPORTED.value,
    PotholeStatus.CONFIRMED.value,
    PotholeStatus.REAPPEARED.value,
}


def status_for_confirmation(action: ConfirmationAction, confidence_score: float) -> str:
    if action == ConfirmationAction.FIXED:
        return PotholeStatus.REPAIRED.value
    if action == ConfirmationAction.REAPPEARED:
        return PotholeStatus.REAPPEARED.value
    if action == ConfirmationAction.DENY and confidence_score < 30:
        return PotholeStatus.DISPUTED.value
    if action == ConfirmationAction.CONFIRM:
        return PotholeStatus.CONFIRMED.value
    return PotholeStatus.REPORTED.value
