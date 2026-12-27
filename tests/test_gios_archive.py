import pandas as pd

from src.gios_archive import load_gios_hourly


def test_decimal_comma_is_converted(tmp_path):
    path = tmp_path / "2016_PM10_1g.xlsx"
    rows = [
        ["Kod stacji", "MpKrakBujaka"],
        ["Wskaźnik", "PM10"],
        [pd.Timestamp("2016-01-01 01:00"), "66,1195"],
    ]
    pd.DataFrame(rows).to_excel(path, header=False, index=False)

    df = load_gios_hourly(path)

    assert len(df) == 1
    assert df["value"].iloc[0] == 66.1195