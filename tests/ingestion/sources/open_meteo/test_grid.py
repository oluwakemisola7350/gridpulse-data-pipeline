
# =========================
# Required library imports
# =========================

import pytest
import pandas as pd


# =========================
# Internal module imports
# =========================

import gridpulse_data_pipeline.ingestion.sources.open_meteo.grid as grid_module


# =========================
# Test successful grid loading
# =========================

def test_load_weather_grid():
    """Verify that load_weather_grid() successfully loads the Germany weather grid and returns a pandas DataFrame."""

    grid_df = grid_module.load_weather_grid()

    assert isinstance(grid_df, pd.DataFrame)


# =========================
# Test required grid columns
# =========================

def test_required_grid_columns():
    """Verify that the weather grid contains all required columns."""

    grid_df = grid_module.load_weather_grid()

    assert isinstance(grid_df, pd.DataFrame)

    columns = set(["grid_id", "latitude", "longitude"])
    grid_df_columns = set(grid_df.columns)

    assert columns <= grid_df_columns


# =========================
# Test missing grid values
# =========================

def test_weather_grid_has_no_missing_values():
    """Verify that the weather grid contains no missing values."""

    grid_df = grid_module.load_weather_grid()

    assert isinstance(grid_df, pd.DataFrame)

    missing_values = grid_df.isna().any().any()

    assert not missing_values


# =========================
# Test duplicate grid IDs
# =========================

def test_weather_grid_has_no_duplicate_grid_ids():
    """Verify that the weather grid contains unique grid IDs."""

    grid_df = grid_module.load_weather_grid()

    assert isinstance(grid_df, pd.DataFrame)

    duplicate_id = grid_df["grid_id"].duplicated().any()

    assert not duplicate_id


# =========================
# Test valid grid coordinates
# =========================

def test_weather_grid_has_valid_coordinates():
    """Verify that all weather grid coordinates fall within valid geographic ranges."""

    grid_df = grid_module.load_weather_grid()

    assert isinstance(grid_df, pd.DataFrame)

    latitude_column = grid_df["latitude"].between(-90, 90).all()
    longitude_column = grid_df["longitude"].between(-180, 180).all()

    assert latitude_column, "Some latitude values are outside [-90, 90]"
    assert longitude_column, "Some longitude values are outside [-180, 180]"


# =========================
# Test duplicate ID rejection
# =========================

def test_load_weather_grid_rejects_duplicate_grid_ids(monkeypatch):
    """Verify that load_weather_grid() raises ValueError when duplicate grid IDs are present."""

    # Create a test DataFrame containing duplicate grid IDs.
    invalid_grid_df = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            "DE_GRID_00001"
        ],
        "latitude": [50.0, 51.0, 52.0],
        "longitude": [8.0, 9.0, 10.0]
    })

    # Temporarily replace pandas read_csv() with a function returning our test DataFrame.
    monkeypatch.setattr(
        grid_module.pd,
        "read_csv",
        lambda *args, **kwargs: invalid_grid_df
    )

    # Verify that load_weather_grid() rejects duplicate grid IDs.
    with pytest.raises(ValueError):
        grid_module.load_weather_grid()


# =========================
# Test missing value rejection
# =========================

def test_load_weather_grid_rejects_missing_values(monkeypatch):
    """Verify that load_weather_grid() raises ValueError when the weather grid contains missing values."""

    # Create a test DataFrame containing null values.
    missing_grid_df = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            None
        ],
        "latitude": [50.0, 51.0, 52.0],
        "longitude": [8.0, 9.0, None]
    })

    # Temporarily replace pandas read_csv() with a function returning our test DataFrame.
    monkeypatch.setattr(
        grid_module.pd,
        "read_csv",
        lambda *args, **kwargs: missing_grid_df
    )

    # Verify that load_weather_grid() rejects missing values.
    with pytest.raises(ValueError):
        grid_module.load_weather_grid()


# =========================
# Test invalid latitude rejection
# =========================

def test_load_weather_grid_rejects_invalid_latitude_coordinates(monkeypatch):
    """Verify that load_weather_grid() raises ValueError when latitude falls outside the valid geographic range."""

    # Create a test DataFrame containing invalid latitude coordinates.
    invalid_latitude = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            "DE_GRID_00003"
        ],
        "latitude": [50.0, 52.0, 98.0],
        "longitude": [8.0, 9.0, 6.0]
    })

    # Temporarily replace pandas read_csv() with a function returning our test DataFrame.
    monkeypatch.setattr(
        grid_module.pd,
        "read_csv",
        lambda *args, **kwargs: invalid_latitude
    )

    # Verify that load_weather_grid() rejects invalid latitude coordinates.
    with pytest.raises(ValueError):
        grid_module.load_weather_grid()


# =========================
# Test invalid longitude rejection
# =========================

def test_load_weather_grid_rejects_invalid_longitude_coordinates(monkeypatch):
    """Verify that load_weather_grid() raises ValueError when longitude falls outside the valid geographic range."""

    # Create a test DataFrame containing invalid longitude coordinates.
    invalid_longitude = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            "DE_GRID_00003"
        ],
        "latitude": [50.0, 60.0, 70.0],
        "longitude": [20.0, -30.0, -200.0]
    })

    # Temporarily replace pandas read_csv() with a function returning our test DataFrame.
    monkeypatch.setattr(
        grid_module.pd,
        "read_csv",
        lambda *args, **kwargs: invalid_longitude
    )

    # Verify that load_weather_grid() rejects invalid longitude coordinates.
    with pytest.raises(ValueError):
        grid_module.load_weather_grid()


# =========================
# Test missing column rejection
# =========================

def test_load_weather_grid_rejects_missing_required_columns(monkeypatch):
    """Verify that load_weather_grid() raises ValueError when a required column is absent."""

    # Create a test DataFrame containing a missing longitude column.
    missing_column = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            "DE_GRID_00003"
        ],
        "latitude": [50.0, 60.0, 70.0]
    })

    # Temporarily replace pandas read_csv() with a function returning our test DataFrame.
    monkeypatch.setattr(
        grid_module.pd,
        "read_csv",
        lambda *args, **kwargs: missing_column
    )

    # Verify that load_weather_grid() rejects the missing required column.
    with pytest.raises(ValueError):
        grid_module.load_weather_grid()


# =========================
# Test empty DataFrame rejection
# =========================

def test_load_weather_grid_rejects_empty_dataframe(monkeypatch):
    """Verify that load_weather_grid() raises ValueError when the CSV contains column headers but zero records."""

    # Create an empty test DataFrame containing the expected columns.
    missing_rows = pd.DataFrame({
        "grid_id": [],
        "latitude": [],
        "longitude": []
    })

    # Temporarily replace pandas read_csv() with a function returning our test DataFrame.
    monkeypatch.setattr(
        grid_module.pd,
        "read_csv",
        lambda *args, **kwargs: missing_rows
    )

    # Verify that load_weather_grid() rejects the empty DataFrame.
    with pytest.raises(ValueError):
        grid_module.load_weather_grid()
