import os
import sys
from datetime import date, time
from decimal import Decimal
from uuid import uuid4

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, select

from db.models import (
    Driver,
    Location,
    Package,
    Schedule,
    ScheduleRoute,
    Vehicle,
    VehicleType,
)
from db.seed import charge_package_states

@pytest.fixture
def db_session():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as seed_session:
        charge_package_states(seed_session)

    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        test_engine.dispose()

def _create_entities(session):
    suffix = uuid4().hex
    driver = Driver(
        id_number=f"test-{suffix}",
        first_name="Ada",
        last_name="Lovelace",
    )
    origin = Location(city=f"Origin-{suffix}")
    destination = Location(city=f"Destination-{suffix}")
    vehicle_type = VehicleType(
        type=f"test-{suffix}",
        max_capacity=Decimal("100.00"),
        weight=Decimal("10.00"),
        alpha=Decimal("0.10000000"),
        beta=Decimal("0.20000000"),
    )
    session.add_all([driver, origin, destination, vehicle_type])
    session.flush()

    vehicle = Vehicle(
        license_plate=f"T-{suffix[:8]}",
        fuel_capacity=Decimal("50.00"),
        id_number=driver.id_number,
        type=vehicle_type.type,
    )
    session.add(vehicle)
    session.flush()

    schedule = Schedule(
        license_plate=vehicle.license_plate,
        date=date(2026, 1, 1),
        start_time=time(8, 0),
        end_time=time(17, 0),
        active=True,
    )
    session.add(schedule)
    session.flush()

    route_stop = ScheduleRoute(
        license_plate=schedule.license_plate,
        date=schedule.date,
        start_time=schedule.start_time,
        city=origin.city,
        stop_order=1,
    )
    package = Package(
        id=suffix,
        name="Database test package",
        description="Package used in database tests",
        departure_time=time(9, 0),
        weight=Decimal("2.50"),
        origin_city=origin.city,
        destination_city=destination.city,
    )
    entities = [
        driver,
        origin,
        destination,
        vehicle_type,
        vehicle,
        schedule,
        route_stop,
        package,
    ]
    session.add_all([route_stop, package])
    session.flush()
    return entities


def _select_entity(session, entity):
    model = type(entity)
    primary_key_filter = [
        getattr(model, column.key) == getattr(entity, column.key)
        for column in model.__table__.primary_key.columns
    ]
    return session.exec(select(model).where(*primary_key_filter)).one()


def test_database_connection(db_session):
    assert db_session.exec(text("SELECT 1")).one()[0] == 1


def test_add_entities(db_session):
    entities = _create_entities(db_session)

    for entity in entities:
        assert _select_entity(db_session, entity) is entity


def test_select_entities(db_session):
    entities = _create_entities(db_session)

    for entity in entities:
        selected_entity = _select_entity(db_session, entity)
        assert selected_entity is entity


def test_update_entities(db_session):
    entities = _create_entities(db_session)
    updates = {
        Driver: ("first_name", "Augusta"),
        Location: ("active", False),
        Package: ("weight", Decimal("3.50")),
        Schedule: ("active", False),
        ScheduleRoute: ("stop_order", 2),
        Vehicle: ("fuel_capacity", Decimal("60.00")),
        VehicleType: ("alpha", Decimal("0.30000000")),
    }

    for entity in entities:
        attribute, new_value = updates[type(entity)]
        setattr(entity, attribute, new_value)

    db_session.flush()

    for entity in entities:
        attribute, new_value = updates[type(entity)]
        db_session.expire(entity)
        updated_entity = _select_entity(db_session, entity)
        assert getattr(updated_entity, attribute) == new_value
