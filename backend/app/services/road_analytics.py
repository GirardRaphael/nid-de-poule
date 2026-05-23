from sqlalchemy.orm import Session

from app.models.pothole import Pothole
from app.models.road import RoadSegment


def get_traffic_bonus(traffic_level: str) -> int:
    traffic_map = {
        "low": 0,
        "medium": 5,
        "high": 10,
        "critical": 15,
    }
    return traffic_map.get((traffic_level or "medium").lower(), 5)


def get_traffic_weight(traffic_level: str) -> int:
    traffic_map = {
        "low": 5,
        "medium": 10,
        "high": 20,
        "critical": 30,
    }
    return traffic_map.get((traffic_level or "medium").lower(), 10)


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
    elif priority_score <= 50:
        return "planned maintenance"
    elif priority_score <= 75:
        return "important repair needed"
    elif priority_score <= 100:
        return "urgent repair needed"
    return "immediate intervention required"


def recalculate_road_analytics(db: Session, road: RoadSegment) -> RoadSegment:
    potholes = (
        db.query(Pothole)
        .filter(
            Pothole.road_name == road.road_name,
            Pothole.city == road.city,
        )
        .all()
    )

    pothole_count = len(potholes)

    avg_severity = 0.0
    if pothole_count > 0:
        avg_severity = sum((p.severity_score or 0) for p in potholes) / pothole_count

    recurring_count = sum(1 for p in potholes if p.status == "reappeared")
    immediate_risk_count = sum(1 for p in potholes if p.immediate_risk is True)

    road.pothole_count = pothole_count
    road.avg_severity = round(avg_severity, 2)
    road.damage_percentage = calculate_damage_percentage(
        pothole_count=pothole_count,
        avg_severity=avg_severity,
        recurring_count=recurring_count,
        traffic_level=road.traffic_level,
    )
    road.repair_priority_score = calculate_priority_score(
        pothole_count=pothole_count,
        avg_severity=avg_severity,
        recurring_count=recurring_count,
        immediate_risk_count=immediate_risk_count,
        traffic_level=road.traffic_level,
    )
    road.urgency_level = get_urgency_level(road.repair_priority_score)

    db.add(road)
    db.commit()
    db.refresh(road)

    return road


def get_or_create_road(db: Session, road_name: str, city: str) -> RoadSegment:
    road = (
        db.query(RoadSegment)
        .filter(
            RoadSegment.road_name == road_name,
            RoadSegment.city == city,
        )
        .first()
    )

    if not road:
        road = RoadSegment(
            road_name=road_name,
            city=city,
            traffic_level="medium",
        )
        db.add(road)
        db.commit()
        db.refresh(road)

    return road
