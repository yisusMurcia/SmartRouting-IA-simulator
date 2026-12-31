def test_get_package(client, sample_data):
    response = client.get(f"/api/packages/{sample_data['package'].id}")

    assert response.status_code == 200
    assert response.json()["origin_city"] == sample_data["origin"].city


def test_get_package_returns_not_found(client):
    response = client.get("/api/packages/MISSING")

    assert response.status_code == 404
    assert response.json() == {"detail": "Package not found"}


def test_list_packages(client, sample_data):
    response = client.get("/api/packages/")

    assert response.status_code == 200
    assert response.json()[0]["id"] == sample_data["package"].id


def test_list_packages_returns_not_found_when_empty(client):
    response = client.get("/api/packages/")

    assert response.status_code == 404
    assert response.json() == {"detail": "No packages found"}


def test_create_package(client, sample_data):
    response = client.post(
        "/api/packages/",
        json={
            "departure_time": "10:00:00",
            "name": "New package",
            "description": "A test package",
            "weight": "3.25",
            "origin_city": sample_data["origin"].city,
            "destination_city": sample_data["destination"].city,
        },
    )

    assert response.status_code == 201
    assert response.json()["id"]
    assert response.json()["name"] == "New package"
    assert response.json()["description"] == "A test package"
    assert response.json()["origin_city"] == sample_data["origin"].city
    assert response.json()["state_name"] == "sin asignar"


def test_create_package_returns_foreign_key_error(client):
    response = client.post(
        "/api/packages/",
        json={
            "departure_time": "10:00:00",
            "name": "Invalid package",
            "description": "References missing locations",
            "weight": "3.25",
            "origin_city": "MISSING-ORIGIN",
            "destination_city": "MISSING-DESTINATION",
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "The request violates a foreign key or database constraint"
    }


def test_update_package_state_allows_forward_progression_and_cancellation(
    client, sample_data
):
    package_id = sample_data["package"].id

    assigned = client.patch(
        f"/api/packages/{package_id}/state",
        json={"state": "asignado"},
    )
    assert assigned.status_code == 200
    assert assigned.json()["state_name"] == "asignado"

    in_transit = client.patch(
        f"/api/packages/{package_id}/state",
        json={"state": "en transporte"},
    )
    assert in_transit.status_code == 200
    assert in_transit.json()["state_name"] == "en transporte"

    delivered = client.patch(
        f"/api/packages/{package_id}/state",
        json={"state": "entregado"},
    )
    assert delivered.status_code == 200
    assert delivered.json()["state_name"] == "entregado"

    canceled = client.patch(
        f"/api/packages/{package_id}/state",
        json={"state": "cancelado"},
    )
    assert canceled.status_code == 200
    assert canceled.json()["state_name"] == "cancelado"


def test_update_package_state_rejects_backward_transition(client, db_session, sample_data):
    sample_data["package"].state_name = "asignado"
    db_session.flush()

    response = client.patch(
        f"/api/packages/{sample_data['package'].id}/state",
        json={"state": "sin asignar"},
    )

    assert response.status_code == 400


def test_update_package_state_rejects_unknown_package(client):
    response = client.patch(
        "/api/packages/MISSING/state",
        json={"state": "asignado"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Package not found"}


def test_update_package_state_rejects_unknown_state(client, sample_data):
    response = client.patch(
        f"/api/packages/{sample_data['package'].id}/state",
        json={"state": "unknown"},
    )

    assert response.status_code == 422