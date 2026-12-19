from datetime import datetime

from sqlalchemy import DateTime, Float, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Telemetry(Base):
    __tablename__ = "telemetry"
    __table_args__ = (
        # the usual query is one satellite's readings, newest first
        Index("ix_telemetry_satellite_timestamp", "satellite_id", "timestamp"),
        Index("ix_telemetry_status", "status"),
        # don't hand a deleted row's id to a new row
        {"sqlite_autoincrement": True},
    )

    # Integer ids over UUIDs: one API writes to one database, so there's nothing to
    # coordinate, and ints are smaller and easier to debug. If readings were ever created
    # in several places (ground stations, client retries), switch to UUIDv7.
    id: Mapped[int] = mapped_column(primary_key=True)
    # NOCASE so "sat-1" finds "SAT-1" and the index above still applies to the filter
    satellite_id: Mapped[str] = mapped_column(String(64, collation="NOCASE"))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # UTC
    altitude: Mapped[float] = mapped_column(Float)  # km
    velocity: Mapped[float] = mapped_column(Float)  # km/s
    status: Mapped[str] = mapped_column(String(16))
