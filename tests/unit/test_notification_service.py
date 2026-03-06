import uuid
from datetime import date

from app.models.alert import Alert
from app.models.base import EventType
from app.models.notification import Notification
from app.models.weather_data import WeatherData
from app.services.notification_service import list_notifications_by_user


async def _make_alert(
    db,
    user_id: uuid.UUID,
    location_id: uuid.UUID,
    event_type: EventType = EventType.FROST,
    threshold: float = 0.5,
) -> Alert:
    alert = Alert(
        user_id=user_id, location_id=location_id, event_type=event_type, threshold=threshold
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return alert


async def _make_weather(
    db,
    location_id: uuid.UUID,
    event_type: EventType = EventType.FROST,
    probability: float = 0.8,
) -> WeatherData:
    wd = WeatherData(
        location_id=location_id,
        date=date.today(),
        event_type=event_type,
        probability=probability,
    )
    db.add(wd)
    await db.commit()
    await db.refresh(wd)
    return wd


async def _make_notification(db, alert_id: uuid.UUID, weather_data_id: uuid.UUID) -> Notification:
    n = Notification(alert_id=alert_id, weather_data_id=weather_data_id)
    db.add(n)
    await db.commit()
    await db.refresh(n)
    return n


async def test_list_notifications_returns_enriched_row(db):
    user_id = uuid.uuid4()
    location_id = uuid.uuid4()
    alert = await _make_alert(db, user_id, location_id)
    wd = await _make_weather(db, location_id, probability=0.8)
    await _make_notification(db, alert.id, wd.id)

    rows = await list_notifications_by_user(db, user_id)

    assert len(rows) == 1
    row = rows[0]
    assert row.alert_id == alert.id
    assert row.weather_data_id == wd.id
    assert row.event_type == EventType.FROST
    assert row.location_id == location_id
    assert row.probability == 0.8
    assert row.threshold == 0.5


async def test_list_notifications_empty(db):
    rows = await list_notifications_by_user(db, uuid.uuid4())
    assert rows == []


async def test_list_notifications_pagination(db):
    user_id = uuid.uuid4()
    location_id = uuid.uuid4()
    for event_type in (EventType.FROST, EventType.RAIN, EventType.HAIL):
        alert = await _make_alert(db, user_id, location_id, event_type)
        wd = await _make_weather(db, location_id, event_type)
        await _make_notification(db, alert.id, wd.id)

    page1 = await list_notifications_by_user(db, user_id, limit=2, offset=0)
    page2 = await list_notifications_by_user(db, user_id, limit=2, offset=2)

    assert len(page1) == 2
    assert len(page2) == 1


async def test_list_notifications_only_own_user(db):
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    location_id = uuid.uuid4()

    alert_a = await _make_alert(db, user_a, location_id, EventType.FROST)
    alert_b = await _make_alert(db, user_b, location_id, EventType.RAIN)
    wd_a = await _make_weather(db, location_id, EventType.FROST)
    wd_b = await _make_weather(db, location_id, EventType.RAIN)
    await _make_notification(db, alert_a.id, wd_a.id)
    await _make_notification(db, alert_b.id, wd_b.id)

    rows_a = await list_notifications_by_user(db, user_a)
    assert len(rows_a) == 1
    assert rows_a[0].alert_id == alert_a.id
