
# Open-Meteo Raw Data Contract

## 1. Dataset Identity

| Property | Value |
|---|---|
| Contract Name | Open-Meteo Historical Weather Raw Data |
| Source | Open-Meteo |
| Dataset | Historical Weather |
| API Endpoint | `https://archive-api.open-meteo.com/v1/archive` |
| Weather Model | `ecmwf_ifs` |
| Geographic Coverage | Germany |
| Historical Period | 2025-01-01 to 2025-12-31 |
| Extraction Frequency | Monthly batches |
| Timezone | UTC |
| Spatial Sampling | Germany-wide 15 km grid |
| Number of Requested Locations | 1,588 |

### Dataset Description

This dataset contains historical hourly weather data across Germany. Weather data is retrieved from the Open-Meteo Historical Weather API using the ECMWF IFS weather model.

The geographic sampling grid consists of 1,588 requested locations generated from Germany's geographic boundary using a 15 km projected grid.

The dataset will support analysis of relationships between weather conditions, renewable energy generation, and electricity demand in Germany.

### Source and Geographic Considerations

- The requested coordinates represent sampling locations, not necessarily unique weather-model grid cells.
- Open-Meteo may return coordinates different from the requested coordinates because it maps requests to available weather-model grid locations.
- Both requested and returned coordinates must be preserved.
- Duplicate returned model coordinates must be identified during validation.
- All timestamps must be represented in UTC.

### Extraction Strategy

Historical data will be extracted in monthly batches rather than requesting the entire year in a single API call.

The proposed extraction strategy is:

- **Temporal batching:** One calendar month per request batch.
- **Spatial batching:** 100 requested locations per batch.
- **Total locations:** 1,588.
- **Total months:** 12.
- **Estimated spatial batches:** 16.
- **Estimated total requests:** 192.

The proposed batch size will be validated during ingestion development before being adopted as the final extraction configuration.


## 2. Weather Variables

The Open-Meteo Historical Weather API will provide the following 12 hourly weather variables for each requested location.

| Variable | Description |
|---|---|
| `temperature_2m` | Air temperature at 2 metres above ground |
| `relative_humidity_2m` | Relative humidity at 2 metres |
| `precipitation` | Total precipitation |
| `shortwave_radiation` | Shortwave solar radiation |
| `snowfall` | Snowfall amount |
| `cloud_cover` | Total cloud cover |
| `cloud_cover_low` | Low-level cloud cover |
| `wind_speed_10m` | Wind speed at 10 metres |
| `wind_speed_100m` | Wind speed at 100 metres |
| `wind_direction_10m` | Wind direction at 10 metres |
| `wind_direction_100m` | Wind direction at 100 metres |
| `wind_gusts_10m` | Wind gust speed at 10 metres |

### Variable Requirements

- All variables must be retrieved at hourly resolution.
- The original variable names returned by Open-Meteo must be preserved.
- The `hourly_units` object returned by the API must be retained.
- Values must not be converted or transformed in the raw layer.
- Missing values returned by the source must be preserved rather than silently replaced.
- Variable availability and response completeness must be validated during ingestion.

### Units

Units must be captured from the API response's `hourly_units` metadata rather than assumed or hardcoded.

This ensures that the raw dataset retains the unit definitions associated with the actual source response.


## 3. Raw JSON Structure

### 3.1 Structure Overview

Raw Open-Meteo responses will be stored in JSON format using an ingestion envelope.

The envelope provides extraction metadata and geographic traceability while preserving the original API response.

Each raw JSON file will contain three top-level components:

| Component | Description |
|---|---|
| `ingestion_metadata` | Metadata describing the extraction process |
| `request_locations` | Original grid IDs and requested coordinates |
| `source_response` | Complete, unmodified response returned by Open-Meteo |

### 3.2 Ingestion Metadata

The `ingestion_metadata` object must contain:

