from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BeforeValidator
from sqlalchemy.orm import Session

from app import repository
from app.db import get_session
from app.schemas import (
    HealthStatus,
    SortField,
    SortOrder,
    TelemetryCreate,
    TelemetryPage,
    TelemetryRead,
)

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

SessionDep = Annotated[Session, Depends(get_session)]

# a blank filter (?satelliteId=) means "no filter", not "match an empty id"
EmptyAsNone = BeforeValidator(lambda value: None if value == "" else value)

# SQLite integers are 64-bit; anything bigger crashes the query instead of giving a 4xx
MAX_SQLITE_INT = 2**63 - 1
TelemetryId = Annotated[int, Path(ge=1, le=MAX_SQLITE_INT)]


@router.get("", response_model=TelemetryPage)
def list_telemetry(
    session: SessionDep,
    satellite_id: Annotated[str | None, EmptyAsNone, Query(alias="satelliteId")] = None,
    status_: Annotated[HealthStatus | None, EmptyAsNone, Query(alias="status")] = None,
    sort_by: Annotated[SortField, Query(alias="sortBy")] = SortField.TIMESTAMP,
    order: SortOrder = SortOrder.DESC,
    # no limit returns every match, as the brief asks; the dashboard always sends one
    limit: Annotated[int | None, Query(ge=1, le=100)] = None,
    offset: Annotated[int, Query(ge=0, le=MAX_SQLITE_INT)] = 0,
):
    items, total = repository.list_telemetry(
        session,
        satellite_id=satellite_id,
        status=status_,
        sort_by=sort_by,
        order=order,
        limit=limit,
        offset=offset,
    )
    return {"items": items, "total": total}


@router.post("", response_model=TelemetryRead, status_code=status.HTTP_201_CREATED)
def create_telemetry(payload: TelemetryCreate, session: SessionDep):
    return repository.create_telemetry(session, payload)


@router.get("/{telemetry_id}", response_model=TelemetryRead)
def get_telemetry(telemetry_id: TelemetryId, session: SessionDep):
    entry = repository.get_telemetry(session, telemetry_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Telemetry {telemetry_id} not found")
    return entry


@router.delete("/{telemetry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_telemetry(telemetry_id: TelemetryId, session: SessionDep):
    if not repository.delete_telemetry(session, telemetry_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Telemetry {telemetry_id} not found")
