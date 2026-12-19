from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings

# FastAPI runs sync endpoints in a thread pool, so SQLite's same-thread check has to go
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
is_memory_sqlite = settings.database_url == "sqlite://" or ":memory:" in settings.database_url
engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    **({"poolclass": StaticPool} if is_memory_sqlite else {}),
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    from app import models  # noqa: F401 - registers the tables on Base

    Base.metadata.create_all(engine)


def get_session() -> Generator[Session]:
    with SessionLocal() as session:
        yield session
