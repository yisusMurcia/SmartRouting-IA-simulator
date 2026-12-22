from datetime import date, time

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Field, Session, SQLModel, select

from db.models import Schedule, Vehicle
from db.session import get_session
from api.utilities.persistence import commit_or_raise_integrity_error

router = APIRouter()


class ScheduleCreate(SQLModel):
    license_plate: str = Field(max_length=10)
    date: date
    start_time: time
    end_time: time
    active: bool


class ScheduleResponse(SQLModel):
    license_plate: str
    date: date
    start_time: time
    end_time: time
    active: bool


def _get_schedules(
    day: date,
    session: Session,
    driver_id: str | None = None,
    license_plate: str | None = None,
) -> list[dict]:
    statement = select(Schedule).where(Schedule.date == day)

    if driver_id is not None:
        statement = statement.join(Vehicle).where(Vehicle.id_number == driver_id)
    if license_plate is not None:
        statement = statement.where(Schedule.license_plate == license_plate)

    schedules = session.exec(
        statement.order_by(Schedule.start_time, Schedule.license_plate)
    ).all()
    if not schedules:
        raise HTTPException(
            status_code=404,
            detail="No schedules found for the specified filters",
        )
    return [
        {
            "license_plate": schedule.license_plate,
            "date": schedule.date,
            "start_time": schedule.start_time,
            "end_time": schedule.end_time,
            "active": schedule.active,
        }
        for schedule in schedules
    ]


@router.get(
    "/{day}/drivers/{driver_id}",
    response_model=list[ScheduleResponse],
    tags=["Schedules"],
    summary="Get a driver's schedules for a date",
    response_description="Schedules for the specified driver and date",
    responses={404: {"description": "No schedules match the specified driver and date"}},
)
def get_schedules_by_driver(
    day: date,
    driver_id: str,
    session: Session = Depends(get_session),
):
    return _get_schedules(day, session, driver_id=driver_id)


@router.get(
    "/{day}/vehicles/{license_plate}",
    response_model=list[ScheduleResponse],
    tags=["Schedules"],
    summary="Get a vehicle's schedules for a date",
    response_description="Schedules for the specified vehicle and date",
    responses={404: {"description": "No schedules match the specified vehicle and date"}},
)
def get_schedules_by_vehicle(
    day: date,
    license_plate: str,
    session: Session = Depends(get_session),
):
    return _get_schedules(day, session, license_plate=license_plate)


@router.post(
    "/",
    response_model=ScheduleResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Schedules"],
    summary="Create a schedule",
    response_description="The created schedule",
    responses={
        400: {"description": "A foreign key or database constraint was violated"},
    },
)
def create_schedule(
    schedule_data: ScheduleCreate,
    session: Session = Depends(get_session),
):
    schedule = Schedule(**schedule_data.model_dump())
    session.add(schedule)
    commit_or_raise_integrity_error(session)
    session.refresh(schedule)
    return schedule