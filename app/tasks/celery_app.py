from celery import Celery
from celery.schedules import schedule
from celery.signals import worker_process_init

from app.config import settings
from app.logging_config import setup_logging

celery_app = Celery(
    "agrobot",
    broker=settings.redis_url,
    include=["app.tasks.evaluate_alerts"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "evaluate-alerts": {
            "task": "app.tasks.evaluate_alerts.evaluate_alerts",
            "schedule": schedule(run_every=settings.alert_eval_interval_seconds),
        }
    },
)


@worker_process_init.connect
def init_worker_logging(**_kwargs: object) -> None:
    """Configure JSON logging when a Celery worker process starts."""
    setup_logging(settings.log_level)
