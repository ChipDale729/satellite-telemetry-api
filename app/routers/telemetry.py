from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app import repository
from app.db import get_session
from app.schemas import HealthStatus, TelemetryCreate, TelemetryRead

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

SessionDep = Annotated[Session, Depends(get_session)]


@router.get("", response_model=list[TelemetryRead])
def list_telemetry(
    session: SessionDep,
    satellite_id: Annotated[str | None, Query(alias="satelliteId")] = None,
    status_: Annotated[HealthStatus | None, Query(alias="status")] = None,
):
    return repository.list_telemetry(session, satellite_id=satellite_id, status=status_)


@router.post("", response_model=TelemetryRead, status_code=status.HTTP_201_CREATED)
def create_telemetry(payload: TelemetryCreate, session: SessionDep):
    return repository.create_telemetry(session, payload)
