from db.models.entities import (
    Driver,
    Location,
    Package,
    Schedule,
    ScheduleRoute,
    Vehicle,
    VehicleType,
)

MODEL_CLASSES = (
    Driver,
    Location,
    Package,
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
    "Schedule",
    "ScheduleRoute",
    "Vehicle",
    "VehicleType",
]
