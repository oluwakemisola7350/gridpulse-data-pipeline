# =================
# import libraries
# =================

import json
import logging

# Create a module-scoped logger instance
logger = logging.getLogger(__name__)

def serialize_weather_batch(api_response, location_mapping, batch_number, ingestion_timestamp):
    """Serialize a batch of Open-Meteo weather responses into JSONL records.

    Associate each API response with its corresponding grid location,
    attach ingestion metadata, and serialize each location independently.

    Continue processing when an individual location fails serialization.

    Args:
        api_response: Open-Meteo API responses for the current batch.
        location_mapping: Mapping between requested grid locations and
            API-returned coordinates.
        batch_number: Identifier of the current ingestion batch.
        ingestion_timestamp: UTC timestamp shared by all records in the batch.

    Returns:
        A tuple containing:
            - Successfully serialized JSON strings.
            - Details of locations that failed serialization.
    """

    # Validate the number of API responses against the number of mapping rows
    if len(api_response) != len(location_mapping):
        raise ValueError(
            f"API response count ({len(api_response)}) does not match "
            f"location mapping count ({len(location_mapping)}). "
            "Cannot safely associate API responses with grid locations."
        )

    # Initialise collections for successfully serialized records and failed location records
    successful_jsonl_records = []
    failed_location_records = []

    # Pair each API response with its corresponding weather grid location
    for api_row, loc in zip(api_response, location_mapping.itertuples(index = False), strict = True):

        try:
            # Construct ingestion and location metadata for the current API response
            metadata = {
                "grid_id": loc.grid_id,
                "batch_number": batch_number,
                "ingestion_timestamp": ingestion_timestamp,
                "requested_latitude": loc.requested_latitude,
                "api_returned_latitude": loc.api_returned_latitude,
                "requested_longitude": loc.requested_longitude,
                "api_returned_longitude": loc.api_returned_longitude,
            }

            # Combine the metadata with the original, unmodified API response
            record = {
                "metadata": metadata,
                "data": api_row
            }

            # Serialize the record into a deterministic, compact JSON string
            jsonl_record = json.dumps(record, sort_keys=True, separators=(",", ":"),)

            # Add the successfully serialized JSON string to the batch collection
            successful_jsonl_records.append(jsonl_record,)

            # Log successful serialization of the weather record
            logger.info("Successfully paired API response with grid location %s.", loc.grid_id, )

        except Exception as exc:
            failed_location = {
                "grid_id": loc.grid_id,
                "batch_number": batch_number,
                "error_type": type(exc).__name__,
                "error_message": str(exc)
            }

            failed_location_records.append(failed_location)
            logger.exception("Failed to serialize weather record for grid location %s.", loc.grid_id, )
    return (successful_jsonl_records, failed_location_records)