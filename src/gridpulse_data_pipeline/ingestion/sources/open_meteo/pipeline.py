
# =========================
# Required library imports
# =========================

import logging


# =========================
# Internal module imports
# =========================

# Import the batch size from the central configuration.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.config import (BATCH_SIZE,)

# Import the weather grid loading function.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.grid import (load_weather_grid,)

# Import the API parameter builder and weather data retrieval function.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.client import (
    build_weather_params,
    fetch_weather_data,
)

# Import the weather measurement validation function.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.validation import (validate_weather_measurements,)

# Import the coordinate mapping and distance calculation functions.
from gridpulse_data_pipeline.ingestion.sources.open_meteo.mapping import (
    create_location_mapping,
    calculate_location_distances,
)


# =======================
# Logging configuration
# =======================

# Create a module-level logger for pipeline execution events.
logger = logging.getLogger(__name__)


# =========================
# Main ingestion execution
# =========================

def main():

    # Load and validate the Germany weather grid.
    grid = load_weather_grid()

    # Iterate through the complete weather grid in batches
    for start in range(0, len(grid), BATCH_SIZE):

        # Calculate the ending position of the current batch
        stop = start + BATCH_SIZE

        # Extract the current batch from the weather grid
        batch = grid.iloc[start: stop]


        # Calculate the current batch number, starting from 1.
        batch_number = (start // BATCH_SIZE) + 1

        logger.info(
            "Starting Open-Meteo batch %d with %d locations.",
            batch_number,
            len(batch),
        )

        # Build API parameters and fetch weather data.
        params = build_weather_params(batch)
        weather_data = fetch_weather_data(params)

        # Validate all returned weather measurements and timestamps.
        validate_weather_measurements(weather_data)

        # Create the mapping between GridPulse and Open-Meteo coordinates.
        location_mapping_df = create_location_mapping(batch, weather_data)

        # Calculate and validate distances between requested and returned coordinates.
        location_mapping_df = calculate_location_distances(location_mapping_df)

        # Log a sample of the final coordinate mapping.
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

    logger.info("Open-Meteo full-grid ingestion completed successfully.")


# =============================
# Script execution entry point
# =============================

if __name__ == "__main__":
    main()
