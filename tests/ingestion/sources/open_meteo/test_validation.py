
# =========================
# Required library imports
# =========================

import copy

from datetime import datetime, timedelta

import pytest


# =========================
# Internal module imports
# =========================

import gridpulse_data_pipeline.ingestion.sources.open_meteo.validation as validation_module

from gridpulse_data_pipeline.ingestion.sources.open_meteo.config import (
    WEATHER_VARIABLES,
)


# ===============================
# Build synthetic valid API data
# ===============================

def create_valid_weather_response():
    """Create a synthetic Open-Meteo response containing valid hourly weather data."""

    # Generate all 744 hourly timestamps for January 2025.
    start_time = datetime(2025, 1, 1, 0, 0)

    timestamps = [
        (start_time + timedelta(hours=hour)).strftime("%Y-%m-%dT%H:%M")
        for hour in range(744)
    ]

    # Define realistic test values for each weather measurement.
    measurement_values = {
        "temperature_2m": 10.0,
        "relative_humidity_2m": 50.0,
        "precipitation": 0.0,
        "shortwave_radiation": 0.0,
        "snowfall": 0.0,
        "cloud_cover": 50.0,
        "cloud_cover_low": 40.0,
        "wind_speed_10m": 5.0,
        "wind_speed_100m": 7.0,
        "wind_direction_10m": 180.0,
        "wind_direction_100m": 190.0,
        "wind_gusts_10m": 8.0,
    }

    # Build the hourly measurement arrays.
    hourly_data = {
        "time": timestamps
    }

    for variable in WEATHER_VARIABLES:
        hourly_data[variable] = [
            measurement_values[variable]
        ] * len(timestamps)

    # Return the API response in the expected structure.
    return [
        {
            "latitude": 50.0,
            "longitude": 8.0,
            "timezone": "GMT",
            "utc_offset_seconds": 0,
            "hourly": hourly_data,
        }
    ]


# ===========================
# Test successful validation
# ===========================

def test_validate_weather_measurements_accepts_valid_data():
    """Verify that valid weather measurements pass validation."""

    # Create a valid synthetic API response.
    weather_data = create_valid_weather_response()

    # Verify that valid data does not raise an exception.
    validation_module.validate_weather_measurements(weather_data)


# ========================
# Test empty API response
# ========================

def test_validate_weather_measurements_rejects_empty_api_response():
    """Verify that validate_weather_measurements() raises a ValueError when given an empty API response"""

    # create an empty list
    empty_api_response = []

    # verify that validation rejects empty dataframe
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(empty_api_response)


# =========================
# Test missing hourly data
# =========================

def test_validate_weather_measurements_rejects_missing_hourly_data():
    """Verify that validation rejects API responses without hourly data."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Remove the hourly section from the response.
    del weather_data[0]["hourly"]

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# ===============================
# Test missing weather variables
# ===============================

def test_validate_weather_measurements_rejects_missing_variable():
    """Verify that validation rejects responses missing a required weather variable."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Remove a required weather measurement.
    del weather_data[0]["hourly"]["temperature_2m"]

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# =========================
# Test empty timestamps
# =========================

def test_validate_weather_measurements_rejects_empty_timestamps():
    """Verify that validation rejects an empty timestamp array."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Replace the timestamp array with an empty list.
    weather_data[0]["hourly"]["time"] = []

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# ================================
# Test missing measurement values
# ================================

def test_validate_weather_measurements_rejects_null_values():
    """Verify that validation rejects null weather measurements."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Introduce a null measurement.
    weather_data[0]["hourly"]["temperature_2m"][0] = None

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# ===============================
# Test invalid measurement types
# ===============================

def test_validate_weather_measurements_rejects_invalid_data_types():
    """Verify that validation rejects non-numeric weather measurements."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Replace a numeric measurement with a string.
    weather_data[0]["hourly"]["temperature_2m"][0] = "invalid"

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# =============================
# Test non-finite measurements
# =============================

def test_validate_weather_measurements_rejects_non_finite_values():
    """Verify that validation rejects infinite weather measurements."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Introduce an infinite measurement.
    weather_data[0]["hourly"]["temperature_2m"][0] = float("inf")

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# =============================
# Test invalid humidity values
# =============================

