import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from decisionTheory.transportationClasses import Truck, Shipping
from routing.AStar import search
from routing.distanceGetter import getDistance

def update_domains(ship_start_time: float, ship_end_time: float, driver: Truck, shipping: list[Shipping]):
    affected_shipping = getAffectedShippings(driver, shipping)
    for ship in affected_shipping:
        shippingEndTime = ship.leavingHour + ship.time
        if ship.leavingHour < ship_end_time and shippingEndTime > ship_start_time:
            ship.removeTruckFromDomain(driver)
    return affected_shipping

def getAffectedShippings(driver: Truck, shipping: list[Shipping]):
    return [ship for ship in shipping if driver in ship.domain]

def checkFeasibility(driver: Truck, ship: Shipping, model, routes) -> tuple[bool, float]:
    # Check workday constraints
    scheduled_shipments = list(driver.shipments)
    scheduled_shipments.append(ship)
    scheduled_shipments.sort(key=lambda item: item.leavingHour)
    hour = driver.workdayStart
    fuelConsumption = 0
    location = driver.location
    for current_ship in scheduled_shipments:
        nextLocation = current_ship.road[0]
        if location != nextLocation:
            path, travelTime = search(location, nextLocation, hour, routes, model)
            if not path:
                return False, 0
            hour += travelTime/60
            dist = getDistance(path)
            fuelConsumption += driver.calculateFuelConsumption(dist, travelTime, 0)

        if hour > current_ship.leavingHour:
            return False, 0
        
        fuelConsumption += driver.calculateFuelConsumption(
            current_ship.distance, current_ship.time, current_ship.weight
        )

        hour = current_ship.leavingHour + current_ship.time
        location = current_ship.road[-1]

        if hour > driver.workdayEnd:
            return False, 0
    
    if fuelConsumption > driver.fuel:
        return False, 0
    return True, ship.leavingHour

def assignShipmentsToDrivers(shipping: list[Shipping], drivers: list[Truck], model, routes) -> bool:
    for ship in shipping:
        ship.setDomain(drivers)
    return backtracking(shipping, drivers, model, routes)

def backtracking(shipping: list[Shipping], drivers: list[Truck], model, routes) -> bool:
    best_count = -1
    best_state: None | tuple[list[Truck| None], list[list[Truck]], list[list[Shipping]]] = None

    def search_assignments() -> bool:
        nonlocal best_count, best_state

        assigned_count = sum(ship.truck is not None for ship in shipping)
        if assigned_count > best_count:
            best_count = assigned_count
            best_state = (
                [ship.truck for ship in shipping],
                [list(ship.domain) for ship in shipping],
                [list(driver.shipments) for driver in drivers],
            )

        if assigned_count == len(shipping):
            return True

        unassigned = [ship for ship in shipping if ship.truck is None]
        if assigned_count + sum(bool(ship.domain) for ship in unassigned) <= best_count:
            return False

        ship = min(unassigned, key=lambda item: len(item.domain))
        candidates = sorted(
            ship.domain,
            key=lambda driver: len(getAffectedShippings(driver, shipping)),
            reverse=True,
        )

        for driver in candidates:
            feasible, start_time = checkFeasibility(driver, ship, model, routes)
            if not feasible:
                continue

            previous_domains = {item: list(item.domain) for item in shipping}
            previous_driver_shipments = {
                item: list(item.shipments) for item in drivers
            }

            ship.assignTruck(driver)
            update_domains(
                start_time, ship.leavingHour + ship.time, driver, shipping
            )

            if search_assignments():
                return True

            for item in shipping:
                item.domain = previous_domains[item]
            for item in drivers:
                item.shipments = previous_driver_shipments[item]
            ship.truck = None

        return False

    if search_assignments():
        return True

    if best_state is not None:
        best_trucks, best_domains, best_driver_shipments = best_state
        for ship, truck, domain in zip(shipping, best_trucks, best_domains):
            ship.truck = truck
            ship.domain = domain
        for driver, shipments in zip(drivers, best_driver_shipments):
            driver.shipments = shipments
    return False
