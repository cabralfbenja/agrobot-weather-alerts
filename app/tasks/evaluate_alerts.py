"""Task to evaluate active alerts against weather data and create notifications."""

import asyncio
import logging
import time
import uuid

from sqlalchemy import text

from app.database import async_session
from app.models.notification import Notification
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _run_evaluate_alerts() -> dict[str, int]:
    """
    Run the alert evaluation logic asynchronously.

    Uses a single-query approach to find (alert_id, weather_data_id) pairs
    that don't yet have a notification and whose probability exceeds the threshold.
    Returns metrics: alerts_evaluated, notifications_created.
    """
    query = text("""
        SELECT a.id AS alert_id, wd.id AS weather_data_id
        FROM alerts a
        JOIN weather_data wd
          ON wd.location_id = a.location_id
          AND wd.event_type = a.event_type
          AND wd.probability >= a.threshold
        LEFT JOIN notifications n
          ON n.alert_id = a.id
          AND n.weather_data_id = wd.id
        WHERE a.is_active = true
          AND n.id IS NULL
    """)

    alerts_query = text("SELECT COUNT(*) FROM alerts WHERE is_active = true")

    async with async_session() as session:
        alerts_count_result = await session.execute(alerts_query)
        alerts_evaluated: int = alerts_count_result.scalar_one()

        result = await session.execute(query)
        rows = result.fetchall()

        if not rows:
            return {"alerts_evaluated": alerts_evaluated, "notifications_created": 0}

        notifications = [
            Notification(
                id=uuid.uuid4(),
                alert_id=row.alert_id,
                weather_data_id=row.weather_data_id,
            )
            for row in rows
        ]
        session.add_all(notifications)
        await session.commit()

        return {
            "alerts_evaluated": alerts_evaluated,
            "notifications_created": len(notifications),
        }


@celery_app.task(name="app.tasks.evaluate_alerts.evaluate_alerts")
def evaluate_alerts() -> None:
    """
    Celery task that evaluates active alerts and creates notifications for exceeded thresholds.

    It is idempotent: the UNIQUE constraint (alert_id, weather_data_id) on notifications
    and the LEFT JOIN with the n.id IS NULL filter guarantee that no duplicates are created.
    """
    start = time.monotonic()
    logger.info("evaluate_alerts: starting")

    try:
        metrics = asyncio.run(_run_evaluate_alerts())
    except Exception:
        logger.error("evaluate_alerts: failed", exc_info=True)
        raise

    duration_ms = int((time.monotonic() - start) * 1000)
    logger.info(
        "evaluate_alerts: completed",
        extra={
            "alerts_evaluated": metrics["alerts_evaluated"],
            "notifications_created": metrics["notifications_created"],
            "duration_ms": duration_ms,
        },
    )
