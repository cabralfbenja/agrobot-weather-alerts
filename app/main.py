import logging
import time

from fastapi import FastAPI, Request, Response

from app.api.alerts import router as alerts_router
from app.api.notifications import router as notifications_router
from app.config import settings
from app.exceptions import AppException
from app.exceptions.handlers import app_exception_handler
from app.logging_config import setup_logging

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    setup_logging(settings.log_level)

    application = FastAPI(title="Agrobot Weather Alerts", version="0.1.0")

    application.add_exception_handler(AppException, app_exception_handler)  # type: ignore[arg-type]

    @application.middleware("http")
    async def log_requests(request: Request, call_next: object) -> Response:
        start = time.monotonic()
        response: Response = await call_next(request)  # type: ignore[misc]
        duration_ms = int((time.monotonic() - start) * 1000)
        logger.info(
            "%s %s -> %d (%dms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    @application.get("/health", status_code=200)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    application.include_router(alerts_router, prefix="/api/v1")
    application.include_router(notifications_router, prefix="/api/v1")

    return application


app = create_app()
