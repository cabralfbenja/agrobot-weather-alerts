import uuid

BASE = "/api/v1/alerts"
USER_ID = str(uuid.uuid4())
LOCATION_ID = str(uuid.uuid4())


def alert_payload(**overrides):
    return {
        "user_id": USER_ID,
        "location_id": LOCATION_ID,
        "event_type": "frost",
        "threshold": 0.7,
        **overrides,
    }


async def test_create_alert_returns_201(client):
    r = await client.post(BASE, json=alert_payload())
    assert r.status_code == 201
    data = r.json()
    assert data["event_type"] == "frost"
    assert data["threshold"] == 0.7
    assert data["is_active"] is True
    assert "id" in data


async def test_create_alert_duplicate_returns_409(client):
    await client.post(BASE, json=alert_payload())
    r = await client.post(BASE, json=alert_payload())
    assert r.status_code == 409
    assert r.json()["error_code"] == "DUPLICATE"


async def test_create_alert_invalid_threshold_returns_422(client):
    r = await client.post(BASE, json=alert_payload(threshold=1.5))
    assert r.status_code == 422


async def test_create_alert_invalid_event_type_returns_422(client):
    r = await client.post(BASE, json=alert_payload(event_type="tornado"))
    assert r.status_code == 422


async def test_list_alerts_returns_user_alerts(client):
    await client.post(BASE, json=alert_payload(event_type="frost"))
    await client.post(BASE, json=alert_payload(event_type="rain"))
    r = await client.get(BASE, params={"user_id": USER_ID})
    assert r.status_code == 200
    assert len(r.json()) == 2


async def test_list_alerts_other_user_returns_empty(client):
    await client.post(BASE, json=alert_payload())
    r = await client.get(BASE, params={"user_id": str(uuid.uuid4())})
    assert r.status_code == 200
    assert r.json() == []


async def test_get_alert_by_id_returns_200(client):
    r = await client.post(BASE, json=alert_payload())
    alert_id = r.json()["id"]
    r2 = await client.get(f"{BASE}/{alert_id}")
    assert r2.status_code == 200
    assert r2.json()["id"] == alert_id


async def test_get_alert_not_found_returns_404(client):
    r = await client.get(f"{BASE}/{uuid.uuid4()}")
    assert r.status_code == 404
    assert r.json()["error_code"] == "NOT_FOUND"


async def test_update_alert_returns_200(client):
    r = await client.post(BASE, json=alert_payload())
    alert_id = r.json()["id"]
    r2 = await client.patch(f"{BASE}/{alert_id}", json={"threshold": 0.3, "is_active": False})
    assert r2.status_code == 200
    assert r2.json()["threshold"] == 0.3
    assert r2.json()["is_active"] is False


async def test_update_alert_partial_only_threshold(client):
    r = await client.post(BASE, json=alert_payload())
    alert_id = r.json()["id"]
    r2 = await client.patch(f"{BASE}/{alert_id}", json={"threshold": 0.1})
    assert r2.status_code == 200
    assert r2.json()["threshold"] == 0.1
    assert r2.json()["is_active"] is True


async def test_delete_alert_returns_204(client):
    r = await client.post(BASE, json=alert_payload())
    alert_id = r.json()["id"]
    r2 = await client.delete(f"{BASE}/{alert_id}")
    assert r2.status_code == 204


async def test_delete_alert_not_found_returns_404(client):
    r = await client.delete(f"{BASE}/{uuid.uuid4()}")
    assert r.status_code == 404
    assert r.json()["error_code"] == "NOT_FOUND"
