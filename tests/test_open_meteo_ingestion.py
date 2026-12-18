import pytest
import pandas as pd
from gridpulse_data_pipeline.ingestion.sources import open_meteo_ingestion as pm

def test_load_weather_grid():
    """Verify that load_weather_grid() successfully loads the Germany weather grid and returns a pandas DataFrame."""
    grid_df = pm.load_weather_grid()
    assert isinstance(grid_df, pd.DataFrame)

def test_required_grid_columns():
    """Verify that the weather grid contains all required columns."""
    grid_df = pm.load_weather_grid()
    assert isinstance(grid_df, pd.DataFrame)

    columns = set(["grid_id", "latitude", "longitude"])
    grid_df_columns = set(grid_df.columns)
    assert columns <= grid_df_columns 

def test_weather_grid_has_no_missing_values():
    """Verify that the weather grid contains no missing values"""
    grid_df = pm.load_weather_grid()
    assert isinstance(grid_df, pd.DataFrame)

    missing_values = grid_df.isna().any().any()
    assert not missing_values

def test_weather_grid_has_no_duplicate_grid_ids():
    """Verify that the weather grid contains unique grid IDs"""
    grid_df = pm.load_weather_grid()
    assert isinstance(grid_df, pd.DataFrame)

    duplicate_id = grid_df["grid_id"].duplicated().any()
    assert not duplicate_id

def test_weather_grid_has_valid_coordinates():
    """Verify that all weather grid coordinates fall within valid geographic ranges"""
    grid_df = pm.load_weather_grid()
    assert isinstance(grid_df, pd.DataFrame)

    latitude_column = grid_df["latitude"].between(-90, 90).all()
    longitude_column = grid_df["longitude"].between(-180, 180).all()
    assert latitude_column, "Some latitude values are outside [-90, 90]"
    assert longitude_column, "Some longitude values are outside [-180, 180]"

def test_load_weather_grid_rejects_duplicate_grid_ids(monkeypatch):
    """Verify that load_weather_grid() raises ValueError 
    when duplicate grid IDs are present: Using monkeypatch"""
    # Create a test DataFrame containing duplicate grid IDs
    invalid_grid_df = pd.DataFrame({
        "grid_id" :[
            "DE_GRID_00001",
            "DE_GRID_00002",
            "DE_GRID_00001"
        ],
        "latitude": [50.0, 51.0, 52.0],
        "longitude": [8.0, 9.0, 10.0]
    })
    # Temporarily replace pandas read_csv() with a function that returns our test DataFrame
    monkeypatch.setattr(pm.pd, "read_csv", lambda *args, **kwargs: invalid_grid_df)

    # Verify that load_weather_grid() rejects the duplicate grid IDs
    with pytest.raises(ValueError):
        pm.load_weather_grid()

def test_load_weather_grid_rejects_missing_values(monkeypatch):
    """Verify that load_weather_grid() raises ValueError 
    when the weather grid contains missing values"""

    # Create a test DataFrame containing null values
    missing_grid_df = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            None
        ],
        "latitude": [50.0, 51.0, 52.0],
        "longitude": [8.0, 9.0, None]
    })
    # Temporarily replace pandas read_csv() with a function that returns our test DataFrame
    monkeypatch.setattr(pm.pd, "read_csv", lambda *args, **kwargs: missing_grid_df)

    # Verify that load_weather_grid() rejects null values
    with pytest.raises(ValueError):
        pm.load_weather_grid()

def test_load_weather_grid_rejects_invalid_latitude_coordinates(monkeypatch):
    """Verify that load_weather_grid() raises ValueError 
    when a latitude falls outside the valid geographic range"""

    # Create a test DataFrame containing invalid latitude coordinates
    invalid_latitude = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            "DE_GRID_00003"
        ],
        "latitude": [50.0, 52.0, 98.0],
        "longitude": [8.0, 9.0, 6.0]
    })
    # Temporarily replace pandas read_csv() with a function that returns our test DataFrame
    monkeypatch.setattr(pm.pd, "read_csv", lambda *args, **kwargs: invalid_latitude)

    # Verify that load_weather_grid() rejects the invalid latitude coordinates
    with pytest.raises(ValueError):
        pm.load_weather_grid()

