from sqlalchemy.orm import Session

from app.core.status import ACTIVE_POTHOLE_STATUSES
from app.models.pothole import Pothole
from app.models.repair import Repair
from app.models.road import RoadSegment


def normalize_location_name(value: str) -> str:
    return " ".join(value.casefold().split())


def get_traffic_bonus(traffic_level: str) -> int:
    return {"low": 0, "medium": 5, "high": 10, "critical": 15}.get(
        (traffic_level or "medium").lower(), 5
    )


def get_traffic_weight(traffic_level: str) -> int:
    return {"low": 5, "medium": 10, "high": 20, "critical": 30}.get(
        (traffic_level or "medium").lower(), 10
    )


def calculate_damage_percentage(
    pothole_count: int,
    avg_severity: float,
    recurring_count: int,
    traffic_level: str,
) -> float:
    damage = (
        min(pothole_count * 2, 30)
        + (avg_severity * 10)
        + (recurring_count * 5)
        + get_traffic_bonus(traffic_level)
    )
    return min(round(damage, 2), 100.0)


def calculate_priority_score(
    pothole_count: int,
    avg_severity: float,
    recurring_count: int,
    immediate_risk_count: int,
    traffic_level: str,
) -> float:
    score = (
        (pothole_count * 3)
        + (avg_severity * 10)
        + get_traffic_weight(traffic_level)
        + (recurring_count * 8)
        + (25 if immediate_risk_count > 0 else 0)
    )
    return round(score, 2)


def get_urgency_level(priority_score: float) -> str:
    if priority_score <= 25:
        return "low priority"
    if priority_score <= 50:
        return "planned maintenance"
    if priority_score <= 75:
        return "important repair needed"
    if priority_score <= 100:
        return "urgent repair needed"
    return "immediate intervention required"


def calculate_repair_quality(repairs: list[Repair]) -> tuple[int, int, float, float, float]:
    total = len(repairs)
    failed = sum(1 for repair in repairs if repair.recurrence_detected)
    recurrence_rate = round((failed / total) * 100, 2) if total else 0.0
    lifespans = [repair.lifespan_days for repair in repairs if repair.lifespan_days is not None]
    average_lifespan = round(sum(lifespans) / len(lifespans), 2) if lifespans else 0.0

    # Recurrence is the strongest quality signal; very short-lived repairs add a smaller penalty.
    lifespan_penalty = max(0.0, (30.0 - average_lifespan) / 2) if lifespans else 0.0
    quality_score = round(max(0.0, 100.0 - (recurrence_rate * 0.7) - lifespan_penalty), 2)
    return total, failed, recurrence_rate, average_lifespan, quality_score


def recalculate_road_analytics(db: Session, road: RoadSegment) -> RoadSegment:
    active_potholes = (
        db.query(Pothole)
        .filter(
            Pothole.road_name == road.road_name,
            Pothole.city == road.city,
            Pothole.status.in_(ACTIVE_POTHOLE_STATUSES),
        )
        .all()
    )
    repairs = db.query(Repair).filter(Repair.road_id == road.id).all()

    pothole_count = len(active_potholes)
    avg_severity = (
        sum((pothole.severity_score or 0) for pothole in active_potholes) / pothole_count
        if pothole_count
        else 0.0
    )
    recurring_count = sum(1 for pothole in active_potholes if pothole.status == "reappeared")
    immediate_risk_count = sum(1 for pothole in active_potholes if pothole.immediate_risk)

    road.pothole_count = pothole_count
    road.avg_severity = round(avg_severity, 2)
    road.damage_percentage = calculate_damage_percentage(
        pothole_count, avg_severity, recurring_count, road.traffic_level
    )
    road.repair_priority_score = calculate_priority_score(
        pothole_count,
        avg_severity,
        recurring_count,
        immediate_risk_count,
        road.traffic_level,
    )
    road.urgency_level = get_urgency_level(road.repair_priority_score)
    (
        road.total_repairs,
        road.failed_repairs,
        road.recurrence_rate,
        road.avg_repair_lifespan_days,
        road.repair_quality_score,
    ) = calculate_repair_quality(repairs)

    db.add(road)
    db.flush()
    return road


def get_or_create_road(db: Session, road_name: str, city: str) -> RoadSegment:
    road_name_key = normalize_location_name(road_name)
    city_key = normalize_location_name(city)
    road = (
        db.query(RoadSegment)
        .filter(
            RoadSegment.road_name_key == road_name_key,
            RoadSegment.city_key == city_key,
        )
        .first()
    )
    if road:
        return road

    road = RoadSegment(
        road_name=" ".join(road_name.split()),
        city=" ".join(city.split()),
        road_name_key=road_name_key,
        city_key=city_key,
        traffic_level="medium",
    )
    db.add(road)
    db.flush()
    return road
