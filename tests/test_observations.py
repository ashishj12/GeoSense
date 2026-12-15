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


def test_mosaic_retains_clearer_pixels_and_records_only_contributors():
    from types import SimpleNamespace

    from geosense.observations import mosaic

    grid = SimpleNamespace(mask=np.array([True, True, True]))
    provider = Mock()
    provider.scene.side_effect = [
        ({"red": np.array([0.1, np.nan, np.nan])}, {"id": "clear"}),
        ({"red": np.array([0.8, np.nan, np.nan])}, {"id": "redundant"}),
        ({"red": np.array([0.9, 0.3, 0.4])}, {"id": "fill"}),
    ]
    layers, sources = mosaic(provider, [{}, {}, {}], "before", grid, ["red"])
    np.testing.assert_allclose(layers["red"], [0.1, 0.3, 0.4])
    assert sources == [{"id": "clear"}, {"id": "fill"}]


def test_saturated_and_missing_pixels():
    from geosense.provider import quality

    assert quality(
        {
            "qa_pixel": np.array([0, 0, np.nan, 0, 8, 16, 32]),
            "qa_radsat": np.array([0, 1, 0, np.nan, 0, 0, 0]),
        },
        LS,
    ).tolist() == [True, False, False, False, False, False, False]


def test_zone_counts_only_dates_that_cover_the_zone():
    from types import SimpleNamespace

    from geosense.analysis import measure

    mask = np.array([[True, True], [True, True]])
    grid = SimpleNamespace(mask=mask, ha=0.04)

    def scene(day, green):
        return {"green": np.array(green), "swir1": np.full((2, 2), 0.2)}, [
            {"role": "before", "capture_date": day, "evidence_id": day}
        ]

    first = scene("2019-07-10", [[np.nan, 0.6], [0.6, 0.6]])
    second = scene("2019-07-12", [[0.6, 0.6], [0.6, 0.6]])
    zone = np.array([[True, False], [False, False]])
    row, *_ = measure("water", [[first, second], [second]], grid, zone)
    assert row["scene_count"] == [1, 1]
    assert row["dates"][0] == ["2019-07-12"]
    assert row["before"] == pytest.approx(0.04)


def test_unknown_indicator_is_not_chlorophyll():
    from geosense.analysis import classify

    with pytest.raises(ValueError, match="Unsupported"):
        classify("ozone", {})


def test_radar_excludes_invalid_terrain_and_occurrence():
    from geosense.analysis import classify
    from geosense.observations import radar

    dem = np.ones((5, 5))
    dem[2, 2] = np.nan
    occurrence = np.zeros_like(dem)
    occurrence[0, :] = [-1, 0, 89, 90, 255]
    mask = classify("flood", radar(np.full_like(dem, 0.01), occurrence, dem, 30))
    np.testing.assert_allclose(mask[0], [np.nan, 1, 1, 0, np.nan])
    assert np.isnan(mask[2, 2])


def test_change_on_common_footprint_and_zero_baseline():
    from types import SimpleNamespace

    from geosense.analysis import measure

    grid = SimpleNamespace(mask=np.ones((2, 2), bool), ha=0.09)

    def period(green):
        return [({"green": np.array(green), "swir1": np.full((2, 2), 0.2)}, [])]

    before = period([[0.4, 0.1], [0.1, 0.1]])
    after = period([[0.4, 0.5], [np.nan, 0.9]])
    row, *_ = measure("water", [before, after], grid)
    assert row["coverage"] == 0.75
    assert row["before"] == pytest.approx(0.09)
    assert row["after"] == pytest.approx(0.27)
    assert row["percent_change"] == pytest.approx(200)
    assert row["difference"] == pytest.approx(0.18)


def test_alternate_terrain_rejects_foreign_assets(provider, monkeypatch):
    from geosense.provider import DEM

    monkeypatch.setenv("OFFLINE", "0")
    item = {
        "collection": DEM,
        "id": "Copernicus_DSM_COG_10_N47_00_E008_00_DEM",
        "assets": {"data": {"href": "https://example.org/data.tif"}},
    }
    with pytest.raises(Missing, match="terrain bucket"):
        provider.terrain_tile(item, None)


def test_shared_terrain_falls_back_on_failure(provider, monkeypatch):
    from types import SimpleNamespace

    from geosense import observations

    grid = SimpleNamespace(crs=32632, transform=(0, 1), shape=(2, 2))
    fetch = Mock(side_effect=[Missing("offline"), [{}]])
    mosaic = Mock(return_value=({"data": np.ones(grid.shape)}, []))
    monkeypatch.setattr(provider, "search", fetch)
    monkeypatch.setattr(observations, "mosaic", mosaic)
    assert observations.terrain(provider, grid) is observations.terrain(provider, grid)
    assert fetch.call_count == 2
    assert mosaic.call_count == 1


def test_observed_signal_uses_common_stretch(tmp_path):
    from PIL import Image

    from geosense.artifacts import write
    from geosense.geometry import resolve
    from geosense.provider import Grid

    grid = Grid(resolve({"question": "Water?", "location": [40, 10]}, None), 20)
    before = np.where(grid.mask, 0, np.nan)
    after = np.where(grid.mask, 1, np.nan)
    row = {"unit": "ha"}
    files = write(
        tmp_path,
        grid,
        "water",
        row,
        before,
        after,
        signal=("green", 0, 0.3, [before, after * 0.15]),
    )
    for key, expected in (("signal_before", 0), ("signal_after", 127)):
        with Image.open(tmp_path / files[key]) as image:
            pixels = np.asarray(image)
            assert (pixels[grid.mask, 0] == expected).all()
            assert (pixels[~grid.mask, 3] == 0).all()


def test_fourth_seasonal_pair_is_usable(monkeypatch):
    from geosense import observations as obs
    from geosense.geometry import resolve
    from geosense.planning import period
    from geosense.provider import Provider

    site = resolve({"location": [46, 8], "question": "Water?"}, None)
    provider = Provider(site)
    periods = {"before": period(2019), "after": period(2022)}

    def search(collection, window):
        if window["start"][5:7] != "05":
            return []
        return [{"properties": {"datetime": window["start"]}}]

    monkeypatch.setattr(provider, "search", search)
    monkeypatch.setattr(obs, "mosaic", lambda *args: ({"green": np.ones((1, 1))}, []))
    _, pair = obs.observations(provider, site, periods, ["water"], obs.S2)
    assert all(pair)


@pytest.mark.parametrize(
    "text,kind,indicator",
    [
        ("Inondation en 2018 et 2021", "change", "flood"),
        ("Wurde das Wehr entfernt?", "river_barrier_removal", "water"),
        ("Cambios en la presa desde 2020", "river_barrier_removal", "flood"),
    ],
)
def test_multilingual_intent(text, kind, indicator):
    from geosense.planning import plan

    result = plan({"question": text}, {})
    assert result.kind == kind and indicator in result.indicators
