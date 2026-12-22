from datetime import date, time

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Field, Session, SQLModel, select

from db.models import Schedule, ScheduleRoute, Vehicle
from db.session import get_session

router = APIRouter()


class RouteCreate(SQLModel):
    license_plate: str = Field(max_length=10)
    date: date
    start_time: time


class RouteStopResponse(SQLModel):
    stop_order: int
    city: str


class RouteResponse(SQLModel):
    license_plate: str
    date: date
    start_time: time
    stops: list[RouteStopResponse]


def _get_routes(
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
        statement.order_by(Schedule.license_plate, Schedule.start_time)
    ).all()
    if not schedules:
        raise HTTPException(
            status_code=404,
            detail="No routes found for the specified filters",
        )

    routes = {
        (schedule.license_plate, schedule.date, schedule.start_time): {
            "license_plate": schedule.license_plate,
            "date": schedule.date,
            "start_time": schedule.start_time,
            "stops": [],
        }
        for schedule in schedules
    }

    license_plates = {schedule.license_plate for schedule in schedules}
    stops = session.exec(
        select(ScheduleRoute)
        .where(
            ScheduleRoute.date == day,
            ScheduleRoute.license_plate.in_(license_plates),
        )
        .order_by(
            ScheduleRoute.license_plate,
            ScheduleRoute.start_time,
            ScheduleRoute.stop_order,
        )
    ).all()
    for stop in stops:
        key = (stop.license_plate, stop.date, stop.start_time)
        if key in routes:
            routes[key]["stops"].append(
                {"stop_order": stop.stop_order, "city": stop.city}
            )

    return list(routes.values())


@router.get(
    "/{day}/drivers/{driver_id}",
    response_model=list[RouteResponse],
    tags=["Routes"],
    summary="Get a driver's routes for a date",
    response_description="Routes for the specified driver and date",
    responses={404: {"description": "No routes match the specified driver and date"}},
)
def get_routes_by_driver(
    day: date,
    driver_id: str,
    session: Session = Depends(get_session),
):
    return _get_routes(day, session, driver_id=driver_id)


@router.get(
    "/{day}/vehicles/{license_plate}",
    response_model=list[RouteResponse],
    tags=["Routes"],
    summary="Get a vehicle's routes for a date",
    response_description="Routes for the specified vehicle and date",
    responses={404: {"description": "No routes match the specified vehicle and date"}},
)
def get_routes_by_vehicle(
    day: date,
    license_plate: str,
    session: Session = Depends(get_session),
):
    return _get_routes(day, session, license_plate=license_plate)


@router.post(
    "/",
    response_model=RouteResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Routes"],
    summary="Create an empty route for a schedule",
    response_description="The route created with no stops",
    responses={404: {"description": "Schedule not found"}},
)
def create_route(
    route_data: RouteCreate,
    session: Session = Depends(get_session),
):
    schedule = session.exec(
        select(Schedule).where(
            Schedule.license_plate == route_data.license_plate,
            Schedule.date == route_data.date,
            Schedule.start_time == route_data.start_time,
        )
    ).first()
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")

    return {
        "license_plate": route_data.license_plate,
        "date": route_data.date,
        "start_time": route_data.start_time,
        "stops": [],
    }