
import logging
import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import requests


# =======================
# Logging configuration
# =======================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# =========================
# Open-Meteo configuration
# =========================

API_URL = "https://archive-api.open-meteo.com/v1/archive"

MODEL = "ecmwf_ifs"

START_DATE = "2025-01-01"
END_DATE = "2025-01-31"

TIMEZONE = "GMT"

TEMPERATURE_UNIT = "celsius"
WIND_SPEED_UNIT = "ms"
PRECIPITATION_UNIT = "mm"

CELL_SELECTION = "land"

GRID_FILE = "data/reference/germany_weather_grid.csv"

BATCH_SIZE = 100

# Define Earth's mean radius in kilometres for Haversine calculations.
EARTH_RADIUS_KM = 6371


# ======================
# Weather variables
# ======================

WEATHER_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "shortwave_radiation",
    "snowfall",
    "cloud_cover",
    "cloud_cover_low",
    "wind_speed_10m",
    "wind_speed_100m",
    "wind_direction_10m",
    "wind_direction_100m",
    "wind_gusts_10m",
]


# ===========================================
# Load and validate the Germany weather grid
# ===========================================

def load_weather_grid():

    grid = pd.read_csv(GRID_FILE)

    required_columns = ["grid_id", "latitude", "longitude"]

    # Validate that all required columns exist.
    for column in required_columns:
        if column not in grid.columns:
            raise ValueError(f"Missing required column: {column}")

    # Check whether the weather grid DataFrame contains zero rows.
    if grid.empty:
        raise ValueError("Weather grid DataFrame contains no records")

    # Validate grid identity.
    if grid["grid_id"].isnull().any():
        raise ValueError("Grid contains missing grid_id values.")

    if grid["grid_id"].duplicated().any():
        raise ValueError("Grid contains duplicate grid_ids.")

    # Validate coordinate completeness.
    if grid["latitude"].isnull().any():
        raise ValueError("Grid latitude contains null values.")

    if grid["longitude"].isnull().any():
        raise ValueError("Grid longitude contains null values.")

    # Validate geographical coordinate ranges.
    if not grid["latitude"].between(-90, 90).all():
        raise ValueError("Invalid latitude values.")

    if not grid["longitude"].between(-180, 180).all():
        raise ValueError("Invalid longitude values.")

    logger.info("Weather grid loaded successfully: %d locations", len(grid))

    return grid


# ================================
# Build Open-Meteo API parameters
# ================================

def build_weather_params(batch):

    batch_lat = ",".join(batch["latitude"].astype(str).tolist())
    batch_long = ",".join(batch["longitude"].astype(str).tolist())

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

    return params


# ====================================
# Fetch weather data from Open-Meteo
# ====================================

def fetch_weather_data(params):

    response = requests.get(
        API_URL,
        params=params,
        timeout=(10, 60),
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, list):
        raise ValueError("Unexpected API response structure: expected a list.")

    return data


# =========================================
# Validate Open-Meteo weather measurements
# =========================================

def validate_weather_measurements(weather_data):

    for location in weather_data:

        # Validate that hourly data exists.
        if "hourly" not in location:
            raise ValueError("API response is missing hourly data.")

        location_data = location["hourly"]

        if "time" not in location_data:
            raise ValueError("API response is missing hourly timestamps.")

        hourly_timestamp = location_data["time"]
        length_time = len(hourly_timestamp)

        if length_time == 0:
            raise ValueError("Hourly timestamp array is empty.")

        # Validate every requested weather variable.
        for variable in WEATHER_VARIABLES:

            if variable not in location_data:
                raise ValueError(f"Missing weather variable: {variable}")

            variable_data = location_data[variable]

            if len(variable_data) != length_time:
                raise ValueError(
                    f"{variable} length mismatch: "
                    f"received {len(variable_data)}, expected {length_time}."
                )

            if None in variable_data:
                raise ValueError(f"{variable} contains null values.")

            # Validate measurement types, finite values and ranges.
            for value in variable_data:

                if not isinstance(value, (int, float)) or isinstance(value, bool):
                    raise ValueError(
                        f"{variable} contains invalid data type: {type(value)}"
                    )

                if not math.isfinite(value):
                    raise ValueError(
                        f"{variable} contains a non-finite value: {value}"
                    )

                if variable in ("relative_humidity_2m", "cloud_cover", "cloud_cover_low"):
                    if value < 0 or value > 100:
                        raise ValueError(f"Invalid {variable} value: {value}")

                if variable in ("wind_direction_10m", "wind_direction_100m"):
                    if value < 0 or value > 360:
                        raise ValueError(f"Invalid {variable} value: {value}")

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

            current_timestamp = datetime.strptime(hourly_timestamp[i], "%Y-%m-%dT%H:%M")

            next_timestamp = datetime.strptime(hourly_timestamp[i + 1], "%Y-%m-%dT%H:%M")

            time_diff = next_timestamp - current_timestamp

            if time_diff != timedelta(hours=1):
                raise ValueError(f"Expected one-hour interval, received {time_diff}.")

        # Validate the requested date boundaries.
        expected_first_timestamp = f"{START_DATE}T00:00"
        expected_last_timestamp = f"{END_DATE}T23:00"

        if hourly_timestamp[0] != expected_first_timestamp:
            raise ValueError(f"Incorrect first timestamp: {hourly_timestamp[0]}")

        if hourly_timestamp[-1] != expected_last_timestamp:
            raise ValueError(f"Incorrect last timestamp: {hourly_timestamp[-1]}")

    logger.info("Weather response validation passed for %d locations.",len(weather_data),)


