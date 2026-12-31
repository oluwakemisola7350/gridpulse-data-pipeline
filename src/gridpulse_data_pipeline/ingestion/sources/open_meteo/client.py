
# ================
# library imports
# ================

import logging

import requests


# ===============
# module imports
# ===============

# Import the API configuration and weather variables.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.config import (
    API_URL,
    MODEL,
    START_DATE,
    END_DATE,
    TIMEZONE,
    TEMPERATURE_UNIT,
    WIND_SPEED_UNIT,
    PRECIPITATION_UNIT,
    CELL_SELECTION,
    WEATHER_VARIABLES,
)


# =========================
# Logging configuration
# =========================

# Create a module-level logger for API communication events.
logger = logging.getLogger(__name__)


# ================================
# Build Open-Meteo API parameters
# ================================

def build_weather_params(batch):

    if batch.empty:
        raise ValueError("Cannot build weather parameters from an empty batch")

    # Convert the batch latitude coordinates into a comma-separated string.
    batch_lat = ",".join(batch["latitude"].astype(str).tolist())

    # Convert the batch longitude coordinates into a comma-separated string.
    batch_long = ",".join(batch["longitude"].astype(str).tolist())

    # Construct the API request parameters using the central configuration.
    params = {
        "latitude": batch_lat,
        "longitude": batch_long,
        "hourly": ",".join(WEATHER_VARIABLES),
        "models": MODEL,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "timezone": TIMEZONE,
        "temperature_unit": TEMPERATURE_UNIT,
        "wind_speed_unit": WIND_SPEED_UNIT,
        "precipitation_unit": PRECIPITATION_UNIT,
        "cell_selection": CELL_SELECTION,
    }

    # Return the completed API request parameters.
    return params


# ====================================
# Fetch weather data from Open-Meteo
# ====================================

def fetch_weather_data(params):

    # Send the HTTP GET request to the Open-Meteo API.
    response = requests.get(
        API_URL,
        params=params,
        timeout=(10, 60),
    )

    # Raise an exception if the API returns an unsuccessful HTTP status.
    response.raise_for_status()

    # Parse the API response body into Python data structures.
    data = response.json()

    # Validate that the API returned the expected list structure.
    if not isinstance(data, list):
        raise ValueError("Unexpected API response structure: expected a list.")

    # Return the retrieved weather data.
    return data
