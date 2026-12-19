"""GET /telemetry"""

import pytest


def ids(response):
    return [entry["id"] for entry in response.json()["items"]]


def test_returns_empty_list_when_there_is_no_data(client):
    response = client.get("/telemetry")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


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

    response = client.get("/telemetry", params={"satelliteId": "SAT-1"})

    assert response.json() == {"items": [], "total": 0}


def test_satellite_id_filter_ignores_case(client, add):
    upper = add(satelliteId="SAT-1")
    lower = add(satelliteId="sat-1")

    response = client.get("/telemetry", params={"satelliteId": "Sat-1"})

    assert ids(response) == [lower["id"], upper["id"]]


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
    assert response.json() == {"items": [], "total": 0}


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


def test_returns_every_entry_when_no_limit_is_given(client, add):
    for _ in range(25):
        add()

    response = client.get("/telemetry")

    assert len(response.json()["items"]) == 25
    assert response.json()["total"] == 25


def test_limit_and_offset_select_a_page(client, add):
    created = [add(timestamp=f"2026-12-16T10:0{minute}:00Z") for minute in range(5)]
    newest_first = [entry["id"] for entry in reversed(created)]

    response = client.get("/telemetry", params={"limit": 2, "offset": 2})

    assert ids(response) == newest_first[2:4]
    assert response.json()["total"] == 5


def test_offset_past_the_end_returns_no_items_but_the_total(client, add):
    add()

    response = client.get("/telemetry", params={"offset": 10})

    assert response.json() == {"items": [], "total": 1}


def test_total_counts_only_matching_entries(client, add):
    add(status="critical")
    add(status="critical")
    add(status="healthy")

    response = client.get("/telemetry", params={"status": "critical", "limit": 1})

    assert len(response.json()["items"]) == 1
    assert response.json()["total"] == 2


@pytest.mark.parametrize("field", ["altitude", "velocity"])
def test_sorts_by_a_number_field(client, add, field):
    middle = add(**{field: 2.0})
    low = add(**{field: 1.0})
    high = add(**{field: 3.0})

    ascending = client.get("/telemetry", params={"sortBy": field, "order": "asc"})
    descending = client.get("/telemetry", params={"sortBy": field, "order": "desc"})

    assert ids(ascending) == [low["id"], middle["id"], high["id"]]
    assert ids(descending) == [high["id"], middle["id"], low["id"]]


def test_sorts_by_timestamp_oldest_first(client, add):
    newer = add(timestamp="2026-12-16T11:00:00Z")
    older = add(timestamp="2026-12-16T10:00:00Z")

    response = client.get("/telemetry", params={"sortBy": "timestamp", "order": "asc"})

    assert ids(response) == [older["id"], newer["id"]]


def test_ties_keep_the_same_order_across_pages(client, add):
    same = [add(altitude=500.0) for _ in range(4)]
    params = {"sortBy": "altitude", "order": "asc", "limit": 2}

    first = client.get("/telemetry", params={**params, "offset": 0})
    second = client.get("/telemetry", params={**params, "offset": 2})

    assert ids(first) + ids(second) == [entry["id"] for entry in same]


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"limit": 0}, id="limit zero"),
        pytest.param({"limit": 101}, id="limit over 100"),
        pytest.param({"offset": -1}, id="negative offset"),
        pytest.param({"offset": 2**63}, id="offset too big for sqlite"),
        pytest.param({"sortBy": "status"}, id="unsortable field"),
        pytest.param({"order": "up"}, id="unknown order"),
    ],
)
def test_rejects_bad_paging_and_sorting_params(client, params):
    response = client.get("/telemetry", params=params)

    assert response.status_code == 422
