
# =========================
# Required library imports
# =========================

import pandas as pd
import pytest
import math

# =========================
# Internal module imports
# =========================

import gridpulse_data_pipeline.ingestion.sources.open_meteo.pipeline as pipeline_module


# =============================
# Build synthetic weather grid
# =============================

def create_valid_weather_grid():
    """Create a synthetic weather grid containing 250 locations."""

    return pd.DataFrame({
        "grid_id": [
            f"DE_GRID_{i:05d}"
            for i in range(1, 251)
        ],
        "latitude": [
            47.0 + (i * 0.01)
            for i in range(250)
        ],
        "longitude": [
            6.0 + (i * 0.01)
            for i in range(250)
        ],
    })


# =================================
# Build synthetic location mapping
# =================================

def create_valid_location_mapping():
    """Verify that main() stops execution when fetching weather data fails on the first batch."""

    return pd.DataFrame({
        "grid_id": [
            "DE_GRID_00001",
            "DE_GRID_00002",
        ],
        "requested_latitude": [50.0, 51.0],
        "api_returned_latitude": [50.01, 51.01],
        "requested_longitude": [8.0, 9.0],
        "api_returned_longitude": [8.01, 9.01],
        "distance_km": [1.5, 1.7],
    })


# ===================================
# Test successful pipeline execution
# ===================================

def test_main_executes_pipeline_successfully(monkeypatch):
    """Verify that main() successfully coordinates the ingestion modules."""

    # Create synthetic inputs and outputs for the pipeline stages.
    weather_grid = create_valid_weather_grid()
    weather_data = [{"latitude": 50.0, "longitude": 8.0}]
    api_params = {"latitude": "50.0", "longitude": "8.0"}

    # Record which pipeline functions are executed.
    executed_functions = []

    # Replace grid loading with a controlled test function.
    def mock_load_weather_grid():
        executed_functions.append("load_weather_grid")
        return weather_grid

    # Replace API parameter construction with a controlled test function.
    processed_batch_sizes = []
    def mock_build_weather_params(batch):
        executed_functions.append("build_weather_params")
        processed_batch_sizes.append(len(batch))
        return api_params

    # Replace API fetching with a controlled test function.
    def mock_fetch_weather_data(params):
        executed_functions.append("fetch_weather_data")

        assert params == api_params
        return weather_data

    # Replace weather validation with a controlled test function.
    def mock_validate_weather_measurements(data):
        executed_functions.append("validate_weather_measurements")

        assert data == weather_data

    # Create a mock location mapping DataFrame for the current batch
    def mock_create_location_mapping(batch, data):
        df_mock = pd.DataFrame({
            "grid_id": [
                "DE_GRID_00003",
                "DE_GRID_00004"
            ],
            "requested_latitude": [60.0, 70.0],
            "api_returned_latitude": [60.1, 70.1],
            "requested_longitude": [-90.0, -120.0],
            "api_returned_longitude": [-90.1, -120.1],
            "distance_km": [1.6, 1.9]
        })
        executed_functions.append("create_location_mapping")
        return df_mock


    # Mock distance calculation and return the location mapping unchanged.
    def mock_calculate_location_distances(mapping_df):
        executed_functions.append("calculate_location_distances")
        return mapping_df

    # Temporarily replace the real pipeline dependencies.
    monkeypatch.setattr(pipeline_module, "load_weather_grid", mock_load_weather_grid)

    monkeypatch.setattr(pipeline_module,"build_weather_params",mock_build_weather_params)

    monkeypatch.setattr(pipeline_module, "fetch_weather_data", mock_fetch_weather_data)

    monkeypatch.setattr(pipeline_module,"validate_weather_measurements", mock_validate_weather_measurements)

    monkeypatch.setattr(pipeline_module, "create_location_mapping", mock_create_location_mapping)

    monkeypatch.setattr(pipeline_module, "calculate_location_distances", mock_calculate_location_distances)

    # Execute the pipeline.
    pipeline_module.main()

    # Calculate the expected number of batches required to process the complete grid.
    expected_batches = math.ceil(len(weather_grid)/ pipeline_module.BATCH_SIZE)

    # Verify that every pipeline stage was executed in the expected order.
    expected_execution_order = [
        "load_weather_grid",

        *(
            [
                "build_weather_params",
                "fetch_weather_data",
                "validate_weather_measurements",
                "create_location_mapping",
                "calculate_location_distances",
            ] * expected_batches
        ),
    ]

    assert processed_batch_sizes == [100, 100, 50]

    assert executed_functions == expected_execution_order


