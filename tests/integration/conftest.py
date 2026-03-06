import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

import app.database
import app.tasks.evaluate_alerts
from app.config import settings


@pytest.fixture(autouse=True)
async def _patch_db_nullpool(monkeypatch):
    """Use NullPool to avoid cross-event-loop connection reuse between tests."""
    engine = create_async_engine(settings.database_url, echo=False, poolclass=NullPool)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    monkeypatch.setattr(app.database, "engine", engine)
    monkeypatch.setattr(app.database, "async_session", session_factory)
    monkeypatch.setattr(app.tasks.evaluate_alerts, "async_session", session_factory)
    yield
    await engine.dispose()
