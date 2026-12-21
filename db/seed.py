import json
from decimal import Decimal
from pathlib import Path

from sqlmodel import Session, select

from db.models.entities import VehicleType, Location


VEHICLE_TYPES_FILE = (
    Path(__file__).resolve().parents[1] / "data" / "vehicle_types.json"
)

CITY_FILE = Path(__file__).resolve().parents[1] / "data" / "coordinates.json"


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

def charge_city(session: Session) -> None:
    with CITY_FILE.open(encoding="utf-8") as file:
        city_coordinates = json.load(file, parse_float=Decimal)

    city_names = set(city_coordinates)
    existing_cities = session.exec(select(Location)).all()
    existing_city_names = {location.city for location in existing_cities}

    for location in existing_cities:
        location.active = location.city in city_names
    for city in city_coordinates:
        if city not in existing_city_names:
            session.add(Location(city=city, active=True))

    session.commit()