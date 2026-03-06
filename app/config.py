from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://agrobot:agrobot@db:5432/agrobot"
    redis_url: str = "redis://redis:6379/0"
    alert_eval_interval_seconds: int = 3600
    log_level: str = "INFO"

    model_config = {"env_file": ".env"}


settings = Settings()
