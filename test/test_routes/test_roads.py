def test_get_routes_by_driver(client, sample_data):
    response = client.get(
        f"/api/roads/{sample_data['schedule'].date}/drivers/"
        f"{sample_data['driver'].id_number}"
    )

    assert response.status_code == 200
    assert response.json()[0]["stops"] == [
        {"stop_order": 1, "city": sample_data["origin"].city}
    ]


def test_get_routes_by_driver_returns_not_found(client):
    response = client.get("/api/roads/2026-01-15/drivers/MISSING")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "No routes found for the specified filters"
    }


def test_get_routes_by_vehicle(client, sample_data):
    response = client.get(
        f"/api/roads/{sample_data['schedule'].date}/vehicles/"
        f"{sample_data['vehicle'].license_plate}"
    )

    assert response.status_code == 200
    assert response.json()[0]["license_plate"] == sample_data["vehicle"].license_plate


def test_get_routes_by_vehicle_returns_not_found(client):
    response = client.get("/api/roads/2026-01-15/vehicles/MISSING")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "No routes found for the specified filters"
    }


def test_create_route(client, sample_data):
    response = client.post(
        "/api/roads/",
        json={
            "license_plate": sample_data["schedule"].license_plate,
            "date": str(sample_data["schedule"].date),
            "start_time": "08:00:00",
        },
    )

    assert response.status_code == 201
    assert response.json()["stops"] == []


def test_create_route_returns_not_found_when_schedule_is_missing(client):
    response = client.post(
        "/api/roads/",
        json={
            "license_plate": "MISSING",
            "date": "2026-01-15",
            "start_time": "08:00:00",
        },
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Schedule not found"}


def test_assign_routes_persists_package_and_route_stops(
    client, db_session, sample_data, monkeypatch
):
    from decisionTheory.transportationClasses import Shipping
    from api.routes import roads

    sample_data["package"].departure_time = sample_data["schedule"].start_time
    client.app.state.routes = {}
    client.app.state.model = object()

    def build_shipping(leaving_hour, weight, start_city, end_city, routes, model, id):
        return Shipping(
            [start_city, end_city], leaving_hour, weight, 1, 10, id=id
        )

    def assign_shipments(shipments, trucks, model, routes):
        assert trucks[0].id == sample_data["vehicle"].license_plate
        assert shipments[0].id == sample_data["package"].id
        shipments[0].assignTruck(trucks[0])
        return True

    monkeypatch.setattr(roads, "build_shipping", build_shipping)
    monkeypatch.setattr(roads, "assignShipmentsToDrivers", assign_shipments)

    response = client.post(f"/api/roads/assign/{sample_data['schedule'].date}")

    assert response.status_code == 200
    assert response.json()["complete"] is True
    assert response.json()["unassigned_package_ids"] == []
    assert response.json()["routes"][0]["stops"] == [
        {"stop_order": 1, "city": sample_data["origin"].city},
        {"stop_order": 2, "city": sample_data["destination"].city},
    ]
    db_session.refresh(sample_data["package"])
    assert sample_data["package"].license_plate == sample_data["schedule"].license_plate
    assert sample_data["package"].date == sample_data["schedule"].date
    assert sample_data["package"].start_time == sample_data["schedule"].start_time
    assert sample_data["package"].state_name == "asignado"


def test_assign_routes_keeps_partial_assignments_and_returns_unassigned_ids(
    client, db_session, sample_data, monkeypatch
):
    from decimal import Decimal
    from uuid import uuid4

    from db.models import Package
    from decisionTheory.transportationClasses import Shipping
    from api.routes import roads

    sample_data["package"].departure_time = sample_data["schedule"].start_time
    unassigned_package = Package(
        id=str(uuid4()),
        name="Unassigned package",
        description="A package left unassigned",
        departure_time=sample_data["schedule"].start_time,
        weight=Decimal("3.00"),
        origin_city=sample_data["origin"].city,
        destination_city=sample_data["destination"].city,
    )
    db_session.add(unassigned_package)
    db_session.flush()
    client.app.state.routes = {}
    client.app.state.model = object()

    def build_shipping(leaving_hour, weight, start_city, end_city, routes, model, id):
        return Shipping(
            [start_city, end_city], leaving_hour, weight, 1, 10, id=id
        )

    def assign_shipments(shipments, trucks, model, routes):
        assigned = next(
            shipment
            for shipment in shipments
            if shipment.id == sample_data["package"].id
        )
        assigned.assignTruck(trucks[0])
        return False

    monkeypatch.setattr(roads, "build_shipping", build_shipping)
    monkeypatch.setattr(roads, "assignShipmentsToDrivers", assign_shipments)

    response = client.post(f"/api/roads/assign/{sample_data['schedule'].date}")

    assert response.status_code == 200
    body = response.json()
    assert body["complete"] is False
    assert body["unassigned_package_ids"] == [unassigned_package.id]
    assert "quedaron sin asignar" in body["message"]
    db_session.refresh(sample_data["package"])
    db_session.refresh(unassigned_package)
    assert sample_data["package"].license_plate == sample_data["schedule"].license_plate
    assert sample_data["package"].state_name == "asignado"
    assert unassigned_package.license_plate is None
    assert unassigned_package.state_name == "sin asignar"