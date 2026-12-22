from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Field, Session, SQLModel, select

from db.models import Driver
from db.session import get_session
from api.utilities.persistence import commit_or_raise_integrity_error

router = APIRouter()


class DriverCreate(SQLModel):
    id_number: str = Field(max_length=20)
    first_name: str = Field(max_length=50)
    middle_name: str | None = Field(default=None, max_length=50)
    last_name: str = Field(max_length=50)
    second_last_name: str | None = Field(default=None, max_length=50)


@router.get(
    "/",
    response_model=list[Driver],
    tags=["Drivers"],
    summary="List drivers",
    response_description="Drivers registered in the system",
    responses={404: {"description": "No drivers are registered"}},
)
def get_drivers(session: Session = Depends(get_session)):
    drivers = session.exec(select(Driver)).all()
    if not drivers:
        raise HTTPException(status_code=404, detail="No drivers found")
    return drivers


@router.post(
    "/",
    response_model=Driver,
    status_code=status.HTTP_201_CREATED,
    tags=["Drivers"],
    summary="Create a driver",
    response_description="The created driver",
    responses={
        400: {"description": "A database constraint was violated"},
    },
)
def create_driver(
    driver_data: DriverCreate,
    session: Session = Depends(get_session),
):
    driver = Driver(**driver_data.model_dump())
    session.add(driver)
    commit_or_raise_integrity_error(session)
    session.refresh(driver)
    return driver