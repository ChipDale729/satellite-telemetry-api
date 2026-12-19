"""GET and DELETE /telemetry/{id}"""

import pytest

BAD_IDS = ["abc", "1.5", "0", "-1", str(2**63)]


def test_get_returns_the_entry(client, add):
    entry = add(satelliteId="SAT-7", status="warning")

    response = client.get(f"/telemetry/{entry['id']}")

    assert response.status_code == 200
    assert response.json() == entry


def test_get_returns_404_for_unknown_id(client):
    response = client.get("/telemetry/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Telemetry 999 not found"}


@pytest.mark.parametrize("bad_id", BAD_IDS)
def test_get_rejects_invalid_id(client, bad_id):
    response = client.get(f"/telemetry/{bad_id}")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "telemetry_id"]


def test_delete_removes_the_entry(client, add):
    entry = add()

    response = client.delete(f"/telemetry/{entry['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/telemetry/{entry['id']}").status_code == 404


def test_delete_leaves_other_entries_alone(client, add):
    keep = add(satelliteId="SAT-1")
    remove = add(satelliteId="SAT-2")

    client.delete(f"/telemetry/{remove['id']}")

    assert client.get("/telemetry").json() == {"items": [keep], "total": 1}


def test_delete_returns_404_for_unknown_id(client):
    response = client.delete("/telemetry/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Telemetry 999 not found"}


def test_deleting_twice_returns_404_the_second_time(client, add):
    entry = add()

    assert client.delete(f"/telemetry/{entry['id']}").status_code == 204
    assert client.delete(f"/telemetry/{entry['id']}").status_code == 404


@pytest.mark.parametrize("bad_id", BAD_IDS)
def test_delete_rejects_invalid_id(client, bad_id):
    response = client.delete(f"/telemetry/{bad_id}")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "telemetry_id"]


def test_deleted_ids_are_not_reused(client, add):
    entry = add()
    client.delete(f"/telemetry/{entry['id']}")

    assert add()["id"] != entry["id"]
