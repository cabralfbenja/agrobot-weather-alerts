"""Service layer for alert business logic."""

import logging
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import DuplicateException, NotFoundException
from app.models.alert import Alert
from app.schemas.alert import AlertCreate, AlertUpdate

logger = logging.getLogger(__name__)


async def create_alert(db: AsyncSession, data: AlertCreate) -> Alert:
    """Create a new alert.

    Raises DuplicateException if (user_id, location_id, event_type) already exists.
    """
    alert = Alert(
        user_id=data.user_id,
        location_id=data.location_id,
        event_type=data.event_type,
        threshold=data.threshold,
    )
    db.add(alert)
    try:
        await db.commit()
        await db.refresh(alert)
    except IntegrityError:
        await db.rollback()
        logger.warning(
            "Duplicate alert attempt: user_id=%s, location_id=%s, event_type=%s",
            data.user_id,
            data.location_id,
            data.event_type,
        )
        raise DuplicateException(
            f"Alert for user {data.user_id}, location {data.location_id}, "
            f"event_type {data.event_type} already exists"
        )
    logger.info("Created alert id=%s for user_id=%s", alert.id, alert.user_id)
    return alert


async def list_alerts_by_user(db: AsyncSession, user_id: uuid.UUID) -> list[Alert]:
    """Return all alerts for a given user."""
    result = await db.execute(select(Alert).where(Alert.user_id == user_id))
    return list(result.scalars().all())


async def get_alert(db: AsyncSession, alert_id: uuid.UUID) -> Alert:
    """Return a single alert by id. Raises NotFoundException if not found."""
    alert = await db.get(Alert, alert_id)
    if alert is None:
        logger.warning("Alert not found: id=%s", alert_id)
        raise NotFoundException("Alert", str(alert_id))
    return alert


async def update_alert(db: AsyncSession, alert_id: uuid.UUID, data: AlertUpdate) -> Alert:
    """Partially update an alert (threshold and/or is_active).

    Raises NotFoundException if not found.
    """
    alert = await get_alert(db, alert_id)
    if data.threshold is not None:
        alert.threshold = data.threshold
    if data.is_active is not None:
        alert.is_active = data.is_active
    await db.commit()
    await db.refresh(alert)
    logger.info("Updated alert id=%s", alert.id)
    return alert


async def delete_alert(db: AsyncSession, alert_id: uuid.UUID) -> None:
    """Delete an alert by id. Raises NotFoundException if not found."""
    alert = await get_alert(db, alert_id)
    await db.delete(alert)
    await db.commit()
    logger.info("Deleted alert id=%s", alert_id)
