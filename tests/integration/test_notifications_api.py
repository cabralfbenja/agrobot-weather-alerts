import uuid
from datetime import date

from app.models.alert import Alert
from app.models.base import EventType
from app.models.notification import Notification
from app.models.weather_data import WeatherData

BASE = "/api/v1/notifications"


async def _seed_notification(db, user_id: uuid.UUID) -> dict:
    """Insert one alert + weather_data + notification. Returns their IDs."""
    location_id = uuid.uuid4()
    alert = Alert(
        user_id=user_id,
        location_id=location_id,
        event_type=EventType.FROST,
        threshold=0.5,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    wd = WeatherData(
        location_id=location_id,
        date=date.today(),
        event_type=EventType.FROST,
        probability=0.8,
    )
    db.add(wd)
    await db.commit()
    await db.refresh(wd)

    notif = Notification(alert_id=alert.id, weather_data_id=wd.id)
    db.add(notif)
    await db.commit()

    return {"alert_id": alert.id, "weather_data_id": wd.id}


async def test_list_notifications_returns_200(client, db):
    user_id = uuid.uuid4()
    await _seed_notification(db, user_id)

    r = await client.get(BASE, params={"user_id": str(user_id)})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["event_type"] == "frost"
    assert data[0]["probability"] == 0.8
    assert data[0]["threshold"] == 0.5


async def test_list_notifications_empty_returns_200(client):
    r = await client.get(BASE, params={"user_id": str(uuid.uuid4())})
    assert r.status_code == 200
    assert r.json() == []


async def test_list_notifications_missing_user_id_returns_422(client):
    r = await client.get(BASE)
    assert r.status_code == 422


async def test_list_notifications_pagination(client, db):
    user_id = uuid.uuid4()
    for _ in range(3):
        await _seed_notification(db, user_id)

    r1 = await client.get(BASE, params={"user_id": str(user_id), "limit": 2, "offset": 0})
    r2 = await client.get(BASE, params={"user_id": str(user_id), "limit": 2, "offset": 2})

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert len(r1.json()) == 2
    assert len(r2.json()) == 1
