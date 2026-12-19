from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Telemetry
from app.schemas import HealthStatus, SortField, SortOrder, TelemetryCreate


def list_telemetry(
    session: Session,
    satellite_id: str | None = None,
    status: HealthStatus | None = None,
    sort_by: SortField = SortField.TIMESTAMP,
    order: SortOrder = SortOrder.DESC,
    limit: int | None = None,
    offset: int = 0,
) -> tuple[list[Telemetry], int]:
    query = select(Telemetry)
    if satellite_id is not None:
        query = query.where(Telemetry.satellite_id == satellite_id)
    if status is not None:
        query = query.where(Telemetry.status == status.value)

    total = session.scalar(select(func.count()).select_from(query.subquery()))

    # id breaks ties, so rows with the same value can't swap between pages
    column = getattr(Telemetry, sort_by.value)
    if order is SortOrder.DESC:
        query = query.order_by(column.desc(), Telemetry.id.desc())
    else:
        query = query.order_by(column.asc(), Telemetry.id.asc())

    if limit is not None:
        query = query.limit(limit)
    items = list(session.scalars(query.offset(offset)))
    return items, total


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
