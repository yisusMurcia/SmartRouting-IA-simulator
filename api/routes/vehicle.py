from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Field, Session, SQLModel, select

from db.models import Vehicle
from db.session import get_session
from api.utilities.persistence import commit_or_raise_integrity_error

router = APIRouter()


class VehicleCreate(SQLModel):
    license_plate: str = Field(max_length=10)
    fuel_capacity: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    id_number: str = Field(max_length=20)
    type: str = Field(max_length=50)


@router.get(
    "/",
    response_model=list[Vehicle],
    tags=["Vehicles"],
    summary="List vehicles",
    response_description="Vehicles registered in the system",
    responses={404: {"description": "No vehicles are registered"}},
)
def get_vehicles(session: Session = Depends(get_session)):
    vehicles = session.exec(select(Vehicle)).all()
    if not vehicles:
        raise HTTPException(status_code=404, detail="No vehicles found")
    return vehicles


@router.get(
    "/{license_plate}",
    response_model=Vehicle,
    tags=["Vehicles"],
    summary="Get a vehicle by license plate",
    response_description="The requested vehicle",
    responses={404: {"description": "Vehicle not found"}},
)
def get_vehicle_by_license_plate(license_plate: str, session: Session = Depends(get_session)):
    statement = select(Vehicle).where(Vehicle.license_plate == license_plate)
    vehicle = session.exec(statement).first()
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return vehicle


@router.post(
    "/",
    response_model=Vehicle,
    status_code=status.HTTP_201_CREATED,
    tags=["Vehicles"],
    summary="Create a vehicle",
    response_description="The created vehicle",
    responses={
        400: {"description": "A foreign key or database constraint was violated"},
    },
)
def create_vehicle(
    vehicle_data: VehicleCreate,
    session: Session = Depends(get_session),
):
    vehicle = Vehicle(**vehicle_data.model_dump())
    session.add(vehicle)
    commit_or_raise_integrity_error(session)
    session.refresh(vehicle)
    return vehicle