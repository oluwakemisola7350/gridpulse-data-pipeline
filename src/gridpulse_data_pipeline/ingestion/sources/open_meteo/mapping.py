
# =========================
# Required library imports
# =========================

import logging
import math

import numpy as np
import pandas as pd


# =========================
# Internal module imports
# =========================

# Import Earth's mean radius for Haversine distance calculations.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.config import (
    EARTH_RADIUS_KM,
)


# =========================
# Logging configuration
# =========================

# Create a module-level logger for coordinate mapping and distance calculations.
logger = logging.getLogger(__name__)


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

    # Log successful mapping validation.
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
    location_mapping_df["requested_latitude_rad"] = (
        location_mapping_df["requested_latitude"].apply(math.radians)
    )

    location_mapping_df["requested_longitude_rad"] = (
        location_mapping_df["requested_longitude"].apply(math.radians)
    )

    location_mapping_df["api_returned_latitude_rad"] = (
        location_mapping_df["api_returned_latitude"].apply(math.radians)
    )

    location_mapping_df["api_returned_longitude_rad"] = (
        location_mapping_df["api_returned_longitude"].apply(math.radians)
    )

    # Calculate the differences between requested and returned coordinates in radians.
    location_mapping_df["latitude_diff_rad"] = (
        location_mapping_df["requested_latitude_rad"]
        - location_mapping_df["api_returned_latitude_rad"]
    )

    location_mapping_df["longitude_diff_rad"] = (
        location_mapping_df["requested_longitude_rad"]
        - location_mapping_df["api_returned_longitude_rad"]
    )

    # Calculate the intermediate trigonometric components required by Haversine.
    location_mapping_df["sine_latitude_half_diff"] = (
        location_mapping_df["latitude_diff_rad"] / 2
    ).apply(math.sin)

    location_mapping_df["sine_latitude_half_diff_squared"] = (
        location_mapping_df["sine_latitude_half_diff"] ** 2
    )

    location_mapping_df["sine_longitude_half_diff"] = (
        location_mapping_df["longitude_diff_rad"] / 2
    ).apply(math.sin)

    location_mapping_df["sine_longitude_half_diff_squared"] = (
        location_mapping_df["sine_longitude_half_diff"] ** 2
    )

    location_mapping_df["cosine_requested_latitude"] = (
        location_mapping_df["requested_latitude_rad"].apply(math.cos)
    )

    location_mapping_df["cosine_api_returned_latitude"] = (
        location_mapping_df["api_returned_latitude_rad"].apply(math.cos)
    )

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
    location_mapping_df["sqrt_haversine_a"] = (
        location_mapping_df["haversine_a"].apply(math.sqrt)
    )

    location_mapping_df["sqrt_one_minus_haversine_a"] = (
        1 - location_mapping_df["haversine_a"]
    ).apply(math.sqrt)

    # Calculate the angular distance using atan2.
    location_mapping_df["haversine_atan2"] = location_mapping_df.apply(
        lambda row: math.atan2(
            row["sqrt_haversine_a"],
            row["sqrt_one_minus_haversine_a"],
        ),
        axis=1,
    )

    # Convert the angular distance into kilometres.
    location_mapping_df["distance_km"] = (
        location_mapping_df["haversine_atan2"] * (2 * EARTH_RADIUS_KM)
    )

    # Validate calculated distances.
    if location_mapping_df["distance_km"].isnull().any():
        raise ValueError("Calculated distances contain null values.")

    if not np.isfinite(location_mapping_df["distance_km"]).all():
        raise ValueError("Calculated distances contain non-finite values.")

    if (location_mapping_df["distance_km"] < 0).any():
        raise ValueError("Calculated distances contain negative values.")

    # Calculate Earth's theoretical maximum surface distance.
    maximum_distance_km = math.pi * EARTH_RADIUS_KM

    if not (
        location_mapping_df["distance_km"] <= maximum_distance_km
    ).all():
        raise ValueError("A calculated distance exceeds Earth's theoretical maximum.")

    # Log successful distance validation and descriptive statistics.
    logger.info(
        "Distance validation passed for %d records.",
        len(location_mapping_df),
    )

    logger.info(
        "Distance statistics (km):\n%s",
        location_mapping_df["distance_km"].describe(),
    )

    return location_mapping_df
