import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.models.base import EventType


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    alert_id: uuid.UUID
    weather_data_id: uuid.UUID
    event_type: EventType
    location_id: uuid.UUID
    probability: float
    threshold: float
    weather_date: date
    created_at: datetime
