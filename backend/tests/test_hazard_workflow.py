from app.models.confirmation import Confirmation
from app.models.road import RoadSegment


def pothole_payload(**overrides):
    payload = {
        "latitude": 45.5017,
        "longitude": -73.5673,
        "road_name": "  Rue Example  ",
        "city": " Montreal ",
        "severity_label": "Wheel breaker",
        "severity_score": 3,
        "description": "<img src=x onerror=alert(1)>",
        "immediate_risk": False,
        "vehicle_damage_risk": True,
    }
    payload.update(overrides)
    return payload


def create_pothole(client, **overrides):
    response = client.post("/potholes/", json=pothole_payload(**overrides))
    assert response.status_code == 201, response.text
    return response.json()


def test_payload_validation_and_text_normalization(client):
    invalid = client.post(
        "/potholes/",
        json=pothole_payload(latitude=100, unexpected="value"),
    )
    assert invalid.status_code == 422

    pothole = create_pothole(client)
    assert pothole["road_name"] == "Rue Example"
    assert pothole["city"] == "Montreal"
    assert pothole["description"] == "<img src=x onerror=alert(1)>"


def test_one_vote_per_identity_updates_in_place(client, db_session):
    pothole = create_pothole(client)
    vote = {"user_id": "device-test-0001", "action": "confirm"}

    first = client.put(f"/confirmations/{pothole['id']}", json=vote)
    assert first.status_code == 200
    assert first.json()["created"] is True
    assert first.json()["updated_pothole"]["confidence_score"] == 60

    vote["action"] = "deny"
    second = client.put(f"/confirmations/{pothole['id']}", json=vote)
    assert second.status_code == 200
    assert second.json()["created"] is False
    assert second.json()["updated_pothole"]["confidence_score"] == 38
    assert db_session.query(Confirmation).count() == 1


def test_repair_removes_hazard_and_recurrence_updates_quality(client, db_session):
    pothole = create_pothole(client, severity_score=5, immediate_risk=True)

    active = client.get("/potholes/").json()
    assert [item["id"] for item in active] == [pothole["id"]]

    repaired = client.post(f"/repairs/{pothole['id']}/mark-repaired")
    assert repaired.status_code == 200
    assert client.get("/potholes/").json() == []

    road = db_session.query(RoadSegment).one()
    db_session.refresh(road)
    assert road.pothole_count == 0
    assert road.total_repairs == 1

    reappeared = client.post(f"/repairs/{pothole['id']}/mark-reappeared")
    assert reappeared.status_code == 200
    assert len(client.get("/potholes/").json()) == 1

    db_session.refresh(road)
    assert road.pothole_count == 1
    assert road.failed_repairs == 1
    assert road.recurrence_rate == 100
    assert road.repair_quality_score < 60

    summary = client.get("/dashboard/summary").json()
    assert summary["total_potholes"] == 1
    assert summary["poor_quality_roads"] == 1


def test_road_names_are_case_insensitively_deduplicated(client, db_session):
    create_pothole(client, road_name="Main Street", city="Montreal")
    create_pothole(client, road_name=" main street ", city="MONTREAL")

    assert db_session.query(RoadSegment).count() == 1
    road = db_session.query(RoadSegment).one()
    assert road.pothole_count == 2
