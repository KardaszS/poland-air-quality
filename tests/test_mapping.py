import pytest

from src.mapping import haversine


def test_haversine_krakow_warszawa():
    distance = haversine(50.0647, 19.9450, 52.2297, 21.0122)
    assert distance == pytest.approx(252, abs=1)


def test_haversine_same_point_is_zero():
    assert haversine(53.13, 23.16, 53.13, 23.16) == 0