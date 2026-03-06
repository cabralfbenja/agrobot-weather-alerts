from datetime import UTC, datetime

from fastapi import Request
from fastapi.responses import JSONResponse

from app.exceptions import AppException


async def app_exception_handler(_request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": exc.error_code,
            "detail": exc.detail,
            "timestamp": datetime.now(tz=UTC).isoformat(),
        },
    )
