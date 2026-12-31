import os
import sys
from datetime import date, time
from decimal import Decimal
from uuid import uuid4

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
)

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel

from api.routes.routes import router
from db.session import get_session
from db.seed import charge_package_states
from db.models import (
    Driver,
    Location,
    Package,
    Schedule,
    ScheduleRoute,
    Vehicle,
    VehicleType,
)


@pytest.fixture(scope="session")
def test_engine() -> Engine:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        charge_package_states(session)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine: Engine):
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    try:
        yield session
    finally:
        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session: Session):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.dependency_overrides[get_session] = lambda: db_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_data(db_session: Session):
    suffix = uuid4().hex[:8]
    driver = Driver(
        id_number=f"D{suffix}",
        first_name="Ada",
        last_name="Lovelace",
    )
    origin = Location(city=f"Origin-{suffix}")
    destination = Location(city=f"Destination-{suffix}")
    vehicle_type = VehicleType(
        type=f"Type-{suffix}",
        max_capacity=Decimal("100.00"),
        weight=Decimal("10.00"),
        alpha=Decimal("0.10000000"),
        beta=Decimal("0.20000000"),
    )
    db_session.add_all([driver, origin, destination, vehicle_type])
    db_session.flush()

    vehicle = Vehicle(
        license_plate=f"V{suffix}",
        fuel_capacity=Decimal("50.00"),
        id_number=driver.id_number,
        type=vehicle_type.type,
    )
    db_session.add(vehicle)
    db_session.flush()

    schedule = Schedule(
        license_plate=vehicle.license_plate,
        date=date(2026, 1, 15),
        start_time=time(8, 0),
        end_time=time(17, 0),
        active=True,
    )
    db_session.add(schedule)
    db_session.flush()

    stop = ScheduleRoute(
        license_plate=schedule.license_plate,
        date=schedule.date,
        start_time=schedule.start_time,
        city=origin.city,
        stop_order=1,
    )
    package = Package(
        id=str(uuid4()),
        name="Sample package",
        description="Package used in route tests",
        departure_time=time(9, 0),
        weight=Decimal("2.50"),
        origin_city=origin.city,
        destination_city=destination.city,
    )
    db_session.add_all([stop, package])
    db_session.flush()

    return {
        "driver": driver,
        "origin": origin,
        "destination": destination,
        "vehicle_type": vehicle_type,
        "vehicle": vehicle,
        "schedule": schedule,
        "stop": stop,
        "package": package,
    }
