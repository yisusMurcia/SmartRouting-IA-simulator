from db.models.entities import (
    Driver,
    Location,
    Package,
    PackageState,
    Schedule,
    ScheduleRoute,
    Vehicle,
    VehicleType,
)

MODEL_CLASSES = (
    Driver,
    Location,
    Package,
    PackageState,
    Schedule,
    ScheduleRoute,
    Vehicle,
    VehicleType,
)

__all__ = [
    "Driver",
    "Location",
    "MODEL_CLASSES",
    "Package",
    "PackageState",
    "Schedule",
    "ScheduleRoute",
    "Vehicle",
    "VehicleType",
]
