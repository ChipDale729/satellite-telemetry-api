from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_session
from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    # fresh in-memory db per test; StaticPool so every connection sees the same one
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_session() -> Iterator[Session]:
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    # not `with TestClient(app)`: that runs startup, which creates the real telemetry.db
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def valid_entry() -> dict:
    return {
        "satelliteId": "SAT-001",
        "timestamp": "2026-12-16T10:00:00Z",
        "altitude": 550.2,
        "velocity": 7.6,
        "status": "healthy",
    }


@pytest.fixture
def add(client, valid_entry):
    def _add(**overrides):
        response = client.post("/telemetry", json={**valid_entry, **overrides})
        assert response.status_code == 201, response.text
        return response.json()

    return _add
