def test_get_schedules_by_driver(client, sample_data):
    response = client.get(
        f"/api/schedules/{sample_data['schedule'].date}/drivers/"
        f"{sample_data['driver'].id_number}"
    )

    assert response.status_code == 200
    assert response.json()[0]["license_plate"] == sample_data["vehicle"].license_plate


def test_get_schedules_by_driver_returns_not_found(client):
    response = client.get("/api/schedules/2026-01-15/drivers/MISSING")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "No schedules found for the specified filters"
    }


def test_get_schedules_by_vehicle(client, sample_data):
    response = client.get(
        f"/api/schedules/{sample_data['schedule'].date}/vehicles/"
        f"{sample_data['vehicle'].license_plate}"
    )

    assert response.status_code == 200
    assert response.json()[0]["active"] is True


def test_get_schedules_by_vehicle_returns_not_found(client):
    response = client.get("/api/schedules/2026-01-15/vehicles/MISSING")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "No schedules found for the specified filters"
    }


def test_create_schedule(client, sample_data):
    response = client.post(
        "/api/schedules/",
        json={
            "license_plate": sample_data["vehicle"].license_plate,
            "date": "2026-01-15",
            "start_time": "18:00:00",
            "end_time": "20:00:00",
            "active": True,
        },
    )

    assert response.status_code == 201
    assert response.json()["start_time"] == "18:00:00"


def test_create_schedule_returns_constraint_error(client):
    response = client.post(
        "/api/schedules/",
        json={
            "license_plate": "MISSING",
            "date": "2026-01-15",
            "start_time": "08:00:00",
            "end_time": "17:00:00",
            "active": True,
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "The request violates a foreign key or database constraint"
    }