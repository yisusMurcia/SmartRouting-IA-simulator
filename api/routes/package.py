from datetime import date, time
from decimal import Decimal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Field, Session, SQLModel, select

from db.models import Package
from db.session import get_session
from api.utilities.persistence import commit_or_raise_integrity_error

router = APIRouter()


class PackageCreate(SQLModel):
    departure_time: time
    weight: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    origin_city: str = Field(max_length=100)
    destination_city: str = Field(max_length=100)
    license_plate: str | None = Field(default=None, max_length=10)
    date: date | None = None
    start_time: time | None = None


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