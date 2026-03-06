"""Script para poblar la base de datos con datos meteorológicos mock y alertas preconfiguradas.

Ejecutar con: python -m app.seed
"""

import asyncio
import logging
import random
import uuid
from datetime import date, timedelta

from sqlalchemy.dialects.postgresql import insert

from app.database import async_session
from app.models.alert import Alert
from app.models.base import EventType
from app.models.weather_data import WeatherData

logger = logging.getLogger(__name__)

# IDs fijos para reproducibilidad
LOCATION_IDS = [
    uuid.UUID("aaaaaaaa-0000-0000-0000-000000000001"),
    uuid.UUID("aaaaaaaa-0000-0000-0000-000000000002"),
    uuid.UUID("aaaaaaaa-0000-0000-0000-000000000003"),
]

USER_IDS = [
    uuid.UUID("bbbbbbbb-0000-0000-0000-000000000001"),
    uuid.UUID("bbbbbbbb-0000-0000-0000-000000000002"),
]

# Alertas preconfiguradas: (user_idx, location_idx, event_type, threshold)
PRECONFIGURED_ALERTS = [
    (0, 0, EventType.FROST, 0.6),
    (0, 0, EventType.RAIN, 0.8),
    (0, 1, EventType.HAIL, 0.5),
    (1, 1, EventType.HEAT_WAVE, 0.7),
    (1, 2, EventType.STRONG_WIND, 0.4),
    (1, 0, EventType.FROST, 0.9),
]


async def seed() -> None:
    """Genera weather_data para 7 días y alertas preconfiguradas."""
    random.seed(42)
    today = date.today()

    weather_rows: list[dict] = []
    for day_offset in range(7):
        forecast_date = today + timedelta(days=day_offset)
        for location_id in LOCATION_IDS:
            for event_type in EventType:
                weather_rows.append(
                    {
                        "id": uuid.uuid4(),
                        "location_id": location_id,
                        "date": forecast_date,
                        "event_type": event_type,
                        "probability": round(random.uniform(0.0, 1.0), 2),
                    }
                )

    alert_rows: list[dict] = []
    for user_idx, loc_idx, event_type, threshold in PRECONFIGURED_ALERTS:
        alert_rows.append(
            {
                "id": uuid.uuid4(),
                "user_id": USER_IDS[user_idx],
                "location_id": LOCATION_IDS[loc_idx],
                "event_type": event_type,
                "threshold": threshold,
                "is_active": True,
            }
        )

    async with async_session() as session:
        # Upsert weather_data — ON CONFLICT DO NOTHING para idempotencia
        stmt_wd = insert(WeatherData).values(weather_rows).on_conflict_do_nothing(
            index_elements=["location_id", "date", "event_type"]
        )
        await session.execute(stmt_wd)

        # Upsert alerts — ON CONFLICT DO NOTHING para idempotencia
        stmt_al = insert(Alert).values(alert_rows).on_conflict_do_nothing(
            index_elements=["user_id", "location_id", "event_type"]
        )
        await session.execute(stmt_al)

        await session.commit()

    logger.info(
        "Seed completed",
        extra={
            "weather_rows": len(weather_rows),
            "alert_rows": len(alert_rows),
        },
    )
    print(f"Seed OK: {len(weather_rows)} weather records, {len(alert_rows)} alerts.")
    print(f"Location IDs: {[str(lid) for lid in LOCATION_IDS]}")
    print(f"User IDs: {[str(uid) for uid in USER_IDS]}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(seed())
