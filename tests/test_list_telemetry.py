"""GET /telemetry"""

import pytest


@pytest.fixture
def add(client, valid_entry):
    def _add(**overrides):
        response = client.post("/telemetry", json={**valid_entry, **overrides})
        assert response.status_code == 201, response.text
        return response.json()

    return _add


def ids(response):
    return [entry["id"] for entry in response.json()]


def test_returns_empty_list_when_there_is_no_data(client):
    response = client.get("/telemetry")

    assert response.status_code == 200
    assert response.json() == []


def test_returns_all_entries_newest_first(client, add):
    middle = add(timestamp="2026-12-16T11:00:00Z")
    oldest = add(timestamp="2026-12-16T10:00:00Z")
    newest = add(timestamp="2026-12-16T12:00:00Z")

    response = client.get("/telemetry")

    assert ids(response) == [newest["id"], middle["id"], oldest["id"]]


def test_orders_entries_with_the_same_timestamp_by_newest_id(client, add):
    first = add()
    second = add()

    assert ids(client.get("/telemetry")) == [second["id"], first["id"]]


def test_filters_by_satellite_id(client, add):
    sat1 = add(satelliteId="SAT-1")
    add(satelliteId="SAT-2")

    response = client.get("/telemetry", params={"satelliteId": "SAT-1"})

    assert ids(response) == [sat1["id"]]


def test_satellite_id_filter_is_an_exact_match(client, add):
    add(satelliteId="SAT-10")
    add(satelliteId="sat-1")

    response = client.get("/telemetry", params={"satelliteId": "SAT-1"})

    assert response.json() == []


def test_filters_by_status(client, add):
    critical = add(status="critical")
    add(status="healthy")
    add(status="warning")

    response = client.get("/telemetry", params={"status": "critical"})

    assert ids(response) == [critical["id"]]


def test_status_filter_ignores_case(client, add):
    warning = add(status="warning")

    response = client.get("/telemetry", params={"status": "WARNING"})

    assert ids(response) == [warning["id"]]


def test_combines_satellite_and_status_filters(client, add):
    match = add(satelliteId="SAT-1", status="critical")
    add(satelliteId="SAT-1", status="healthy")
    add(satelliteId="SAT-2", status="critical")

    response = client.get("/telemetry", params={"satelliteId": "SAT-1", "status": "critical"})

    assert ids(response) == [match["id"]]


def test_returns_empty_list_when_nothing_matches(client, add):
    add(satelliteId="SAT-1")

    response = client.get("/telemetry", params={"satelliteId": "SAT-404"})

    assert response.status_code == 200
    assert response.json() == []


def test_rejects_unknown_status_filter(client):
    response = client.get("/telemetry", params={"status": "exploded"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "status"]


@pytest.mark.parametrize("query", ["satelliteId=", "status=", "satelliteId=&status="])
def test_treats_empty_filters_as_no_filter(client, add, query):
    first = add(satelliteId="SAT-1", status="healthy")
    second = add(satelliteId="SAT-2", status="critical")

    response = client.get(f"/telemetry?{query}")

    assert response.status_code == 200
    assert ids(response) == [second["id"], first["id"]]
