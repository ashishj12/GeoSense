"""Boundary tests for provider selection and physical units."""

from unittest.mock import Mock

import numpy as np
import pytest

from geosense import service
from geosense.observations import InsufficientScenes
from geosense.provider import LS, S2, Missing, Provider


def test_landsat_replaces_both_periods_only_when_optical_support_is_sparse(monkeypatch):
    retrieve = Mock(side_effect=[InsufficientScenes("cloud cover"), ("grid", "pair")])
    monkeypatch.setattr(service, "observations", retrieve)
    result = service.fetch_pair(None, {}, {}, ["water"], S2)
    assert result == (LS, "grid", "pair", "cloud cover")
    assert [call.args[-1] for call in retrieve.call_args_list] == [S2, LS]


def test_unavailable_provider_does_not_retry_another_sensor(monkeypatch):
    retrieve = Mock(side_effect=Missing("Offline mode enabled"))
    monkeypatch.setattr(service, "observations", retrieve)
    with pytest.raises(Missing, match="Offline"):
        service.fetch_pair(None, {}, {}, ["water"], S2)
    retrieve.assert_called_once()


@pytest.fixture
def provider():
    point = {"type": "Point", "coordinates": [10, 45]}
    return Provider({"location": point, "geometry": point})


def test_antecedent_rain_uses_seven_days_before_capture(provider, monkeypatch):
    def get(url, params):
        assert (params["latitude"], params["longitude"]) == (45, 10)
        assert (params["start_date"], params["end_date"]) == ("2024-02-23", "2024-02-29")
        return {
            "latitude": 45,
            "longitude": 10,
            "daily": {
                "time": [f"2024-02-{day}" for day in range(23, 30)],
                "precipitation_sum": [1] * 7,
            },
            "daily_units": {"precipitation_sum": "mm"},
        }

    monkeypatch.setattr(provider, "get", get)
    assert provider.rainfall("2024-03-01")["mm"] == 7


@pytest.mark.parametrize(
    ("collection", "assets"),
    [(S2, ["B03", "B11", "SCL"]), (LS, ["green", "swir16", "qa_pixel", "qa_radsat"])],
)
def test_water_band_mapping_and_quality_mask(provider, monkeypatch, collection, assets):
    item = {
        "collection": collection,
        "id": "test",
        "properties": {"datetime": "2020-01-01T00:00:00Z"},
        "assets": {name: {"href": name} for name in assets},
    }

    def read(name, source, grid, nearest):
        assert source == collection
        if nearest:
            return np.array([4, 9]) if name == "SCL" else np.array([0, 1])
        return np.array([10000, 10000])

    monkeypatch.setattr(provider, "band", read)
    layers, source = provider.scene(item, "before", None, ["green", "swir1"])
    assert set(layers) == {"green", "swir1"}
    assert source["bands"] == assets
    for values in layers.values():
        assert values[0] == pytest.approx(1 if collection == S2 else 0.075)
        assert np.isnan(values[1])
