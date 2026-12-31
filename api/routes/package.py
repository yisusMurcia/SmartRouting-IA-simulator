from datetime import date, time
from decimal import Decimal
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Field, Session, SQLModel, select

from db.models import Package, PackageState
from db.session import get_session
from api.utilities.persistence import commit_or_raise_integrity_error
from db.models.entities import (
    PACKAGE_STATE_ASSIGNED,
    PACKAGE_STATE_CANCELED,
    PACKAGE_STATE_DELIVERED,
    PACKAGE_STATE_IN_TRANSIT,
    PACKAGE_STATE_UNASSIGNED,
)

router = APIRouter()


class PackageCreate(SQLModel):
    name: str = Field(max_length=100)
    description: str
    departure_time: time
    weight: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    origin_city: str = Field(max_length=100)
    destination_city: str = Field(max_length=100)
    license_plate: str | None = Field(default=None, max_length=10)
    date: date | None = None
    start_time: time | None = None


class PackageStateUpdate(SQLModel):
    state: Literal[
        PACKAGE_STATE_UNASSIGNED,
        PACKAGE_STATE_CANCELED,
        PACKAGE_STATE_ASSIGNED,
        PACKAGE_STATE_IN_TRANSIT,
        PACKAGE_STATE_DELIVERED,
    ]


@router.get(
    "/{package_id}",
    response_model=Package,
    tags=["Packages"],
    summary="Get a package by UUID",
    response_description="The requested package",
    responses={404: {"description": "Package not found"}},
)
def get_package(package_id: str, session: Session = Depends(get_session)):
    statement = select(Package).where(Package.id == package_id)
    package = session.exec(statement).first()
    if package is None:
        raise HTTPException(status_code=404, detail="Package not found")
    return package

@router.get(
    "/",
    response_model=list[Package],
    tags=["Packages"],
    summary="List packages",
    response_description="Packages registered in the system",
    responses={404: {"description": "No packages are registered"}},
)
def get_all_packages(session: Session = Depends(get_session)):
    packages = session.exec(select(Package)).all()
    if not packages:
        raise HTTPException(status_code=404, detail="No packages found")
    return packages


@router.post(
    "/",
    response_model=Package,
    status_code=status.HTTP_201_CREATED,
    tags=["Packages"],
    summary="Create a package",
    response_description="The created package, identified by a generated UUID",
    responses={
        400: {"description": "A foreign key or database constraint was violated"},
    },
)
def create_package(
    package_data: PackageCreate,
    session: Session = Depends(get_session),
):
    package = Package(id=str(uuid4()), **package_data.model_dump())
    session.add(package)
    commit_or_raise_integrity_error(session)
    session.refresh(package)
    return package



@router.patch(
    "/{package_id}/state",
    response_model=Package,
    tags=["Packages"],
    summary="Update a package state",
    response_description="The package with its updated state",
    responses={
        400: {"description": "The package state cannot move backwards"},
        404: {"description": "Package or state not found"},
    },
)
def update_package_state(
    package_id: str,
    state_data: PackageStateUpdate,
    session: Session = Depends(get_session),
):
    package = session.get(Package, package_id)
    if package is None:
        raise HTTPException(status_code=404, detail="Package not found")

    next_state = session.get(PackageState, state_data.state)
    if next_state is None:
        raise HTTPException(status_code=404, detail="Package state not found")

    package.state_name = next_state.name
    commit_or_raise_integrity_error(session)
    session.refresh(package)
    return package