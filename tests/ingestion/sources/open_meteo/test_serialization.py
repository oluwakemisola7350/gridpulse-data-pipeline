import logging
import pytest
import pandas as pd
import json
from gridpulse_data_pipeline.ingestion.sources.open_meteo import serialization as s

# Create a module-scoped logger instance
logger = logging.getLogger(__name__)


def test_serialize_weather_batch_successfully():
    """Verify that a valid API response is serialized successfully."""

    # Create a mock Open-Meteo API response containing two hourly weather observations
    mock_api_response = [{
        "latitude": 52.1,
        "longitude": 13.4,
        "hourly": {
            "time": ["2025-01-01T00:00", "2025-01-01T01:00"],
            "temperature_2m": [2.5, 3.1]
        }
    }]

    # Create a mock DataFrame containing the corresponding grid location and coordinate mapping
    mock_location_mapping = pd.DataFrame({
        "grid_id": ["DE_GRID_00001"],
        "requested_latitude": [52.1],
        "api_returned_latitude": [52.1],
        "requested_longitude": [13.4],
        "api_returned_longitude": [13.4],
    })

    # Serialize the mock weather response and capture successful records and failed location details
    successful_jsonl_records, failed_location_records = s.serialize_weather_batch(
        mock_api_response,
        mock_location_mapping,
        ingestion_timestamp="2025-01-01T00:00:00+00:00",
        batch_number=1)
    logger.info(
    "Successfully serialized records: %s; failed location records: %s",
    successful_jsonl_records,
    failed_location_records,
    )

    # Decode the first serialized JSONL record into a Python dictionary for inspection
    first_jsonl = json.loads(successful_jsonl_records[0])
    logger.info("Decoded the first serialized weather record: %s", first_jsonl)

    # Verify that the decoded record contains both metadata and original weather data.
    assert "data" in first_jsonl, f"Missing 'data' key; {list(first_jsonl.keys())}"
    assert "metadata" in first_jsonl, f"Missing 'metadata' key; {list(first_jsonl.keys())}"

    # Verify that all metadata fields contain their expected values.
    assert first_jsonl["metadata"]["grid_id"] == "DE_GRID_00001"
    assert first_jsonl["metadata"]["batch_number"] == 1
    assert first_jsonl["metadata"]["ingestion_timestamp"] == "2025-01-01T00:00:00+00:00"
    assert first_jsonl["metadata"]["requested_latitude"] == 52.1
    assert first_jsonl["metadata"]["api_returned_latitude"] == 52.1
    assert first_jsonl["metadata"]["requested_longitude"] == 13.4
    assert first_jsonl["metadata"]["api_returned_longitude"] == 13.4

    # Verify that the original Open-Meteo API response data was preserved during serialization.
    assert first_jsonl["data"]["latitude"] == 52.1
    assert first_jsonl["data"]["longitude"] == 13.4
    assert first_jsonl["data"]["hourly"]["time"] == ["2025-01-01T00:00", "2025-01-01T01:00"]
    assert first_jsonl["data"]["hourly"]["temperature_2m"] == [2.5, 3.1]

    # Verify that one weather record was serialized successfully and no locations failed.
    assert len(successful_jsonl_records) == 1
    assert len(failed_location_records) == 0

def test_serialize_weather_batch_continues_after_individual_failure():
    """Verify that an individual serialization failure does not prevent
    other weather records from being serialized successfully."""

    # Create a mock Open-Meteo API response containing two hourly weather observations
    mock_api_response = [
            {
            "latitude": 52.1,
            "longitude": 13.4,
            "hourly": {
                "time": ["2025-01-01T01:00", "2025-01-01T02:00"],
                "temperature_2m": [2.5, 4.1]
            }
        },
        {
            "latitude": 52.2,
            "longitude": 13.5,
            "hourly": {
                "time": ["2025-01-01T01:00", "2025-01-01T03:00"],
                "temperature_2m": [2.7, object()]
            }
        }
    ]

    # Create a mock DataFrame containing the corresponding grid location and coordinate mapping
    mock_location_mapping = pd.DataFrame ({
        "grid_id": ["DE_GRID_00001", "DE_GRID_00002"],
        "requested_latitude": [52.1, 52.2],
        "api_returned_latitude": [52.1, 52.2],
        "requested_longitude": [13.4, 13.5],
        "api_returned_longitude": [13.4, 13.5]
    })

    # Serialize the mock weather response and capture successful records and failed location details
    successful_jsonl_records, failed_location_records = s.serialize_weather_batch(
        mock_api_response,
        mock_location_mapping,
        ingestion_timestamp="2025-01-01T01:00:00+00:00",
        batch_number=1)
    logger.info(
    "Successfully serialized records: %s; failed location records: %s",
    successful_jsonl_records,
    failed_location_records,
    )

    # Assert that successful_jsonl_records and failed_location_records contains exactly one record
    assert len(successful_jsonl_records) == 1
    assert len(failed_location_records) == 1

    # Decode the first successful JSONL string
    first_decoded_record = json.loads(successful_jsonl_records[0])

    assert isinstance(first_decoded_record, dict)
    assert first_decoded_record["metadata"]["grid_id"] == "DE_GRID_00001"

    # Inspect the failed record
    failed_record = failed_location_records[0]
    assert failed_record["grid_id"] == "DE_GRID_00002"

    # assert its error type
    assert failed_record["error_type"] == "TypeError"

def test_serialize_weather_batch_raises_error_for_mismatched_counts():
    """Verify that mismatched API response and location mapping counts raise a ValueError."""
# Create a mock Open-Meteo API response containing two hourly weather observations
    mock_api_response = [
            {
            "latitude": 52.1,
            "longitude": 13.4,
            "hourly": {
                "time": ["2025-01-01T01:00", "2025-01-01T02:00"],
                "temperature_2m": [2.5, 4.1]
            }
        },
        {
            "latitude": 52.2,
            "longitude": 13.5,
            "hourly": {
                "time": ["2025-01-01T01:00", "2025-01-01T03:00"],
                "temperature_2m": [2.7, 4.8]
            }
        }
    ]

    # Create a mock DataFrame containing the corresponding grid location and coordinate mapping
    mock_location_mapping = pd.DataFrame ({
        "grid_id": ["DE_GRID_00001"],
        "requested_latitude": [52.1],
        "api_returned_latitude": [52.1],
        "requested_longitude": [13.4],
        "api_returned_longitude": [13.4]
    })

    with pytest.raises(ValueError) as exc_info:

    # Verify that the serializer raises a ValueError for mismatched input counts
        s.serialize_weather_batch(
            mock_api_response,
            mock_location_mapping,
            ingestion_timestamp="2025-01-01T01:00:00+00:00",
            batch_number=1)

    # Verify that the ValueError message describes the mismatched input counts.
    assert "does not match" in str(exc_info.value).lower()