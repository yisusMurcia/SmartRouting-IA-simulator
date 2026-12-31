from datetime import date, time
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlmodel import Field, Session, SQLModel, select

from db.models import *
from db.models.entities import PACKAGE_STATE_ASSIGNED, PACKAGE_STATE_UNASSIGNED
from db.session import get_session
from decisionTheory.transportationClasses import *
from decisionTheory.driverAssigments import assignShipmentsToDrivers

router = APIRouter()


class RouteCreate(SQLModel):
    license_plate: str = Field(max_length=10)
    date: date
    start_time: time
    location: str | None = Field(default=None, max_length=50)

class RouteStopResponse(SQLModel):
    stop_order: int
    city: str


class RouteResponse(SQLModel):
    license_plate: str
    date: date
    start_time: time
    stops: list[RouteStopResponse]


class RouteAssignmentResponse(SQLModel):
    complete: bool
    message: str
    routes: list[RouteResponse]
    unassigned_package_ids: list[str]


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

def _build_Truck(schedule: Schedule, session: Session) -> Truck:
    try:
        vehicle = session.exec(
            select(Vehicle).where(Vehicle.license_plate == schedule.license_plate)
        ).first()
        if vehicle is None:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        driver = session.exec(
            select(Driver).where(Driver.id_number == vehicle.id_number)
        ).first()
        vehicle_type = session.exec(
            select(VehicleType).where(VehicleType.type == vehicle.type)
        ).first()
        if driver is None or vehicle_type is None:
            raise HTTPException(status_code=404, detail="Vehicle configuration not found")
        first_stop = session.exec(
            select(ScheduleRoute)
            .where(
                ScheduleRoute.license_plate == schedule.license_plate,
                ScheduleRoute.date == schedule.date,
                ScheduleRoute.start_time == schedule.start_time,
            )
            .order_by(ScheduleRoute.stop_order)
        ).first()
        if first_stop is None:
            raise HTTPException(status_code=404, detail="Schedule starting location not found")
        if not first_stop.location.active:
            raise HTTPException(status_code=404, detail="Schedule not available")
        return Truck(
            maxWeight = vehicle_type.max_capacity,
            location= first_stop.location.city,
            workdayStart=schedule.start_time.hour + schedule.start_time.minute / 60,
            workdayEnd=schedule.end_time.hour + schedule.end_time.minute / 60,
            truckWeight=vehicle_type.weight,
            fuel=vehicle.fuel_capacity,
            alpha=vehicle_type.alpha,
            beta=vehicle_type.beta,
            id=vehicle.license_plate,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to build truck") from exc

def _build_shipping(schedules: list[Schedule], session: Session, route, model) -> List[Shipping]:
    try:
        start_times = {schedule.start_time for schedule in schedules}
        if not start_times:
            return []
        packages = session.exec(
            select(Package).where(
                Package.departure_time.in_(start_times),
                Package.state_name == PACKAGE_STATE_UNASSIGNED,
                Package.license_plate.is_(None),
                Package.date.is_(None),
                Package.start_time.is_(None),
            )
        ).all()
        shipping: List[Shipping] = []
        for package in packages:
            origin: Location = package.origin
            destination: Location = package.destination
            if not origin.active or not destination.active:
                raise HTTPException(status_code=404, detail="Package location not available")
            leaving_hour = (
                package.departure_time.hour
                + package.departure_time.minute / 60
                + package.departure_time.second / 3600
            )
            shipment = build_shipping(
                leaving_hour,
                package.weight,
                origin.city,
                destination.city,
                route,
                model,
                id=package.id,
            )
            shipping.append(shipment)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to build shipping") from exc
    return shipping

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
    if route_data.location is not None:
        location = session.exec(
            select(Location).where(Location.city == route_data.location)
        ).first()
        if location is None or not location.active:
            raise HTTPException(status_code=404, detail="Location not available")
        session.add(
            ScheduleRoute(
                license_plate=route_data.license_plate,
                date=route_data.date,
                start_time=route_data.start_time,
                stop_order=1,
                city=route_data.location,
            )
        )
        session.commit()
    return {
        "license_plate": route_data.license_plate,
        "date": route_data.date,
        "start_time": route_data.start_time,
        "stops": (
            [{"stop_order": 1, "city": route_data.location}]
            if route_data.location is not None
            else []
        ),
    }

@router.post(
    "/assign/{day}",
    response_model=RouteAssignmentResponse,
    tags=["Routes"],
    summary="Assign the routes of the day for every driver and vehicle",
    response_description="The routes with the assigned drivers and vehicles for the specified day, the message contains all the possible assignments and the unassigned packages",
    responses={404: {"description": "Route not found"}},
)
def assign_routes(request: Request,
    day: date,
    session: Session = Depends(get_session),
):
    schedules = session.exec(
        select(Schedule).where(Schedule.date == day)
    ).all()
    if not schedules:
        raise HTTPException(status_code=404, detail="No schedules found for the specified day")
    trucks: list[Truck] = []
    truck_schedules: dict[Truck, Schedule] = {}
    for schedule in schedules:
        truck = _build_Truck(schedule, session)
        trucks.append(truck)
        truck_schedules[truck] = schedule

    shipping = _build_shipping(
        schedules, session, request.app.state.routes, request.app.state.model
    )
    assignment_complete = not shipping or assignShipmentsToDrivers(
        shipping, trucks, request.app.state.model, request.app.state.routes
    )
    unassigned_package_ids = [
        str(shipment.id) for shipment in shipping if shipment.truck is None
    ]
    if assignment_complete:
        message = f"Se asignaron los {len(shipping)} paquetes."
    else:
        message = (
            f"Se asignaron {len(shipping) - len(unassigned_package_ids)} "
            f"de {len(shipping)} paquetes; {len(unassigned_package_ids)} "
            "quedaron sin asignar."
        )

    packages = {
        package.id: package
        for package in session.exec(
            select(Package).where(
                Package.id.in_([shipment.id for shipment in shipping])
            )
        ).all()
    }
    new_stops: list[ScheduleRoute] = []
    package_assignments: list[tuple[Package, Schedule]] = []
    for truck in trucks:
        schedule = truck_schedules[truck]
        assigned_shipments = sorted(
            truck.shipments, key=lambda shipment: shipment.leavingHour
        )
        existing_stops = session.exec(
            select(ScheduleRoute)
            .where(
                ScheduleRoute.license_plate == schedule.license_plate,
                ScheduleRoute.date == schedule.date,
                ScheduleRoute.start_time == schedule.start_time,
            )
            .order_by(ScheduleRoute.stop_order)
        ).all()
        known_cities = {stop.city for stop in existing_stops}
        next_stop_order = max(
            (stop.stop_order for stop in existing_stops), default=0
        ) + 1

        for shipment in assigned_shipments:
            package = packages.get(shipment.id)
            if package is None:
                raise HTTPException(
                    status_code=404, detail="Assigned package not found"
                )
            package_assignments.append((package, schedule))

            for city in shipment.road:
                if city in known_cities:
                    continue
                location = session.get(Location, city)
                if location is None:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Route city '{city}' is not a known location",
                    )
                if not location.active:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Route city '{city}' is not available",
                    )
                new_stops.append(
                    ScheduleRoute(
                        license_plate=schedule.license_plate,
                        date=schedule.date,
                        start_time=schedule.start_time,
                        stop_order=next_stop_order,
                        city=city,
                    )
                )
                known_cities.add(city)
                next_stop_order += 1

    for package, schedule in package_assignments:
        package.license_plate = schedule.license_plate
        package.date = schedule.date
        package.start_time = schedule.start_time
        package.state_name = PACKAGE_STATE_ASSIGNED
    session.add_all(new_stops)
    session.commit()
    return {
        "complete": assignment_complete,
        "message": message,
        "routes": _get_routes(day, session),
        "unassigned_package_ids": unassigned_package_ids,
    }