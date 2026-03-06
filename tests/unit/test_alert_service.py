import uuid

import pytest
from pydantic import ValidationError

from app.exceptions import DuplicateException, NotFoundException
from app.models.base import EventType
from app.schemas.alert import AlertCreate, AlertUpdate
from app.services.alert_service import (
    create_alert,
    delete_alert,
    get_alert,
    list_alerts_by_user,
    update_alert,
)

USER_ID = uuid.uuid4()
LOCATION_ID = uuid.uuid4()


def make_create(
    event_type: EventType = EventType.FROST,
    threshold: float = 0.7,
    user_id: uuid.UUID | None = None,
    location_id: uuid.UUID | None = None,
) -> AlertCreate:
    return AlertCreate(
        user_id=user_id or USER_ID,
        location_id=location_id or LOCATION_ID,
        event_type=event_type,
        threshold=threshold,
    )


async def test_create_alert(db):
    alert = await create_alert(db, make_create())
    assert alert.id is not None
    assert alert.threshold == 0.7
    assert alert.is_active is True


async def test_create_alert_duplicate_raises(db):
    await create_alert(db, make_create())
    with pytest.raises(DuplicateException):
        await create_alert(db, make_create())


def test_create_alert_invalid_threshold_raises():
    with pytest.raises(ValidationError):
        AlertCreate(
            user_id=USER_ID,
            location_id=LOCATION_ID,
            event_type=EventType.RAIN,
            threshold=1.5,
        )


def test_create_alert_negative_threshold_raises():
    with pytest.raises(ValidationError):
        AlertCreate(
            user_id=USER_ID,
            location_id=LOCATION_ID,
            event_type=EventType.HAIL,
            threshold=-0.1,
        )


async def test_list_alerts_by_user_returns_only_own(db):
    other_user = uuid.uuid4()
    await create_alert(db, make_create(EventType.FROST, user_id=USER_ID))
    await create_alert(db, make_create(EventType.RAIN, user_id=USER_ID))
    await create_alert(db, make_create(EventType.HAIL, user_id=other_user))
    results = await list_alerts_by_user(db, USER_ID)
    assert len(results) == 2
    assert all(a.user_id == USER_ID for a in results)


async def test_list_alerts_by_user_empty(db):
    results = await list_alerts_by_user(db, uuid.uuid4())
    assert results == []


async def test_get_alert(db):
    created = await create_alert(db, make_create())
    fetched = await get_alert(db, created.id)
    assert fetched.id == created.id


async def test_get_alert_not_found_raises(db):
    with pytest.raises(NotFoundException):
        await get_alert(db, uuid.uuid4())


async def test_update_alert_threshold(db):
    alert = await create_alert(db, make_create(threshold=0.6))
    updated = await update_alert(db, alert.id, AlertUpdate(threshold=0.3))
    assert updated.threshold == 0.3
    assert updated.is_active is True


async def test_update_alert_is_active(db):
    alert = await create_alert(db, make_create())
    updated = await update_alert(db, alert.id, AlertUpdate(is_active=False))
    assert updated.is_active is False
    assert updated.threshold == 0.7


async def test_update_alert_not_found_raises(db):
    with pytest.raises(NotFoundException):
        await update_alert(db, uuid.uuid4(), AlertUpdate(threshold=0.5))


async def test_delete_alert(db):
    alert = await create_alert(db, make_create())
    await delete_alert(db, alert.id)
    with pytest.raises(NotFoundException):
        await get_alert(db, alert.id)


async def test_delete_alert_not_found_raises(db):
    with pytest.raises(NotFoundException):
        await delete_alert(db, uuid.uuid4())