# =======================================
# Create and validate coordinate mapping
# =======================================

def create_location_mapping(batch, weather_data):

    # Validate that the API returned the expected number of locations.
    if len(batch) != len(weather_data):
        raise ValueError(
            f"Batch incomplete: requested {len(batch)} locations, "
            f"but received {len(weather_data)} locations."
        )

    # Map requested GridPulse locations to Open-Meteo responses.
    # This mapping relies on the API preserving request order.
    location_mapping_list = []

    requested_ids = batch["grid_id"].tolist()

    for position, (_, location) in enumerate(batch.iterrows()):

        api_location = weather_data[position]

        location_mapping = (
            location["grid_id"],
            location["latitude"],
            api_location["latitude"],
            location["longitude"],
            api_location["longitude"],
        )

        location_mapping_list.append(location_mapping)

    mapped_ids = [row[0] for row in location_mapping_list]

    # Validate mapping record count.
    if len(mapped_ids) != len(requested_ids):
        raise ValueError("Mapping record count does not match requested records.")

    # Validate that mapped Grid IDs are unique.
    if len(set(mapped_ids)) != len(mapped_ids):
        raise ValueError("Duplicate grid_ids found in mapping.")

    # Validate that all requested Grid IDs are accounted for.
    if set(mapped_ids) != set(requested_ids):
        raise ValueError("Mapped grid_ids do not match requested grid_ids.")

    # Convert mapping records into a DataFrame.
    location_mapping_df = pd.DataFrame(
        location_mapping_list,
        columns=[
            "grid_id",
            "requested_latitude",
            "api_returned_latitude",
            "requested_longitude",
            "api_returned_longitude",
        ],
    )

    # Validate mapping completeness.
    if location_mapping_df.isnull().any().any():
        raise ValueError("Coordinate mapping contains null values.")

    logger.info(
        "Coordinate mapping validated: %d records, %d unique grid IDs.",
        len(location_mapping_df),
        location_mapping_df["grid_id"].nunique(),
    )

    return location_mapping_df


# ===========================================
# Calculate and validate Haversine distances
# ===========================================

