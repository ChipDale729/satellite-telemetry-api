from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Telemetry
from app.seed import SATELLITES, seed_if_empty


def count(session):
    return session.scalar(select(func.count()).select_from(Telemetry))


def test_seeds_an_empty_database():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed_if_empty(session, readings_per_satellite=3)

        assert count(session) == 3 * len(SATELLITES)


def test_leaves_existing_data_alone():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed_if_empty(session, readings_per_satellite=3)
        seed_if_empty(session, readings_per_satellite=3)

        assert count(session) == 3 * len(SATELLITES)
