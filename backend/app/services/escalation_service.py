from sqlalchemy.orm import Session

from app.models.agent_log import AgentLog
from app.models.pothole import Pothole
from app.models.road import RoadSegment
from app.models.confirmation import Confirmation


def determine_escalation_level(
    pothole: Pothole,
    confirmation_count: int,
) -> str:
    if pothole.immediate_risk and (pothole.severity_score or 0) >= 4:
        return "immediate"
    if (pothole.severity_score or 0) >= 4 or confirmation_count >= 3:
        return "urgent"
    return "review"


def build_pothole_summary(
    pothole: Pothole,
    road: RoadSegment,
    confirmation_count: int,
) -> str:
    return (
        f"Pothole reported on {road.road_name}, {road.city}. "
        f"Severity: {pothole.severity_label} ({pothole.severity_score}). "
        f"Immediate risk: {'yes' if pothole.immediate_risk else 'no'}. "
        f"Vehicle damage risk: {'yes' if pothole.vehicle_damage_risk else 'no'}. "
        f"Confidence score: {pothole.confidence_score}. "
        f"User confirmations: {confirmation_count}. "
        f"Road damage percentage: {road.damage_percentage}%. "
        f"Road urgency: {road.urgency_level}."
    )


def create_escalation_for_pothole(
    db: Session,
    pothole: Pothole,
    road: RoadSegment,
    sent_to: str | None = None,
) -> AgentLog:
    confirmation_count = (
        db.query(Confirmation)
        .filter(Confirmation.pothole_id == pothole.id)
        .count()
    )

    escalation_level = determine_escalation_level(pothole, confirmation_count)
    summary = build_pothole_summary(pothole, road, confirmation_count)

    log = AgentLog(
        pothole_id=pothole.id,
        road_id=road.id,
        escalation_level=escalation_level,
        summary=summary,
        sent_to=sent_to,
        delivery_status="pending",
        acknowledgement_status="unacknowledged",
        follow_up_required=escalation_level in {"urgent", "immediate"},
    )

    db.add(log)
    db.commit()
    db.refresh(log)

    return log