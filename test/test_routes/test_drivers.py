from db.models import Driver


def test_list_drivers(client, sample_data):
    response = client.get("/api/drivers/")

    assert response.status_code == 200
    assert response.json()[0]["id_number"] == sample_data["driver"].id_number


def test_list_drivers_returns_not_found_when_empty(client):
    response = client.get("/api/drivers/")

    assert response.status_code == 404
    assert response.json() == {"detail": "No drivers found"}


def test_create_driver(client):
    response = client.post(
        "/api/drivers/",
        json={
            "id_number": "D-NEW-001",
            "first_name": "Grace",
            "last_name": "Hopper",
        },
    )

    assert response.status_code == 201
    assert response.json()["id_number"] == "D-NEW-001"


def test_create_driver_returns_constraint_error(client, db_session):
    db_session.execute(
        Driver.__table__.insert().values(
            id_number="D-DUPLICATE",
            first_name="Existing",
            last_name="Driver",
        )
    )
    response = client.post(
        "/api/drivers/",
        json={
            "id_number": "D-DUPLICATE",
            "first_name": "Duplicate",
            "last_name": "Driver",
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "The request violates a foreign key or database constraint"
    }