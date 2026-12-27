import pandas as pd

from src.imgw import apply_status


def test_apply_status():
    df = pd.DataFrame({"precip": [5.0, 7.0, None], "status": [None, 8, 9]})

    result = apply_status(df, {"precip": "status"})

    assert result["precip"][0] == 5.0
    assert pd.isna(result["precip"][1])
    assert result["precip"][2] == 0