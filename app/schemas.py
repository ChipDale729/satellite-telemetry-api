from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class HealthStatus(StrEnum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"

    @classmethod
    def _missing_(cls, value: object):
        # case-insensitive: "Healthy" -> HEALTHY
        if isinstance(value, str):
            return cls.__members__.get(value.upper())
        return None


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


SatelliteId = Annotated[str, Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]
PositiveNumber = Annotated[float, Field(gt=0, allow_inf_nan=False)]


class TelemetryCreate(CamelModel):
    satellite_id: SatelliteId
    timestamp: AwareDatetime  # needs an offset: Z or +02:00
    altitude: PositiveNumber = Field(description="Altitude in km")
    velocity: PositiveNumber = Field(description="Velocity in km/s")
    status: HealthStatus

    @field_validator("timestamp")
    @classmethod
    def to_utc(cls, value: datetime) -> datetime:
        return value.astimezone(UTC)


class TelemetryRead(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    satellite_id: str
    timestamp: datetime
    altitude: float
    velocity: float
    status: HealthStatus

    @field_validator("timestamp")
    @classmethod
    def as_utc(cls, value: datetime) -> datetime:
        # SQLite hands back naive datetimes; everything is stored as UTC
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
