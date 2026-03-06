"""Integration tests for the evaluate_alerts Celery task.

These tests commit real data to the DB (since _run_evaluate_alerts opens its own session)
and clean up explicitly after each test.
"""

import uuid
from datetime import date

import pytest
from sqlalchemy import select, text

import app.database
from app.models.alert import Alert
from app.models.base import EventType
from app.models.notification import Notification
from app.models.weather_data import WeatherData
from app.tasks.evaluate_alerts import _run_evaluate_alerts


@pytest.fixture
async def eval_ctx():
    """
    Provides unique user_id/location_id per test and cleans up all related
    alerts, weather_data and notifications after the test completes.
    """
    user_id = uuid.uuid4()
    location_id = uuid.uuid4()
    yield {"user_id": user_id, "location_id": location_id}
    async with app.database.async_session() as s:
        await s.execute(
            text(
                "DELETE FROM notifications n USING alerts a"
                " WHERE n.alert_id = a.id AND a.user_id = :uid"
            ),
            {"uid": user_id},
        )
        await s.execute(text("DELETE FROM alerts WHERE user_id = :uid"), {"uid": user_id})
        await s.execute(
            text("DELETE FROM weather_data WHERE location_id = :lid"), {"lid": location_id}
        )
        await s.commit()


async def _insert(user_id, location_id, *, threshold, probability, is_active=True):
    """Helper: insert alert + weather_data in the real DB (committed)."""
    async with app.database.async_session() as s:
        alert = Alert(
            user_id=user_id,
            location_id=location_id,
            event_type=EventType.FROST,
            threshold=threshold,
            is_active=is_active,
        )
        wd = WeatherData(
            location_id=location_id,
            date=date.today(),
            event_type=EventType.FROST,
            probability=probability,
        )
        s.add(alert)
        s.add(wd)
        await s.commit()
        await s.refresh(alert)
        await s.refresh(wd)
        return alert, wd


async def _get_notifications_for_alert(alert_id: uuid.UUID) -> list[Notification]:
    async with app.database.async_session() as s:
        result = await s.execute(
            select(Notification).where(Notification.alert_id == alert_id)
        )
        return list(result.scalars().all())


async def test_evaluate_alerts_creates_notification_when_threshold_exceeded(eval_ctx):
    alert, wd = await _insert(
        eval_ctx["user_id"],
        eval_ctx["location_id"],
        threshold=0.5,
        probability=0.8,  # 0.8 >= 0.5 → should fire
    )

    await _run_evaluate_alerts()

    notifications = await _get_notifications_for_alert(alert.id)
    assert len(notifications) == 1
    assert notifications[0].weather_data_id == wd.id


async def test_evaluate_alerts_no_notification_when_threshold_not_exceeded(eval_ctx):
    alert, _ = await _insert(
        eval_ctx["user_id"],
        eval_ctx["location_id"],
        threshold=0.9,
        probability=0.5,  # 0.5 < 0.9 → should NOT fire
    )

    await _run_evaluate_alerts()

    notifications = await _get_notifications_for_alert(alert.id)
    assert len(notifications) == 0


async def test_evaluate_alerts_does_not_duplicate_notification(eval_ctx):
    alert, wd = await _insert(
        eval_ctx["user_id"],
        eval_ctx["location_id"],
        threshold=0.5,
        probability=0.8,
    )

    await _run_evaluate_alerts()
    await _run_evaluate_alerts()  # second run should not create duplicates

    notifications = await _get_notifications_for_alert(alert.id)
    assert len(notifications) == 1


async def test_evaluate_alerts_ignores_inactive_alert(eval_ctx):
    alert, _ = await _insert(
        eval_ctx["user_id"],
        eval_ctx["location_id"],
        threshold=0.5,
        probability=0.8,
        is_active=False,  # inactive → must be ignored
    )

    await _run_evaluate_alerts()

    notifications = await _get_notifications_for_alert(alert.id)
    assert len(notifications) == 0
