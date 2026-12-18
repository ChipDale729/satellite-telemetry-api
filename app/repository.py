from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Telemetry
from app.schemas import HealthStatus, TelemetryCreate


def list_telemetry(
    session: Session,
    satellite_id: str | None = None,
    status: HealthStatus | None = None,
) -> list[Telemetry]:
    query = select(Telemetry)
    if satellite_id is not None:
        query = query.where(Telemetry.satellite_id == satellite_id)
    if status is not None:
        query = query.where(Telemetry.status == status.value)
    # newest first; id as a tiebreaker keeps the order stable
    query = query.order_by(Telemetry.timestamp.desc(), Telemetry.id.desc())
    return list(session.scalars(query))


def get_telemetry(session: Session, telemetry_id: int) -> Telemetry | None:
    return session.get(Telemetry, telemetry_id)


def create_telemetry(session: Session, data: TelemetryCreate) -> Telemetry:
    entry = Telemetry(
        satellite_id=data.satellite_id,
        timestamp=data.timestamp,
        altitude=data.altitude,
        velocity=data.velocity,
        status=data.status.value,
    )
    session.add(entry)
    session.commit()
    session.refresh(entry)
    return entry


def delete_telemetry(session: Session, telemetry_id: int) -> bool:
    entry = session.get(Telemetry, telemetry_id)
    if entry is None:
        return False
    session.delete(entry)
    session.commit()
    return True
