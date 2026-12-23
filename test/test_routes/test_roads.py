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