# ==================================
# Test pipeline failure propagation
# ==================================

def test_main_stops_when_weather_fetch_fails(monkeypatch):
    """Verify that main() stops processing subsequent batches when fetching weather data fails."""

    # Create a synthetic weather grid.
    weather_grid = create_valid_weather_grid()

    # Record the functions executed before the failure.
    executed_functions = []

    # Replace grid loading with a controlled test function.
    def mock_load_weather_grid():
        executed_functions.append("load_weather_grid")
        return weather_grid

    # Replace API parameter construction with a controlled test function.
    def mock_build_weather_params(batch):
        executed_functions.append("build_weather_params")
        return {"latitude": "50.0"}

    # Replace API fetching with a function that raises an exception.
    def mock_fetch_weather_data(params):
        executed_functions.append("fetch_weather_data")
        raise RuntimeError("Simulated API failure")

    # Replace the first three pipeline dependencies.
    monkeypatch.setattr(pipeline_module, "load_weather_grid", mock_load_weather_grid)

    monkeypatch.setattr(pipeline_module, "build_weather_params", mock_build_weather_params)

    monkeypatch.setattr(pipeline_module, "fetch_weather_data", mock_fetch_weather_data)

    # Verify that the pipeline propagates the API failure.
    with pytest.raises(RuntimeError, match="Simulated API failure"):
        pipeline_module.main()

    # Verify that execution stopped at the failing API fetch operation.
    assert executed_functions == [
        "load_weather_grid",
        "build_weather_params",
        "fetch_weather_data",
    ]

# ==========================================
# Test pipeline failure on a later batch
# ==========================================

def test_main_stops_when_weather_fetch_fails_on_later_batch(monkeypatch):
    """Verify that main() stops processing subsequent batches when
    fetching weather data fails on a later batch."""

    weather_grid = create_valid_weather_grid()

    # record which batches reach the API fetch operation
    executed_batches = []

    # record the size of each batch that reaches parameter construction
    processed_batch_sizes = []

    def mock_load_weather_grid():
        return weather_grid

    monkeypatch.setattr(pipeline_module, "load_weather_grid", mock_load_weather_grid)

    def mock_build_weather_params(batch):
        processed_batch_sizes.append(len(batch))

        return {"latitude": "50.0"}
    monkeypatch.setattr(pipeline_module, "build_weather_params", mock_build_weather_params)

    def mock_fetch_weather_data(params):
        if len(executed_batches) == 0:
            executed_batches.append(1)
            return {}

        else:
            executed_batches.append(2)
            raise RuntimeError("Simulated API failure on batch 2")

    monkeypatch.setattr(pipeline_module, "fetch_weather_data", mock_fetch_weather_data,)

    # Mock weather validation.
    def mock_validate_weather_measurements(weather_data):
        pass

    monkeypatch.setattr(pipeline_module,"validate_weather_measurements", mock_validate_weather_measurements)

    def mock_create_location_mapping(batch, weather_data):
        df_mock = pd.DataFrame({
            "grid_id": [
                "DE_GRID_00003",
                "DE_GRID_00004"
            ],
            "requested_latitude": [60.0, 70.0],
            "api_returned_latitude": [60.1, 70.1],
            "requested_longitude": [-90.0, -120.0],
            "api_returned_longitude": [-90.1, -120.1],
            "distance_km": [1.6, 1.9]
        })
        return df_mock
    monkeypatch.setattr(pipeline_module, "create_location_mapping", mock_create_location_mapping)

    def mock_calculate_location_distances(location_mapping_df):
        return location_mapping_df
    monkeypatch.setattr(pipeline_module, "calculate_location_distances", mock_calculate_location_distances)

    with pytest.raises(RuntimeError, match="Simulated API failure on batch 2"):
        pipeline_module.main()

    # Verify that only the first two batches reached parameter construction.
    assert processed_batch_sizes == [100, 100]

    # Verify that batch 2 failed and batch 3 was never attempted.
    assert executed_batches == [1, 2]