def test_load_weather_grid_rejects_invalid_longitude_coordinates(monkeypatch):
    """Verify that load_weather_grid() raises ValueError when
    a longitude falls outside the valid range of -180 to +180 degrees"""

    # Create a test DataFrame containing invalid longitude coordinates
    invalid_longitude = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            "DE_GRID_00003"
        ],
        "latitude": [50.0, 60.0, 70.0],
        "longitude": [20.0, -30.0, -200.0]
    })
    # Temporarily replace pandas read_csv() with a function that returns our test DataFrame
    monkeypatch.setattr(pm.pd, "read_csv", lambda *args, **kwargs: invalid_longitude)

    # Verify that load_weather_grid() rejects the invalid longitude coordinates
    with pytest.raises(ValueError):
        pm.load_weather_grid()

def test_load_weather_grid_rejects_missing_required_columns(monkeypatch):
    """Verify that load_weather_grid() raises ValueError when a required column is absent"""

    # Create a test DataFrame containing missing longitude column
    missing_column = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
            "DE_GRID_00003"
        ],
        "latitude": [50.0, 60.0, 70.0]
    }) 
    # Temporarily replace pandas read_csv() with a function that returns our test DataFrame
    monkeypatch.setattr(pm.pd, "read_csv", lambda *args, **kwargs: missing_column)

    # Verify that load_weather_grid() rejects the missing longitude column
    with pytest.raises(ValueError):
        pm.load_weather_grid()

def test_load_weather_grid_rejects_empty_dataframe(monkeypatch):
    """Verify that load_weather_grid() raises ValueError 
    when the CSV contains column headers but zero records"""

    # Create a test DataFrame containing missing rows
    missing_rows = pd.DataFrame({
        "grid_id": [],
        "latitude":[],
        "longitude": []
    })
    # Temporarily replace pandas read_csv() with a function that returns our test DataFrame
    monkeypatch.setattr(pm.pd, "read_csv", lambda *args, **kwargs: missing_rows)

    # Verify that load_weather_grid() rejects the missing rows
    with pytest.raises(ValueError):
        pm.load_weather_grid()

def test_build_weather_params():
    """Verify valid batch parameter construction"""

    # Create a test DataFrame containing just two locations
    valid_batch = pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002"
        ],
        "latitude": [50.0, 51.0],
        "longitude": [6.0, 7.0]
    })

    # Build the Open-Meteo API parameters from the test DataFrame
    params = pm.build_weather_params(valid_batch)

    # Verify that the function returns a dictionary
    assert isinstance(params, dict), "The returned object is not a dictionary"

    # Verify that the latitude parameter contains both coordinates
    assert params["latitude"] == "50.0,51.0", "Unexpected latitude parameter"

    # Verify that the longitude parameter contains both coordinates
    assert params["longitude"] == "6.0,7.0", "Unexpected longitude parameter"

    assert params["hourly"] == ",".join(pm.WEATHER_VARIABLES), "Unexpected hourly parameter"
    assert params["models"] == pm.MODEL, "Unexpected Model parameter"
    assert params["start_date"] == pm.START_DATE, "Unexpected start date parameter"
    assert params["end_date"] == pm.END_DATE, "Unexpected end date parameter"
    assert params["timezone"] == pm.TIMEZONE, "Unexpected timezone parameter"
    assert params["temperature_unit"] == pm.TEMPERATURE_UNIT, "Unexpected temperature_unit parameter"
    assert params["wind_speed_unit"] == pm.WIND_SPEED_UNIT, "Unexpected wind_speed_unit parameter"
    assert params["precipitation_unit"] == pm.PRECIPITATION_UNIT, "Unexpected precipitation_unit"
    assert params["cell_selection"] == pm.CELL_SELECTION, "Unexpected cell_selection"



    