| Field | Description |
|---|---|
| `source` | Source identifier: `open_meteo` |
| `dataset` | Dataset identifier: `historical_weather` |
| `ingested_at` | UTC timestamp when the API response was retrieved |
| `start_date` | Beginning of the requested historical period |
| `end_date` | End of the requested historical period |
| `model` | Weather model used: `ecmwf_ifs` |
| `timezone` | Requested timezone: `GMT` |
| `batch_id` | Unique identifier for the extraction batch |
| `location_count` | Number of locations requested in the batch |
| `variables` | List of requested hourly weather variables |
| `contract_version` | Version of the GridPulse raw data contract, initially `1.0.0` |

### 3.3 Request Locations

The `request_locations` array must preserve the original geographic sampling information.

Each location must contain:

| Field | Description |
|---|---|
| `grid_id` | Unique grid identifier, e.g. `DE_GRID_00001` |
| `requested_latitude` | Original latitude from the Germany weather grid |
| `requested_longitude` | Original longitude from the Germany weather grid |

The original coordinates must not be replaced with the coordinates returned by Open-Meteo.

### 3.4 Source Response

The `source_response` component must preserve the complete API response.

This includes:

- Returned latitude and longitude.
- Elevation.
- Timezone and UTC offset metadata.
- Hourly variable units.
- Hourly timestamps.
- All requested hourly measurements.
- Any additional fields returned by the source.

No flattening, aggregation, unit conversion, or analytical transformation is permitted in the raw layer.

### 3.5 Example JSON Envelope

The following illustrates the expected structure. Values are examples and do not represent an actual production batch.

{
  "ingestion_metadata": {
    "source": "open_meteo",
    "dataset": "historical_weather",
    "ingested_at": "2026-12-12T22:00:00Z",
    "start_date": "2025-01-01",
    "end_date": "2025-01-31",
    "model": "ecmwf_ifs",
    "timezone": "GMT",
    "batch_id": "weather_2025_01_batch_001",
    "location_count": 100,
    "variables": [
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
      "wind_gusts_10m"
    ]
  },
  "request_locations": [
    {
      "grid_id": "DE_GRID_00001",
      "requested_latitude": 50.0399,
      "requested_longitude": 6.1497
    }
  ],
  "source_response": [
    {
      "latitude": 50.017574,
      "longitude": 6.125654,
      "elevation": 300,
      "timezone": "GMT",
      "utc_offset_seconds": 0,
      "hourly_units": {
        "temperature_2m": "°C",
        "wind_speed_10m": "m/s"
      },
      "hourly": {
        "time": [
          "2025-01-01T00:00",
          "2025-01-01T01:00"
        ],
        "temperature_2m": [2.1, 1.8],
        "wind_speed_10m": [3.2, 3.5]
      }
    }
  ]
}

The example response is abbreviated for readability. Actual raw files must retain all returned locations, metadata, variables, timestamps, and measurements.


## 4. S3 Storage and Object Naming

### 4.1 Storage Location

All raw Open-Meteo responses will be stored in the project's S3 bucket.

| Property | Value |
|---|---|
| Storage Service | Amazon S3 |
| Bucket | `gridpulse-data-pipeline-7350` |
| Raw Prefix | `raw/weather/open_meteo/` |
| File Format | JSON |
| File Extension | `.json` |
| Data Classification | Raw, source-preserved data |

### 4.2 S3 Object Key Structure

Raw weather files will follow this object key structure:

```text
raw/weather/open_meteo/
    year=2025/
        month=01/
            weather_2025_01_batch_001.json
            weather_2025_01_batch_002.json
        month=02/
            weather_2025_02_batch_001.json
```

The structure will continue through December 2025.

Each object represents one spatial batch for one calendar month.

### 4.3 Batch Identification

Each extraction batch must have a deterministic batch identifier.

The identifier will contain:

- Dataset name.
- Extraction year.
- Extraction month.
- Spatial batch number.

Example:

`weather_2025_01_batch_001`

Batch identifiers must remain stable across retries of the same extraction batch.

### 4.4 Idempotency and Duplicate Prevention

The ingestion process must prevent retries from creating duplicate raw objects.

