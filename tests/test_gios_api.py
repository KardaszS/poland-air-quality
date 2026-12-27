from src import gios_api

KEY = "Lista archiwalnych wyników pomiarów"


def test_fetch_sensor_collects_all_pages(monkeypatch):
    pages = [
        {KEY: [{"Wartość": 10}, {"Wartość": 20}], "totalPages": 2},
        {KEY: [{"Wartość": 30}], "totalPages": 2},
    ]
    monkeypatch.setattr(gios_api, "get_json", lambda url, params: pages[params["page"]])
    monkeypatch.setattr(gios_api, "PAUSE", 0)

    rows = gios_api.fetch_sensor(2770, {"dayNumber": 3})

    assert [row["Wartość"] for row in rows] == [10, 20, 30]


def test_fetch_sensor_stops_on_empty_response(monkeypatch):
    monkeypatch.setattr(
        gios_api, "get_json", lambda url, params: {KEY: [], "totalPages": 0}
    )

    assert gios_api.fetch_sensor(2771, {"dayNumber": 3}) == []