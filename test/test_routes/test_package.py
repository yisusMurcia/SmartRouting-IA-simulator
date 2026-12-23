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
            "weight": "3.25",
            "origin_city": sample_data["origin"].city,
            "destination_city": sample_data["destination"].city,
        },
    )

    assert response.status_code == 201
    assert response.json()["id"]
    assert response.json()["origin_city"] == sample_data["origin"].city


def test_create_package_returns_foreign_key_error(client):
    response = client.post(
        "/api/packages/",
        json={
            "departure_time": "10:00:00",
            "weight": "3.25",
            "origin_city": "MISSING-ORIGIN",
            "destination_city": "MISSING-DESTINATION",
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "The request violates a foreign key or database constraint"
    }