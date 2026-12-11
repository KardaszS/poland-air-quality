"""Daily job: load the last days of PM10 measurements from the GIOŚ API."""

from src.load import load_api

DAYS_BACK = 3

if __name__ == "__main__":
    n = load_api({"dayNumber": DAYS_BACK})
    print(f"Loaded {n} rows from the GIOŚ API")
