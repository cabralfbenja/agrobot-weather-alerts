import enum

from sqlalchemy.orm import DeclarativeBase


class EventType(enum.StrEnum):
    FROST = "frost"
    RAIN = "rain"
    HAIL = "hail"
    HEAT_WAVE = "heat_wave"
    STRONG_WIND = "strong_wind"


class Base(DeclarativeBase):
    pass