def calculate_location_distances(location_mapping_df):

    # Calculate absolute coordinate differences in degrees.
    location_mapping_df["latitude_diff"] = (
        location_mapping_df["requested_latitude"]
        - location_mapping_df["api_returned_latitude"]
    ).abs()

    location_mapping_df["longitude_diff"] = (
        location_mapping_df["requested_longitude"]
        - location_mapping_df["api_returned_longitude"]
    ).abs()

    # Convert requested and returned coordinates from degrees to radians.
    location_mapping_df["requested_latitude_rad"] = (location_mapping_df["requested_latitude"].apply(math.radians))

    location_mapping_df["requested_longitude_rad"] = (location_mapping_df["requested_longitude"].apply(math.radians))

    location_mapping_df["api_returned_latitude_rad"] = (location_mapping_df["api_returned_latitude"].apply(math.radians))

    location_mapping_df["api_returned_longitude_rad"] = (location_mapping_df["api_returned_longitude"].apply(math.radians))

    # Calculate the differences between requested and returned coordinates in radians.
    location_mapping_df["latitude_diff_rad"] = (
        location_mapping_df["requested_latitude_rad"]
        - location_mapping_df["api_returned_latitude_rad"]
    )

    location_mapping_df["longitude_diff_rad"] = (
        location_mapping_df["requested_longitude_rad"]
        - location_mapping_df["api_returned_longitude_rad"])

    # Calculate the intermediate trigonometric components required by Haversine.
    location_mapping_df["sine_latitude_half_diff"] = (location_mapping_df["latitude_diff_rad"] / 2).apply(math.sin)

    location_mapping_df["sine_latitude_half_diff_squared"] = (location_mapping_df["sine_latitude_half_diff"] ** 2)

    location_mapping_df["sine_longitude_half_diff"] = (location_mapping_df["longitude_diff_rad"] / 2).apply(math.sin)

    location_mapping_df["sine_longitude_half_diff_squared"] = (location_mapping_df["sine_longitude_half_diff"] ** 2)

    location_mapping_df["cosine_requested_latitude"] = (location_mapping_df["requested_latitude_rad"].apply(math.cos))

    location_mapping_df["cosine_api_returned_latitude"] = (location_mapping_df["api_returned_latitude_rad"].apply(math.cos))

    # Calculate the intermediate Haversine value.
    location_mapping_df["haversine_a"] = (
        location_mapping_df["sine_latitude_half_diff_squared"]
        + (
            location_mapping_df["sine_longitude_half_diff_squared"]
            * location_mapping_df["cosine_requested_latitude"]
            * location_mapping_df["cosine_api_returned_latitude"]
        )
    )

    # Validate Haversine intermediate values.
    if location_mapping_df["haversine_a"].isnull().any():
        raise ValueError("Haversine values contain nulls.")

    if not np.isfinite(location_mapping_df["haversine_a"]).all():
        raise ValueError("Haversine values contain non-finite values.")

    if not location_mapping_df["haversine_a"].between(0, 1).all():
        raise ValueError("Haversine values fall outside the expected range.")

    # Calculate the square root components for the distance calculation.
    location_mapping_df["sqrt_haversine_a"] = (location_mapping_df["haversine_a"].apply(math.sqrt))

    location_mapping_df["sqrt_one_minus_haversine_a"] = (1 - location_mapping_df["haversine_a"]).apply(math.sqrt)

    # Calculate the angular distance using atan2.
    location_mapping_df["haversine_atan2"] = location_mapping_df.apply(
        lambda row: math.atan2(
            row["sqrt_haversine_a"],
            row["sqrt_one_minus_haversine_a"],
        ),
        axis=1,
    )

    # Convert the angular distance into kilometres.
    location_mapping_df["distance_km"] = (location_mapping_df["haversine_atan2"] * (2 * EARTH_RADIUS_KM))

    # Validate calculated distances.
    if location_mapping_df["distance_km"].isnull().any():
        raise ValueError("Calculated distances contain null values.")

    if not np.isfinite(location_mapping_df["distance_km"]).all():
        raise ValueError("Calculated distances contain non-finite values.")

    if (location_mapping_df["distance_km"] < 0).any():
        raise ValueError("Calculated distances contain negative values.")

    maximum_distance_km = math.pi * EARTH_RADIUS_KM

    if not (location_mapping_df["distance_km"] <= maximum_distance_km).all():
        raise ValueError("A calculated distance exceeds Earth's theoretical maximum.")

    logger.info("Distance validation passed for %d records.", len(location_mapping_df),)

    logger.info("Distance statistics (km):\n%s", location_mapping_df["distance_km"].describe(),)

    return location_mapping_df


# =========================
# Main ingestion execution
# =========================

def main():

    # Load and validate the Germany weather grid.
    grid = load_weather_grid()

    # Select the pilot batch for initial ingestion testing.
    batch = grid.head(BATCH_SIZE)

    logger.info("Starting Open-Meteo pilot ingestion for %d locations.",len(batch),)

    # Build API parameters and fetch weather data.
    params = build_weather_params(batch)
    weather_data = fetch_weather_data(params)

    # Validate all returned weather measurements and timestamps.
    validate_weather_measurements(weather_data)

    # Create the mapping between GridPulse and Open-Meteo coordinates.
    location_mapping_df = create_location_mapping(batch, weather_data)

    # Calculate and validate distances between requested and returned coordinates.
    location_mapping_df = calculate_location_distances(location_mapping_df)

    # Log final mapping sample.
    logger.info(
        "Sample coordinate mapping:\n%s",
        location_mapping_df[
            [
                "grid_id",
                "requested_latitude",
                "api_returned_latitude",
                "requested_longitude",
                "api_returned_longitude",
                "distance_km",
            ]
        ].head(5),
    )

    logger.info("Open-Meteo pilot ingestion completed successfully.")


# =============================
# Script execution entry point
# =============================

if __name__ == "__main__":
    main()
