from app.models.road import RoadSegment


def build_road_recommendation(road: RoadSegment) -> str:
    if road.urgency_level == "immediate intervention required":
        return "Immediate intervention is recommended."
    elif road.urgency_level == "urgent repair needed":
        return "Urgent repair is recommended."
    elif road.urgency_level == "important repair needed":
        return "Short-term repair planning is recommended."
    elif road.urgency_level == "planned maintenance":
        return "Include this road in planned maintenance."
    return "Continue monitoring this road."


def build_road_explanation(road: RoadSegment) -> str:
    reasons = []

    if (road.pothole_count or 0) >= 5:
        reasons.append(f"This road has a high pothole count ({road.pothole_count}).")
    elif (road.pothole_count or 0) > 0:
        reasons.append(f"This road currently has {road.pothole_count} reported pothole(s).")

    if (road.avg_severity or 0) >= 4:
        reasons.append(f"The average pothole severity is high ({road.avg_severity}).")
    elif (road.avg_severity or 0) >= 2:
        reasons.append(f"The average pothole severity is moderate ({road.avg_severity}).")

    if (road.damage_percentage or 0) >= 75:
        reasons.append(
            f"The estimated road damage is critical at {road.damage_percentage}%."
        )
    elif (road.damage_percentage or 0) >= 50:
        reasons.append(
            f"The road shows severe deterioration at {road.damage_percentage}%."
        )
    elif (road.damage_percentage or 0) >= 25:
        reasons.append(
            f"The road shows meaningful deterioration at {road.damage_percentage}%."
        )

    if (road.recurrence_rate or 0) >= 50:
        reasons.append(
            f"Repairs appear ineffective, with a recurrence rate of {road.recurrence_rate}%."
        )
    elif (road.failed_repairs or 0) > 0:
        reasons.append(
            f"This road has {road.failed_repairs} failed repair(s), indicating repeated issues."
        )

    if (road.avg_repair_lifespan_days or 0) > 0:
        if road.avg_repair_lifespan_days < 30:
            reasons.append(
                f"Repairs have a short average lifespan of {road.avg_repair_lifespan_days} days."
            )
        elif road.avg_repair_lifespan_days >= 90:
            reasons.append(
                f"Repairs have shown stronger durability with an average lifespan of {road.avg_repair_lifespan_days} days."
            )

    if (road.traffic_level or "").lower() in ["high", "critical"]:
        reasons.append(
            f"This road has {road.traffic_level} traffic, increasing the impact on drivers and repair priority."
        )

    if (road.repair_quality_score or 100) < 60:
        reasons.append(
            f"The repair quality score is low ({road.repair_quality_score}), suggesting temporary or weak fixes."
        )

    if not reasons:
        reasons.append("Current indicators suggest this road should continue to be monitored.")

    return " ".join(reasons)