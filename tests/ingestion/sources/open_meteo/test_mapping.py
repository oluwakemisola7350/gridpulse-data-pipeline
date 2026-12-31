
# =========================
# Required library imports
# =========================

import numpy as np
import pandas as pd
import pytest


# =========================
# Internal module imports
# =========================

import gridpulse_data_pipeline.ingestion.sources.open_meteo.mapping as mapping_module


# =========================
# Build synthetic grid batch
# =========================

def create_valid_grid_batch():
    """Create a synthetic GridPulse batch containing two locations."""

    return pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
        ],
        "latitude": [50.0, 51.0],
        "longitude": [8.0, 9.0],
    })


# =========================
# Build synthetic API response
# =========================

def create_valid_weather_response():
    """Create synthetic Open-Meteo responses for two locations."""

    return [
        {
            "latitude": 50.01,
            "longitude": 8.01,
        },
        {
            "latitude": 51.01,
            "longitude": 9.01,
        },
    ]


# =================================
# Build synthetic location mapping
# =================================

def create_valid_location_mapping():
    """Create a synthetic location mapping DataFrame for distance tests."""

    return pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
        ],
        "requested_latitude": [50.0, 51.0],
        "api_returned_latitude": [50.01, 51.01],
        "requested_longitude": [8.0, 9.0],
        "api_returned_longitude": [8.01, 9.01],
    })


# ===================================
# Test successful location mapping
# ===================================

def test_create_location_mapping():
    """Verify that requested grid locations are correctly mapped to API coordinates."""

    # Create the synthetic grid batch and API response.
    batch = create_valid_grid_batch()
    weather_data = create_valid_weather_response()

    # Create the location mapping DataFrame.
    mapping_df = mapping_module.create_location_mapping(
        batch,
        weather_data,
    )

    # Verify that the result is a pandas DataFrame.
    assert isinstance(mapping_df, pd.DataFrame)

    # Verify that every requested location has been mapped.
    assert len(mapping_df) == len(batch)

    # Verify that the original grid IDs are preserved.
    assert mapping_df["grid_id"].tolist() == batch["grid_id"].tolist()

    # Verify the requested coordinates.
    assert mapping_df["requested_latitude"].tolist() == [50.0, 51.0]
    assert mapping_df["requested_longitude"].tolist() == [8.0, 9.0]

    # Verify the coordinates returned by Open-Meteo.
    assert mapping_df["api_returned_latitude"].tolist() == [50.01, 51.01]
    assert mapping_df["api_returned_longitude"].tolist() == [8.01, 9.01]


# =========================================
# Test API response count mismatch
# =========================================

def test_create_location_mapping_rejects_response_count_mismatch():
    """Verify that mapping rejects different grid and API response counts."""

    # Create a batch containing two locations.
    batch = create_valid_grid_batch()

    # Create an API response containing only one location.
    weather_data = create_valid_weather_response()[:1]

    # Verify that mapping rejects the mismatch.
    with pytest.raises(ValueError):
        mapping_module.create_location_mapping(batch, weather_data)


# =========================
# Test duplicate grid IDs
# =========================

def test_create_location_mapping_rejects_duplicate_grid_ids():
    """Verify that mapping rejects duplicate GridPulse location IDs."""

    # Create a batch containing duplicate grid IDs.
    batch = create_valid_grid_batch()

    batch.loc[1, "grid_id"] = "DE_GRID_00001"

    # Create a matching number of API responses.
    weather_data = create_valid_weather_response()

    # Verify that mapping rejects duplicate IDs.
    with pytest.raises(ValueError):
        mapping_module.create_location_mapping(batch, weather_data)


# =============================
# Test missing API coordinates
# =============================

def test_create_location_mapping_rejects_missing_api_coordinates():
    """Verify that mapping rejects missing coordinates returned by Open-Meteo."""

    # Create a valid grid batch.
    batch = create_valid_grid_batch()

    # Create an API response containing a missing latitude.
    weather_data = create_valid_weather_response()

    weather_data[0]["latitude"] = None

    # Verify that mapping rejects missing coordinate values.
    with pytest.raises(ValueError):
        mapping_module.create_location_mapping(batch, weather_data)


# ===============================
# Test zero-distance calculation
# ===============================

def test_calculate_location_distances_returns_zero_for_identical_coordinates():
    """Verify that identical requested and returned coordinates produce zero distance."""

    # Create a mapping where requested and returned coordinates are identical.
    mapping_df = pd.DataFrame({
        "grid_id": ["DE_GRID_00001"],
        "requested_latitude": [50.0],
        "api_returned_latitude": [50.0],
        "requested_longitude": [8.0],
        "api_returned_longitude": [8.0],
    })

    # Calculate the distance between the coordinates.
    result_df = mapping_module.calculate_location_distances(mapping_df)

    # Verify that the calculated distance is effectively zero.
    assert result_df["distance_km"].iloc[0] == pytest.approx(0.0, abs=1e-9)


# =========================================
# Test positive distance calculation
# =========================================

def test_calculate_location_distances_returns_positive_distance():
    """Verify that different geographic coordinates produce a positive distance."""

    # Create a mapping containing different requested and returned coordinates.
    mapping_df = create_valid_location_mapping()

    # Calculate the geographic distances.
    result_df = mapping_module.calculate_location_distances(mapping_df)

    # Verify that all calculated distances are positive.
    assert (result_df["distance_km"] > 0).all()


# =========================================
# Test distance calculation output
# =========================================

def test_calculate_location_distances_returns_valid_distances():
    """Verify that calculated distances are finite and non-negative."""

    # Create a valid location mapping.
    mapping_df = create_valid_location_mapping()

    # Calculate the geographic distances.
    result_df = mapping_module.calculate_location_distances(mapping_df)

    # Verify that the result is a DataFrame.
    assert isinstance(result_df, pd.DataFrame)

    # Verify that the number of locations remains unchanged.
    assert len(result_df) == len(mapping_df)

    # Verify that the distance column exists.
    assert "distance_km" in result_df.columns

    # Verify that every distance is a finite numeric value.
    assert np.isfinite(result_df["distance_km"]).all()

    # Verify that no calculated distance is negative.
    assert (result_df["distance_km"] >= 0).all()


# =========================================
# Test preservation of grid identity
# =========================================

def test_calculate_location_distances_preserves_grid_ids():
    """Verify that distance calculations preserve the original grid IDs."""

    # Create a valid location mapping.
    mapping_df = create_valid_location_mapping()

    # Calculate the geographic distances.
    result_df = mapping_module.calculate_location_distances(mapping_df)

    # Verify that grid IDs remain unchanged.
    assert result_df["grid_id"].tolist() == mapping_df["grid_id"].tolist()


# =========================================
# Test missing coordinate rejection
# =========================================

def test_calculate_location_distances_rejects_missing_coordinates():
    """Verify that distance calculations reject missing coordinate values."""

    # Create a valid location mapping.
    mapping_df = create_valid_location_mapping()

    # Introduce a missing requested latitude.
    mapping_df.loc[0, "requested_latitude"] = np.nan

    # Verify that distance calculation rejects the missing coordinate.
    with pytest.raises(ValueError):
        mapping_module.calculate_location_distances(mapping_df)

def test_calculate_location_distances_returns_expected_distance():
    """Verify that calculate_location_distances() produces the expected geographic distance between two coordinates."""

    # Create a valid location mapping.
    mapping_df = create_valid_location_mapping()

    result_df = mapping_module.calculate_location_distances(mapping_df)

    # Verify that the calculated distance matches the expected geographic distance.
    assert result_df["distance_km"].iloc[0] == pytest.approx(1.322, abs=0.01)