The following rules apply:

- Each logical extraction batch must map to one deterministic S3 object key.
- Retrying the same batch must not create another object under a different filename.
- Existing objects must be checked before writing.
- A previously successful batch must not be treated as a new extraction simply because the ingestion process runs again.
- Failed or incomplete batches must be handled separately from successfully completed batches.

The implementation will use an ingestion manifest or batch ledger to track batch status and completion.

### 4.5 Raw Data Preservation

The raw layer is intended to preserve source data for future reprocessing and auditing.

Therefore:

- Raw source responses must not be overwritten casually.
- Raw measurements must not be modified after ingestion.
- Raw objects must retain their original extraction metadata.
- S3 bucket versioning provides an additional recovery mechanism.
- Successful ingestion records must identify the corresponding S3 object.

S3 versioning is a recovery feature; it does not independently guarantee idempotent ingestion.


## 5. Data Quality and Validation Rules

Every Open-Meteo extraction batch must pass a set of validation checks before it can be marked as successfully ingested.

Validation will cover API responses, geographic information, timestamps, variable completeness, and S3 storage.

### 5.1 API Response Validation

The ingestion process must verify that:

- The HTTP response status indicates success.
- The response contains valid JSON.
- The response structure matches the expected Open-Meteo format.
- The expected hourly data fields are present.
- The response contains the expected number of locations.
- API errors and unsuccessful responses are recorded.

### 5.2 Geographic Validation

The ingestion process must verify that:

- Every requested location has a valid grid ID.
- Requested latitude and longitude values are present.
- Returned latitude and longitude values are present.
- Returned coordinates fall within the expected geographic coverage.
- Requested coordinates and returned model coordinates are both preserved.
- Duplicate returned model coordinates are identified and recorded.

Duplicate returned coordinates must not automatically be treated as duplicate source records. They may indicate that multiple requested sampling locations resolve to the same weather-model grid location.

### 5.3 Timestamp Validation

All hourly timestamps must:

- Be present in the source response.
- Be represented in UTC.
- Follow chronological order.
- Have one-hour intervals between consecutive timestamps.
- Match the requested monthly extraction period.
- Contain the expected number of hourly records.

For the 2025 historical dataset, the expected monthly timestamp counts are:

| Month | Expected Hourly Records |
|---|---:|
| January | 744 |
| February | 672 |
| March | 744 |
| April | 720 |
| May | 744 |
| June | 720 |
| July | 744 |
| August | 744 |
| September | 720 |
| October | 744 |
| November | 720 |
| December | 744 |

The complete 2025 dataset should contain 8,760 hourly timestamps per location.

### 5.4 Variable Validation

The ingestion process must verify that:

- All 12 requested weather variables are present.
- Each variable has an associated unit in `hourly_units`.
- Each variable has the expected number of hourly values.
- Missing or null measurements are counted and reported.
- Unexpected data types are identified.
- Source values are preserved without silent replacement or modification.

Missing measurements must be preserved in the raw response. They must not be silently replaced with zero or another default value.

### 5.5 Storage Validation

Before marking a batch as successful, the ingestion process must verify that:

- The S3 object was written successfully.
- The expected S3 object key was used.
- The stored JSON can be read and parsed.
- The stored object contains the expected ingestion metadata.
- The stored source response is complete.
- The batch can be associated with its ingestion record.

### 5.6 Batch Completion Criteria

A batch may be marked as successful only when:

- API response validation passes.
- Geographic validation passes.
- Timestamp validation passes.
- Required variable and metadata validation passes.
- S3 storage validation passes.

Validation failures must be recorded with sufficient information to support investigation and safe retries.

Raw measurements must never be silently discarded to make a batch pass validation.


## 6. Error Handling and Retry Policy

The Open-Meteo ingestion process must handle API failures, network interruptions, invalid responses, and S3 storage failures without silently losing data.

### 6.1 API Error Handling

The ingestion process must handle the following HTTP response categories:

