def test_list_vehicles(client, sample_data):
    response = client.get("/api/vehicles/")

    assert response.status_code == 200
    assert response.json()[0]["license_plate"] == sample_data["vehicle"].license_plate


def test_list_vehicles_returns_not_found_when_empty(client):
    response = client.get("/api/vehicles/")

    assert response.status_code == 404
    assert response.json() == {"detail": "No vehicles found"}


def test_get_vehicle_by_license_plate(client, sample_data):
    response = client.get(
        f"/api/vehicles/{sample_data['vehicle'].license_plate}"
    )

    assert response.status_code == 200
    assert response.json()["id_number"] == sample_data["driver"].id_number


def test_get_vehicle_returns_not_found(client):
    response = client.get("/api/vehicles/MISSING")

    assert response.status_code == 404
    assert response.json() == {"detail": "Vehicle not found"}


def test_create_vehicle(client, sample_data):
    response = client.post(
        "/api/vehicles/",
        json={
            "license_plate": "V-NEW-001",
            "fuel_capacity": "75.00",
            "id_number": sample_data["driver"].id_number,
            "type": sample_data["vehicle_type"].type,
        },
    )

    assert response.status_code == 201
    assert response.json()["license_plate"] == "V-NEW-001"


def test_create_vehicle_returns_foreign_key_error(client):
    response = client.post(
        "/api/vehicles/",
        json={
            "license_plate": "V-INVALID",
            "fuel_capacity": "75.00",
            "id_number": "MISSING",
            "type": "MISSING",
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "The request violates a foreign key or database constraint"
    }