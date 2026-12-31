import json
from decimal import Decimal
from pathlib import Path

from sqlalchemy import update
from sqlmodel import Session, select

from db.models.entities import (
    PACKAGE_STATE_ASSIGNED,
    PACKAGE_STATE_DEFINITIONS,
    PACKAGE_STATE_UNASSIGNED,
    Location,
    Package,
    PackageState,
    VehicleType,
)


VEHICLE_TYPES_FILE = (
    Path(__file__).resolve().parents[1] / "data" / "vehicle_types.json"
)


def charge_package_states(session: Session) -> None:
    existing_states = set(session.exec(select(PackageState.name)).all())
    new_states = [
        PackageState(name=name, rank=rank)
        for name, rank in PACKAGE_STATE_DEFINITIONS
        if name not in existing_states
    ]

    if new_states:
        session.add_all(new_states)
        session.flush()

    assigned_packages = session.exec(
        update(Package)
        .where(
            Package.license_plate.is_not(None),
            Package.state_name == PACKAGE_STATE_UNASSIGNED,
        )
        .values(state_name=PACKAGE_STATE_ASSIGNED)
    )
    if new_states or assigned_packages.rowcount:
        session.commit()


def charge_vehicle_types(session: Session) -> None:
    with VEHICLE_TYPES_FILE.open(encoding="utf-8") as file:
        vehicle_types = json.load(file, parse_float=Decimal)

    existing_types = set(session.exec(select(VehicleType.type)).all())
    new_vehicle_types = [
        VehicleType(**vehicle_type)
        for vehicle_type in vehicle_types
        if vehicle_type["type"] not in existing_types
    ]

    if new_vehicle_types:
        session.add_all(new_vehicle_types)
        session.commit()

def charge_city(session: Session, city_names: set[str]) -> None:
    existing_cities = session.exec(select(Location)).all()
    existing_city_names = {location.city for location in existing_cities}

    for location in existing_cities:
        location.active = location.city in city_names
    for city in city_names:
        if city not in existing_city_names:
            session.add(Location(city=city, active=True))

    session.commit()