
# =========================
# Required library imports
# =========================

import logging

import pandas as pd


# =========================
# Internal module imports
# =========================

# Import the weather grid file location from the central configuration.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.config import GRID_FILE


# =========================
# Logging configuration
# =========================

# Create a module-level logger for grid loading and validation events.
logger = logging.getLogger(__name__)


# ===========================================
# Load and validate the Germany weather grid
# ===========================================

def load_weather_grid():

    # Load the Germany weather grid reference CSV into a DataFrame.
    grid = pd.read_csv(GRID_FILE)

    # Define the columns required for weather grid processing.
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

    # Log the number of successfully loaded weather grid locations.
    logger.info("Weather grid loaded successfully: %d locations", len(grid))

    # Return the validated weather grid DataFrame.
    return grid