| HTTP Status | Meaning | Required Action |
|---|---|---|
| 200 | Successful response | Validate the response before accepting it |
| 400 | Invalid request | Record the error; do not retry without correcting the request |
| 401 / 403 | Unauthorized or forbidden | Record the error and investigate access or permissions |
| 404 | Resource not found | Record the error and investigate the endpoint or request |
| 408 | Request timeout | Retry using the retry policy |
| 429 | Rate limit exceeded | Respect `Retry-After` when provided; retry later |
| 500–599 | Server-side failure | Retry using the retry policy |

### 6.2 Retry Policy

Transient failures must be retried using exponential backoff with random jitter.

The initial implementation will use:

- Maximum attempts: 3.
- Initial backoff: 2 seconds.
- Subsequent backoff: exponential increase.
- Random jitter: added to reduce repeated simultaneous requests.
- Request timeout: explicitly configured.
- HTTP 429: respect the source's `Retry-After` header when available.

Retries must be bounded. The ingestion process must not retry indefinitely.

Permanent request errors must be recorded and investigated rather than repeatedly retried.

### 6.3 Network Failure Handling

The ingestion process must handle:

- Connection timeouts.
- Connection interruptions.
- DNS resolution failures.
- Unexpected connection resets.

Transient network failures may be retried within the configured retry limit.

If all attempts fail, the batch must be recorded as failed.

### 6.4 S3 Write Failure Handling

If an API request succeeds but the S3 write fails:

- The batch must not be marked as successfully ingested.
- The failure must be recorded.
- The ingestion process must safely retry the storage operation where possible.
- A retry must not create a different logical batch or duplicate raw object.
- The original API response should be retained in memory or safely recovered where possible, rather than unnecessarily requesting the same historical data again.

### 6.5 Partial Batch Failure

A batch must not be marked successful if only some of its expected data has been retrieved or stored.

If a batch fails validation or storage:

- Record the batch failure.
- Preserve diagnostic information.
- Do not mark the batch as complete.
- Allow the failed batch to be retried independently.
- Do not unnecessarily repeat already successful batches.

### 6.6 Failure Logging

Failure records should contain:

- Source name.
- Dataset name.
- Batch ID.
- Request period.
- Attempt number.
- HTTP status code, where available.
- Error category.
- Error message.
- Failure timestamp in UTC.

These records will support monitoring, troubleshooting, and recovery.


## 7. Schema Evolution and Versioning

The ingestion pipeline must account for changes to the Open-Meteo API response structure over time.

The raw layer must preserve the original source response, while the ingestion envelope must follow a versioned internal data contract.

### 7.1 Contract Versioning

Each raw JSON object must include an internal contract version in its ingestion metadata.

Example:

`contract_version: 1.0.0`

The contract version identifies the structure and requirements of the GridPulse ingestion envelope.

It is separate from the Open-Meteo API version and weather model version.

### 7.2 Source Schema Changes

The ingestion process must not assume that the source response structure will remain unchanged indefinitely.

The pipeline must:

- Validate required response fields.
- Preserve additional fields returned by the API.
- Detect missing or renamed required fields.
- Identify unexpected data types.
- Record changes that may affect downstream processing.
- Avoid silently discarding unfamiliar source fields.

### 7.3 Backward Compatibility

Changes to the internal ingestion contract must be reviewed before deployment.

- Additive metadata changes should preserve compatibility where possible.
- Changes to existing field meanings or data types require explicit review.
- Breaking changes must result in a new contract major version.
- Existing raw files must not be rewritten merely because the contract changes.

### 7.4 Raw Data Preservation

Previously ingested raw objects must remain available for auditing and reprocessing.

Schema changes must not cause historical source responses to be silently modified.

Any future transformation required to accommodate a new source schema must take place in a downstream processing layer.

### 7.5 Version Tracking

The ingestion metadata must retain:

- `contract_version`: Version of the GridPulse raw data contract.
- `source`: Source identifier.
- `dataset`: Dataset identifier.
- `model`: Weather model used for the extraction.

These fields support traceability when comparing raw batches collected at different times.
