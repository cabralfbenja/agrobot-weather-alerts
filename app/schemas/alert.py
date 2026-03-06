import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.base import EventType


class AlertCreate(BaseModel):
    user_id: uuid.UUID
    location_id: uuid.UUID
    event_type: EventType
    threshold: float = Field(..., ge=0.0, le=1.0)


class AlertUpdate(BaseModel):
    threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    is_active: bool | None = None


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    location_id: uuid.UUID
    event_type: EventType
    threshold: float
    is_active: bool
    created_at: datetime
    updated_at: datetime