def test_validate_weather_measurements_rejects_invalid_humidity():
    """Verify that validation rejects relative humidity outside the range of 0 to 100."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Introduce an invalid relative humidity measurement.
    weather_data[0]["hourly"]["relative_humidity_2m"][0] = 105.0

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# ============================
# Test invalid wind direction
# ============================

def test_validate_weather_measurements_rejects_invalid_wind_direction():
    """Verify that validation rejects wind directions outside the range of 0 to 360."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Introduce an invalid wind direction.
    weather_data[0]["hourly"]["wind_direction_10m"][0] = 400.0

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# ============================
# Test negative precipitation
# ============================

def test_validate_weather_measurements_rejects_negative_precipitation():
    """Verify that validation rejects negative precipitation measurements."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Introduce a negative precipitation measurement.
    weather_data[0]["hourly"]["precipitation"][0] = -1.0

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# =========================
# Test incorrect timezone
# =========================

def test_validate_weather_measurements_rejects_incorrect_timezone():
    """Verify that validation rejects responses using an unexpected timezone."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Replace the expected timezone with an incorrect one.
    weather_data[0]["timezone"] = "Europe/Berlin"

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# =========================
# Test incorrect UTC offset
# =========================

def test_validate_weather_measurements_rejects_nonzero_utc_offset():
    """Verify that validation rejects responses with a nonzero UTC offset."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Introduce an unexpected UTC offset.
    weather_data[0]["utc_offset_seconds"] = 3600

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# ================================
# Test incorrect hourly intervals
# ================================

def test_validate_weather_measurements_rejects_incorrect_hourly_intervals():
    """Verify that validation rejects timestamps that are not one hour apart."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Change the second timestamp to create a two-hour interval.
    weather_data[0]["hourly"]["time"][1] = "2025-01-01T02:00"

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# =====================================
# Test incorrect extraction start date
# =====================================

def test_validate_weather_measurements_rejects_incorrect_start_date():
    """Verify that validation rejects data beginning
    outside the configured start date."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Shift every timestamp forward by one hour.
    timestamps = weather_data[0]["hourly"]["time"]

    weather_data[0]["hourly"]["time"] = [
        (datetime.strptime(timestamp, "%Y-%m-%dT%H:%M") + timedelta(hours=1))
        .strftime("%Y-%m-%dT%H:%M")
        for timestamp in timestamps
    ]

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


# ===================================
# Test incorrect extraction end date
# ===================================

def test_validate_weather_measurements_rejects_incorrect_end_date():
    """Verify that validation rejects data ending before the configured end date."""

    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # Remove the final timestamp.
    weather_data[0]["hourly"]["time"].pop()

    # Remove the corresponding final measurement from every weather variable.
    for variable in WEATHER_VARIABLES:
        weather_data[0]["hourly"][variable].pop()

    # Verify that validation rejects the response.
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)

# =======================
# Test invalid timestamp
# =======================

def test_validate_weather_measurements_rejects_invalid_timestamp_format():
    """Verify that validate_weather_measurements() raises a ValueError when given an incorrectly formatted timestamp"""
    # Create a valid API response.
    weather_data = create_valid_weather_response()

    # locate the first timestamp and assign an invalid date to it
    weather_data[0]["hourly"]["time"][0] = "01-01-2025 00:00"

    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)

def test_validate_weather_measurements_rejects_missing_latitude():
    """Verify that validate_weather_measurements() raises a ValueError when the latitude field is missing from the API response."""
    weather_data = create_valid_weather_response()
    weather_data[0].pop("latitude")
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)


def test_validate_weather_measurements_rejects_missing_longitude():
    """Verify that validate_weather_measurements() raises a ValueError when the longitude field is missing from the API response."""
    weather_data = create_valid_weather_response()
    weather_data[0].pop("longitude")
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)

def test_validate_weather_measurements_rejects_invalid_latitude():
    """Verify that validate_weather_measurements() raises a ValueError when latitude is outside the valid range."""
    weather_data = create_valid_weather_response()
    weather_data[0]["latitude"] = 98.0
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)

def test_validate_weather_measurements_rejects_invalid_longitude():
    """Verify that validate_weather_measurements() raises a ValueError when longitude is outside the valid range."""
    weather_data = create_valid_weather_response()
    weather_data[0]["longitude"] = 200.0
    with pytest.raises(ValueError):
        validation_module.validate_weather_measurements(weather_data)