from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from pydantic import BeforeValidator
from sqlalchemy.orm import Session

from app import repository
from app.db import get_session
from app.schemas import HealthStatus, TelemetryCreate, TelemetryRead

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

SessionDep = Annotated[Session, Depends(get_session)]

# a blank filter (?satelliteId=) means "no filter", not "match an empty id"
EmptyAsNone = BeforeValidator(lambda value: None if value == "" else value)


@router.get("", response_model=list[TelemetryRead])
def list_telemetry(
    session: SessionDep,
    satellite_id: Annotated[str | None, EmptyAsNone, Query(alias="satelliteId")] = None,
    status_: Annotated[HealthStatus | None, EmptyAsNone, Query(alias="status")] = None,
):
    return repository.list_telemetry(session, satellite_id=satellite_id, status=status_)


@router.post("", response_model=TelemetryRead, status_code=status.HTTP_201_CREATED)
def create_telemetry(payload: TelemetryCreate, session: SessionDep):
    return repository.create_telemetry(session, payload)
