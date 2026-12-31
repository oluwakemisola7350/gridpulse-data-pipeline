
# =========================
# Required library imports
# =========================

import logging
import math

from datetime import datetime, timedelta


# =========================
# Internal module imports
# =========================

# Import the configuration values required for weather validation.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.config import (
    WEATHER_VARIABLES,
    TIMEZONE,
    START_DATE,
    END_DATE,
)


# =========================
# Logging configuration
# =========================

# Create a module-level logger for weather validation events.
logger = logging.getLogger(__name__)


# =========================================
# Validate Open-Meteo weather measurements
# =========================================

def validate_weather_measurements(weather_data):
    if len(weather_data) == 0:
        raise ValueError("Weather API returned no location data")

    # Validate each location returned by the Open-Meteo API.
    for location in weather_data:

        # Validate that hourly data exists.
        if "hourly" not in location:
            raise ValueError("API response is missing hourly data.")

        location_data = location["hourly"]

        # Validate that latitude data exists
        if "latitude" not in location:
            raise ValueError("API response is missing latitude data")

        # Validate that longitude data exists
        if "longitude" not in location:
            raise ValueError("API response is missing longitude data")

        # validate that latitude in between -90 and 90
        if location["latitude"] < -90 or location["latitude"] > 90:
            raise ValueError("API response contains an invalid latitude value")

        # validate that longitude in between -180 and 180
        if location["longitude"] < -180 or location["longitude"] > 180:
            raise ValueError("API response contains an invalid longitude value")

        # Validate that hourly timestamps exist.
        if "time" not in location_data:
            raise ValueError("API response is missing hourly timestamps.")

        hourly_timestamp = location_data["time"]
        length_time = len(hourly_timestamp)

        # Ensure the hourly timestamp array is not empty.
        if length_time == 0:
            raise ValueError("Hourly timestamp array is empty.")

        # Validate every requested weather variable.
        for variable in WEATHER_VARIABLES:

            if variable not in location_data:
                raise ValueError(f"Missing weather variable: {variable}")

            variable_data = location_data[variable]

            # Ensure each weather variable has the same number of records as timestamps.
            if len(variable_data) != length_time:
                raise ValueError(
                    f"{variable} length mismatch: "
                    f"received {len(variable_data)}, expected {length_time}."
                )

            # Reject missing measurement values.
            if None in variable_data:
                raise ValueError(f"{variable} contains null values.")

            # Validate measurement types, finite values and physical ranges.
            for value in variable_data:

                if not isinstance(value, (int, float)) or isinstance(value, bool):
                    raise ValueError(
                        f"{variable} contains invalid data type: {type(value)}"
                    )

                if not math.isfinite(value):
                    raise ValueError(
                        f"{variable} contains a non-finite value: {value}"
                    )

                # Validate percentage-based measurements.
                if variable in (
                    "relative_humidity_2m",
                    "cloud_cover",
                    "cloud_cover_low",
                ):
                    if value < 0 or value > 100:
                        raise ValueError(f"Invalid {variable} value: {value}")

                # Validate wind direction measurements.
                if variable in ("wind_direction_10m", "wind_direction_100m"):
                    if value < 0 or value > 360:
                        raise ValueError(f"Invalid {variable} value: {value}")

                # Validate measurements that cannot be negative.
                if variable in (
                    "wind_speed_10m",
                    "wind_speed_100m",
                    "wind_gusts_10m",
                    "shortwave_radiation",
                    "precipitation",
                    "snowfall",
                ):
                    if value < 0:
                        raise ValueError(f"Invalid negative {variable} value: {value}")

                # Validate the acceptable temperature range.
                if variable == "temperature_2m":
                    if value < -90 or value > 60:
                        raise ValueError(f"Invalid temperature value: {value}")

        # Validate timezone metadata.
        if location.get("timezone") != TIMEZONE:
            raise ValueError(f"Unexpected timezone: {location.get('timezone')}")

        if location.get("utc_offset_seconds") != 0:
            raise ValueError("Expected UTC offset of zero seconds.")

        # Validate hourly timestamp continuity.
        for i in range(len(hourly_timestamp) - 1):

            current_timestamp = datetime.strptime(
                hourly_timestamp[i],
                "%Y-%m-%dT%H:%M",
            )

            next_timestamp = datetime.strptime(
                hourly_timestamp[i + 1],
                "%Y-%m-%dT%H:%M",
            )

            time_diff = next_timestamp - current_timestamp

            if time_diff != timedelta(hours=1):
                raise ValueError(
                    f"Expected one-hour interval, received {time_diff}."
                )

        # Validate the requested date boundaries.
        expected_first_timestamp = f"{START_DATE}T00:00"
        expected_last_timestamp = f"{END_DATE}T23:00"

        if hourly_timestamp[0] != expected_first_timestamp:
            raise ValueError(f"Incorrect first timestamp: {hourly_timestamp[0]}")

        if hourly_timestamp[-1] != expected_last_timestamp:
            raise ValueError(f"Incorrect last timestamp: {hourly_timestamp[-1]}")

    # Log successful validation after all locations pass.
    logger.info(
        "Weather response validation passed for %d locations.",
        len(weather_data),
    )
