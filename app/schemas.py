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
# strict, so "550" and true aren't quietly coerced to floats
PositiveNumber = Annotated[float, Field(gt=0, allow_inf_nan=False, strict=True)]


class TelemetryCreate(CamelModel):
    model_config = ConfigDict(extra="forbid")  # unknown fields (including id) are a 422

    satellite_id: SatelliteId
    timestamp: AwareDatetime  # needs an offset: Z or +02:00
    altitude: PositiveNumber = Field(description="Altitude in km")
    velocity: PositiveNumber = Field(description="Velocity in km/s")
    status: HealthStatus

    @field_validator("timestamp", mode="before")
    @classmethod
    def require_string(cls, value: object) -> object:
        # pydantic would also accept a unix timestamp; the spec asks for ISO 8601
        if not isinstance(value, str):
            raise ValueError("timestamp must be an ISO 8601 string")
        return value

    @field_validator("timestamp")
    @classmethod
    def to_utc(cls, value: datetime) -> datetime:
        # Store everything in UTC so sorting and comparisons stay consistent
        return value.astimezone(UTC)


class SortField(StrEnum):
    TIMESTAMP = "timestamp"
    ALTITUDE = "altitude"
    VELOCITY = "velocity"


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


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


class TelemetryPage(CamelModel):
    items: list[TelemetryRead]
    total: int  # matching entries across all pages
