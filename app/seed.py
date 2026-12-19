import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Telemetry

# typical altitude (km) and velocity (km/s) for each orbit
SATELLITES = {
    "LEO-1": (420, 7.66),
    "LEO-2": (550, 7.59),
    "SSO-1": (705, 7.50),
    "MEO-1": (20200, 3.87),
    "GEO-1": (35786, 3.07),
}


def seed_if_empty(session: Session, readings_per_satellite: int = 12) -> None:
    """Add demo readings from the last day, so a fresh in-memory database isn't empty."""
    if session.scalar(select(func.count()).select_from(Telemetry)):
        return

    rng = random.Random(42)  # same demo data on every start
    now = datetime.now(UTC).replace(second=0, microsecond=0)
    for satellite_id, (altitude, velocity) in SATELLITES.items():
        for i in range(readings_per_satellite):
            session.add(
                Telemetry(
                    satellite_id=satellite_id,
                    timestamp=now - timedelta(hours=2 * i, minutes=rng.randint(0, 59)),
                    altitude=round(altitude * rng.uniform(0.99, 1.01), 1),
                    velocity=round(velocity * rng.uniform(0.998, 1.002), 3),
                    status=rng.choices(["healthy", "warning", "critical"], [85, 10, 5])[0],
                )
            )
    session.commit()
