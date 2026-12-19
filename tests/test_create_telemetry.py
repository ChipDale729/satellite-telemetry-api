"""POST /telemetry"""

import pytest


def test_creates_entry_and_returns_it_with_an_id(client, valid_entry):
    response = client.post("/telemetry", json=valid_entry)

    assert response.status_code == 201
    assert response.json() == {"id": 1, **valid_entry}


def test_created_entry_is_stored(client, valid_entry):
    created = client.post("/telemetry", json=valid_entry).json()

    assert client.get("/telemetry").json()["items"] == [created]


def test_assigns_a_new_id_to_each_entry(client, valid_entry):
    ids = [client.post("/telemetry", json=valid_entry).json()["id"] for _ in range(3)]

    assert ids == [1, 2, 3]


def test_converts_timestamp_to_utc(client, valid_entry):
    response = client.post(
        "/telemetry", json={**valid_entry, "timestamp": "2026-12-16T12:30:00+02:00"}
    )

    assert response.json()["timestamp"] == "2026-12-16T10:30:00Z"


def test_keeps_fractional_seconds(client, valid_entry):
    response = client.post(
        "/telemetry", json={**valid_entry, "timestamp": "2026-12-16T10:00:00.123456Z"}
    )

    assert response.json()["timestamp"] == "2026-12-16T10:00:00.123456Z"


@pytest.mark.parametrize("status", ["Healthy", "WARNING", "cRiTiCaL"])
def test_accepts_status_in_any_case_and_stores_lowercase(client, valid_entry, status):
    response = client.post("/telemetry", json={**valid_entry, "status": status})

    assert response.status_code == 201
    assert response.json()["status"] == status.lower()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("timestamp", "yesterday", id="timestamp not ISO 8601"),
        pytest.param("timestamp", "2026-13-45T10:00:00Z", id="timestamp impossible date"),
        pytest.param("timestamp", "2026-12-16T10:00:00", id="timestamp without timezone"),
        pytest.param("timestamp", 1765879200, id="timestamp as unix number"),
        pytest.param("altitude", 0, id="altitude zero"),
        pytest.param("altitude", -550.2, id="altitude negative"),
        pytest.param("altitude", "high", id="altitude not a number"),
        pytest.param("velocity", 0, id="velocity zero"),
        pytest.param("velocity", -7.6, id="velocity negative"),
        pytest.param("velocity", None, id="velocity null"),
        pytest.param("status", "fine", id="status not in the fixed set"),
        pytest.param("status", "", id="status empty"),
        pytest.param("satelliteId", "", id="satelliteId empty"),
        pytest.param("satelliteId", "SAT 001/x", id="satelliteId with disallowed characters"),
        pytest.param("satelliteId", "S" * 65, id="satelliteId too long"),
    ],
)
def test_rejects_invalid_field(client, valid_entry, field, value):
    response = client.post("/telemetry", json={**valid_entry, field: value})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert client.get("/telemetry").json()["items"] == []


@pytest.mark.parametrize("field", ["satelliteId", "timestamp", "altitude", "velocity", "status"])
def test_rejects_missing_field(client, valid_entry, field):
    del valid_entry[field]

    response = client.post("/telemetry", json=valid_entry)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


def test_rejects_body_that_is_not_json(client):
    response = client.post(
        "/telemetry", content="not json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("550", id="numeric string"),
        pytest.param("NaN", id="NaN as a string"),
        pytest.param(True, id="boolean true"),
        pytest.param(False, id="boolean false"),
    ],
)
@pytest.mark.parametrize("field", ["altitude", "velocity"])
def test_rejects_non_number_types_for_numeric_fields(client, valid_entry, field, value):
    response = client.post("/telemetry", json={**valid_entry, field: value})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


@pytest.mark.parametrize("field", ["altitude", "velocity"])
def test_accepts_whole_numbers_for_numeric_fields(client, valid_entry, field):
    response = client.post("/telemetry", json={**valid_entry, field: 550})

    assert response.status_code == 201
    assert response.json()[field] == 550


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param({"id": 99}, id="id (always assigned by the server)"),
        pytest.param({"battery": 80}, id="field the API doesn't have"),
        pytest.param({"Status": "critical"}, id="wrong capitalization of a real field"),
    ],
)
def test_rejects_unknown_fields(client, valid_entry, extra):
    response = client.post("/telemetry", json={**valid_entry, **extra})

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error["type"] == "extra_forbidden"
    assert error["loc"] == ["body", *extra]
    assert client.get("/telemetry").json()["items"] == []
