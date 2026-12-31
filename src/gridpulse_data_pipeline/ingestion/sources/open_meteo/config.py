
# =========================
# Open-Meteo configuration
# =========================

# Define the Open-Meteo historical weather API endpoint.
API_URL = "https://archive-api.open-meteo.com/v1/archive"

# Specify the weather forecast model used for historical data retrieval.
MODEL = "ecmwf_ifs"

# Define the historical data extraction period.
START_DATE = "2025-01-01"
END_DATE = "2025-01-31"

# Specify the timezone used for all returned timestamps.
TIMEZONE = "GMT"

# Define the measurement units returned by the API.
TEMPERATURE_UNIT = "celsius"
WIND_SPEED_UNIT = "ms"
PRECIPITATION_UNIT = "mm"

# Specify how Open-Meteo selects the weather model grid cell.
CELL_SELECTION = "land"

# Define the location of the Germany weather grid reference file.
GRID_FILE = "data/reference/germany_weather_grid.csv"

# Define the maximum number of locations requested in one API batch.
BATCH_SIZE = 100

# Define Earth's mean radius in kilometres for Haversine calculations.
EARTH_RADIUS_KM = 6371


# ======================
# Weather variables
# ======================

# List all weather measurements requested from the Open-Meteo API.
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
