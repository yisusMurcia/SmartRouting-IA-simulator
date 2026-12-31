from datetime import date as date_type
from datetime import time as time_type
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    DDL,
    ForeignKeyConstraint,
    UniqueConstraint,
    event,
    text,
)
from sqlmodel import Field, Relationship, SQLModel


PACKAGE_STATE_UNASSIGNED = "sin asignar"
PACKAGE_STATE_CANCELED = "cancelado"
PACKAGE_STATE_ASSIGNED = "asignado"
PACKAGE_STATE_IN_TRANSIT = "en transporte"
PACKAGE_STATE_DELIVERED = "entregado"
PACKAGE_STATE_DEFINITIONS = (
    (PACKAGE_STATE_UNASSIGNED, 0),
    (PACKAGE_STATE_ASSIGNED, 1),
    (PACKAGE_STATE_IN_TRANSIT, 2),
    (PACKAGE_STATE_DELIVERED, 3),
    (PACKAGE_STATE_CANCELED, 4),
)

PACKAGE_STATE_TRANSITION_TRIGGER_SQL = f"""
CREATE TRIGGER IF NOT EXISTS trg_package_state_forward_only
BEFORE UPDATE OF state_name ON package
WHEN OLD.state_name <> NEW.state_name
  AND NEW.state_name <> '{PACKAGE_STATE_CANCELED}'
  AND (
    SELECT rank FROM package_state WHERE name = NEW.state_name
  ) <= (
    SELECT rank FROM package_state WHERE name = OLD.state_name
  )
BEGIN
  SELECT RAISE(ABORT, 'package state can only advance or be canceled');
END
"""

PACKAGE_STATE_INSERT_VALIDATION_TRIGGER_SQL = """
CREATE TRIGGER IF NOT EXISTS trg_package_state_valid_on_insert
BEFORE INSERT ON package
WHEN NOT EXISTS (
  SELECT 1 FROM package_state WHERE name = NEW.state_name
)
BEGIN
  SELECT RAISE(ABORT, 'invalid package state');
END
"""

PACKAGE_STATE_UPDATE_VALIDATION_TRIGGER_SQL = """
CREATE TRIGGER IF NOT EXISTS trg_package_state_valid_on_update
BEFORE UPDATE OF state_name ON package
WHEN NOT EXISTS (
  SELECT 1 FROM package_state WHERE name = NEW.state_name
)
BEGIN
  SELECT RAISE(ABORT, 'invalid package state');
END
"""


class Driver(SQLModel, table=True):
    __tablename__ = "driver"

    id_number: str = Field(primary_key=True, max_length=20)
    first_name: str = Field(max_length=50)
    middle_name: Optional[str] = Field(default=None, max_length=50)
    last_name: str = Field(max_length=50)
    second_last_name: Optional[str] = Field(default=None, max_length=50)

    vehicles: list["Vehicle"] = Relationship(back_populates="driver")


class Location(SQLModel, table=True):
    __tablename__ = "location"

    active: bool = Field(default=True)
    city: str = Field(primary_key=True, max_length=100)

    route_stops: list["ScheduleRoute"] = Relationship(back_populates="location")
    packages_origin: list["Package"] = Relationship(
        back_populates="origin",
        sa_relationship_kwargs={"foreign_keys": "Package.origin_city"},
    )
    packages_destination: list["Package"] = Relationship(
        back_populates="destination",
        sa_relationship_kwargs={"foreign_keys": "Package.destination_city"},
    )


class Schedule(SQLModel, table=True):
    __tablename__ = "schedule"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="ck_schedule_end_after_start"),
    )

    license_plate: str = Field(
        foreign_key="vehicle.license_plate",
        primary_key=True,
        max_length=10,
    )
    date: date_type = Field(primary_key=True)
    start_time: time_type = Field(primary_key=True)
    end_time: time_type
    active: bool

    vehicle: "Vehicle" = Relationship(back_populates="schedules")
    route_stops: list["ScheduleRoute"] = Relationship(back_populates="schedule")
    packages: list["Package"] = Relationship(back_populates="assigned_schedule")


