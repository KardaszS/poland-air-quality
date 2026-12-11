import time

import pandas as pd
import requests
from src.db import engine

API_URL = "https://api.gios.gov.pl/pjp-api/v1/rest"
PAGE_SIZE = 500
PAUSE = 0.5


def get_json(url: str, params: dict | None = None, retries: int = 3) -> dict:
    """GET a JSON response from the GIOŚ API, retrying on timeouts and server errors."""
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except (
            requests.Timeout,
            requests.ConnectionError,
            requests.HTTPError,
        ) as error:
            if attempt == retries:
                raise
            print(f"Attempt {attempt} failed ({error}), retrying...")
            time.sleep(5 * attempt)


def fetch_sensor(sensor_id: int, period: dict) -> list[dict]:
    """Fetch all measurements of one sensor for the given period, page by page.
    period: {"dayNumber": n} or {"dateFrom": "YYYY-MM-DD HH:MM", "dateTo": "YYYY-MM-DD HH:MM"}."""
    url = f"{API_URL}/archivalData/getDataBySensor/{sensor_id}"

    results = []
    page = 0

    while True:
        data = get_json(
            url, params={**period, "page": page, "size": PAGE_SIZE, "sort": "Data"}
        )
        results.extend(data["Lista archiwalnych wyników pomiarów"])
        total_pages = data["totalPages"]
        page += 1
        if page >= total_pages:
            break
        time.sleep(PAUSE)

    return results


def fetch_all(period: dict) -> pd.DataFrame:
    """Fetch measurements of all sensors in the sensor table for the given period."""
    sensors = pd.read_sql(
        "SELECT sensor_id, station_code, pollutant FROM sensor", con=engine
    )

    frames = []

    for _, row in sensors.iterrows():
        fetched = fetch_sensor(row["sensor_id"], period)
        data = pd.DataFrame(fetched)

        if data.empty:
            continue

        expected = f"{row['station_code']}-{row['pollutant']}-1g"
        if (data["Kod stanowiska"] != expected).any():
            print(
                f"Sensor {row['sensor_id']}: unexpected measurement point code (expected {expected}), skipped"
            )
            continue

        data = data.assign(
            station_code=row["station_code"],
            pollutant=row["pollutant"],
        )
        frames.append(data)

    if not frames:
        return pd.DataFrame(columns=["station_code", "pollutant", "ts", "value"])

    measurements = pd.concat(frames, ignore_index=True)

    measurements = measurements.rename(columns={"Data": "ts", "Wartość": "value"})
    measurements["ts"] = pd.to_datetime(measurements["ts"], format="%Y-%m-%d %H:%M:%S")
    measurements["value"] = pd.to_numeric(measurements["value"], errors="coerce")

    measurements = measurements.dropna(subset=["value"])
    measurements = measurements[measurements["value"] >= 0]

    n_before = len(measurements)
    measurements = measurements.drop_duplicates(
        subset=["station_code", "pollutant", "ts"], keep="last"
    )
    if len(measurements) < n_before:
        print(f"Dropped {n_before - len(measurements)} duplicate rows")

    return measurements[["station_code", "pollutant", "ts", "value"]]


if __name__ == "__main__":
    df = fetch_all({"dayNumber": 3})
    print(df.shape)
    print(df.groupby("station_code").size())
