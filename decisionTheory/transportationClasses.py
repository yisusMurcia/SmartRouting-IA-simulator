import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from decisionTheory.expectiMax import expectimax
from routing.distanceGetter import getDistance
class Truck:
    id = 0
    def __init__(self, maxWeight: float, location: str, workdayStart: float, workdayEnd: float, truckWeight = 11000, fuel = 450, alpha = 2.1e-4, beta = 6.2e-6, id: str | int | None = None):
        self.id = Truck.id if id is None else id
        self.maxWeight = maxWeight
        self.location = location
        self.workdayStart = workdayStart
        self.workdayEnd = workdayEnd if workdayEnd > workdayStart else workdayStart + 24
        self.truckWeight = truckWeight
        self.fuel = fuel
        self.alpha = alpha
        self.beta = beta
        self.domain:list[Shipping] = []
        self.shipments: list[Shipping] = []
        Truck.id += 1

    def calculateFuelConsumption(self, distance: float, time: float, weight: float) -> float:
        distance = distance / 1000 #convert m to Km
        avgSpeed = distance / time
        fuelC = distance * (self.alpha * avgSpeed**2 + self.beta* (weight + self.truckWeight)) 
        return fuelC

class Shipping:
    id = 0
    def __init__(self,  road: list[str], leavingHour: float, weight: float, time: float, distance: float, id: str | int | None = None):
        self.id = Shipping.id if id is None else id
        self.road = road
        self.leavingHour = leavingHour
        self.weight = weight
        self.time = time
        self.truck: None | Truck = None
        self.domain: list[Truck] = []
        self.distance = distance
        Shipping.id += 1

    def setDomain(self, domain: list[Truck]):
        self.domain = [Truck for Truck in domain if (self.weight <= Truck.maxWeight and self.leavingHour >= Truck.workdayStart and (self.leavingHour + self.time) <= Truck.workdayEnd)]
        self.domain.sort(key=lambda x: x.workdayStart)

    def removeTruckFromDomain(self, Truck: Truck):
        if Truck in self.domain:
            self.domain.remove(Truck)

    def assignTruck(self, Truck: Truck):
        self.truck = Truck
        if self not in Truck.shipments:
            Truck.shipments.append(self)
        self.removeTruckFromDomain(Truck)

    def removeTruck(self):
        if self.truck:
            if self.truck not in self.domain:
                self.domain.append(self.truck)
            if self in self.truck.shipments:
                self.truck.shipments.remove(self)
            self.truck = None

def build_shipping(leaving_hour: float, weight:float, start_city: str, end_city: str, routes: dict, model: object, id: str | None = None) -> Shipping:
    time, road = expectimax(start_city, end_city, leaving_hour, routes, model)
    distance = getDistance(road, routes)
    return Shipping(road=road, leavingHour=leaving_hour, weight=weight, time=time, distance=distance, id=id)