class ScheduleRoute(SQLModel, table=True):
    __tablename__ = "schedule_route"
    __table_args__ = (
        ForeignKeyConstraint(
            ["license_plate", "date", "start_time"],
            ["schedule.license_plate", "schedule.date", "schedule.start_time"],
            name="fk_schedule_route_schedule",
        ),
        UniqueConstraint(
            "license_plate",
            "date",
            "start_time",
            "stop_order",
            name="uq_schedule_route_stop_order",
        ),
        CheckConstraint("stop_order >= 1", name="ck_schedule_route_positive_order"),
    )

    license_plate: str = Field(primary_key=True, max_length=10)
    date: date_type = Field(primary_key=True)
    start_time: time_type = Field(primary_key=True)
    city: str = Field(foreign_key="location.city", primary_key=True, max_length=100)
    stop_order: int

    schedule: "Schedule" = Relationship(back_populates="route_stops")
    location: "Location" = Relationship(back_populates="route_stops")


class Package(SQLModel, table=True):
    __tablename__ = "package"
    __table_args__ = (
        ForeignKeyConstraint(
            ["license_plate", "date", "start_time"],
            ["schedule.license_plate", "schedule.date", "schedule.start_time"],
            name="fk_package_schedule",
        ),
        CheckConstraint("weight > 0", name="ck_package_positive_weight"),
        CheckConstraint(
            "origin_city <> destination_city",
            name="ck_package_distinct_cities",
        ),
    )

    id: str = Field(primary_key=True, max_length=36)
    name: str = Field(max_length=100)
    description: str
    departure_time: time_type
    weight: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    origin_city: str = Field(foreign_key="location.city", max_length=100)
    destination_city: str = Field(foreign_key="location.city", max_length=100)
    state_name: str = Field(
        default=PACKAGE_STATE_UNASSIGNED,
        foreign_key="package_state.name",
        max_length=30,
        sa_column_kwargs={
            "server_default": text(f"'{PACKAGE_STATE_UNASSIGNED}'")
        },
    )
    license_plate: Optional[str] = Field(default=None, max_length=10)
    date: Optional[date_type] = Field(default=None)
    start_time: Optional[time_type] = Field(default=None)

    origin: "Location" = Relationship(
        back_populates="packages_origin",
        sa_relationship_kwargs={"foreign_keys": "Package.origin_city"},
    )
    destination: "Location" = Relationship(
        back_populates="packages_destination",
        sa_relationship_kwargs={"foreign_keys": "Package.destination_city"},
    )
    assigned_schedule: Optional["Schedule"] = Relationship(back_populates="packages")
    state: "PackageState" = Relationship(back_populates="packages")


class PackageState(SQLModel, table=True):
    __tablename__ = "package_state"

    name: str = Field(primary_key=True, max_length=30)
    rank: int = Field(unique=True)

    packages: list[Package] = Relationship(back_populates="state")


event.listen(
    Package.__table__,
    "after_create",
    DDL(PACKAGE_STATE_TRANSITION_TRIGGER_SQL).execute_if(dialect="sqlite"),
)


class VehicleType(SQLModel, table=True):
    __tablename__ = "vehicle_type"
    __table_args__ = (
        CheckConstraint("max_capacity > 0", name="ck_vehicle_type_positive_capacity"),
        CheckConstraint("weight > 0", name="ck_vehicle_type_positive_weight"),
        CheckConstraint("alpha > 0", name="ck_vehicle_type_positive_alpha"),
        CheckConstraint("beta > 0", name="ck_vehicle_type_positive_beta"),
    )

    type: str = Field(primary_key=True, max_length=50)
    max_capacity: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    weight: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    alpha: Decimal = Field(gt=0, max_digits=10, decimal_places=8)
    beta: Decimal = Field(gt=0, max_digits=10, decimal_places=8)

    vehicles: list["Vehicle"] = Relationship(back_populates="vehicle_type")


class Vehicle(SQLModel, table=True):
    __tablename__ = "vehicle"
    __table_args__ = (
        CheckConstraint("fuel_capacity > 0", name="ck_vehicle_positive_fuel_capacity"),
    )

    license_plate: str = Field(primary_key=True, max_length=10)
    fuel_capacity: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    id_number: str = Field(foreign_key="driver.id_number", max_length=20)
    type: str = Field(foreign_key="vehicle_type.type", max_length=50)

    driver: "Driver" = Relationship(back_populates="vehicles")
    vehicle_type: "VehicleType" = Relationship(back_populates="vehicles")
    schedules: list["Schedule"] = Relationship(back_populates="vehicle")
