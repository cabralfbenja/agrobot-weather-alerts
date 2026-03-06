"""Service layer for notification business logic."""

import logging
import uuid
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert
from app.models.base import EventType
from app.models.notification import Notification
from app.models.weather_data import WeatherData

logger = logging.getLogger(__name__)


@dataclass
class NotificationRow:
    """Flat projection used by NotificationResponse schema."""

    id: uuid.UUID
    alert_id: uuid.UUID
    weather_data_id: uuid.UUID
    event_type: EventType
    location_id: uuid.UUID
    probability: float
    threshold: float
    weather_date: date
    created_at: datetime


async def list_notifications_by_user(
    db: AsyncSession,
    user_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
) -> list[NotificationRow]:
    """Return paginated notifications for a user, enriched with alert and weather_data fields."""
    stmt = (
        select(
            Notification.id,
            Notification.alert_id,
            Notification.weather_data_id,
            Alert.event_type,
            Alert.location_id,
            WeatherData.probability,
            Alert.threshold,
            WeatherData.date.label("weather_date"),
            Notification.created_at,
        )
        .join(Alert, Notification.alert_id == Alert.id)
        .join(WeatherData, Notification.weather_data_id == WeatherData.id)
        .where(Alert.user_id == user_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await db.execute(stmt)
    rows = result.all()
    logger.info(
        "Listed %d notifications for user_id=%s (limit=%d, offset=%d)",
        len(rows),
        user_id,
        limit,
        offset,
    )
    return [
        NotificationRow(
            id=row.id,
            alert_id=row.alert_id,
            weather_data_id=row.weather_data_id,
            event_type=row.event_type,
            location_id=row.location_id,
            probability=row.probability,
            threshold=row.threshold,
            weather_date=row.weather_date,
            created_at=row.created_at,
        )
        for row in rows
    ]
