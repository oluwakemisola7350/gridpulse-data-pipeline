
# SMARD Raw Data Contract

## 1. Dataset Identity

| Property | Value |
|---|---|
| Contract Name | SMARD Electricity Generation and Demand Raw Data |
| Source | SMARD (Bundesnetzagentur) |
| Dataset | German Electricity Generation and Demand |
| API Base URL | `https://www.smard.de/app/chart_data/` |
| Geographic Coverage | Germany |
| Region Identifier | `DE` |
| Historical Period | 2025-01-01 to 2025-12-31 |
| Temporal Resolution | Quarter-hourly |
| Extraction Frequency | Historical extraction in manageable time-series batches |
| Timezone | Source timestamps represented as Unix epoch milliseconds |
| File Format | JSON |
| Data Classification | Raw, source-preserved data |

### Dataset Description

This dataset contains historical electricity generation and demand data for Germany.

Data will be retrieved from the SMARD market data platform operated by Germany's Federal Network Agency (Bundesnetzagentur).

The dataset will support analysis of relationships between weather conditions, renewable electricity generation, and electricity demand.

### Electricity Generation Categories

The initial MVP will retrieve actual electricity generation for the following categories:

| Category | SMARD Filter ID |
|---|---:|
| Wind Offshore | `1225` |
| Wind Onshore | `4067` |
| Photovoltaics (Solar) | `4068` |
| Biomass | `4066` |
| Hydropower | `1226` |

### Electricity Demand Category

| Category | SMARD Filter ID |
|---|---:|
| Total Grid Load | `410` |

### Extraction Configuration

The initial extraction configuration will use:

- Region: `DE`
- Resolution: `quarterhour`
- Historical period: Calendar year 2025.
- Data categories: Five electricity generation categories and one demand category.
- Authentication: No API key is required for the public chart-data endpoints.

### Source Considerations

- SMARD provides time-series data through JSON endpoints.
- The API uses an index endpoint to identify available data timestamps.
- Individual time-series requests use timestamps obtained from the index.
- Source timestamps must be preserved in their original Unix epoch millisecond representation.
- Source metadata and original values must be preserved.
- Some generation figures may contain estimates where actual measurements are incomplete.
- The API structure will be validated during ingestion because its commonly available technical documentation is community-maintained rather than a formal official API specification.
- Source attribution must be retained in accordance with the applicable data licence.


## 2. API Retrieval and Response Structure

### 2.1 API Retrieval Process

SMARD uses a two-step API retrieval process.

**Step 1: Retrieve Available Timestamps**

The ingestion process must first retrieve the available timestamps for each filter, region, and resolution combination.

Endpoint pattern:

`https://www.smard.de/app/chart_data/{filter}/{region}/index_{resolution}.json`

Example:

`https://www.smard.de/app/chart_data/4068/DE/index_quarterhour.json`

The index response contains a list of available timestamps.

**Step 2: Retrieve Time-Series Data**

The timestamps returned by the index endpoint are used to retrieve the corresponding time-series data.

Endpoint pattern:

`https://www.smard.de/app/chart_data/{filter}/{region}/{filter}_{region}_{resolution}_{timestamp}.json`

Example:

`https://www.smard.de/app/chart_data/4068/DE/4068_DE_quarterhour_1735686000000.json`

The timestamp used in the request must originate from the corresponding index response.

### 2.2 Index Response Structure

The index response contains:

| Field | Description |
|---|---|
| `timestamps` | Array of available time-series chunk timestamps in Unix epoch milliseconds |

Example:

{
  "timestamps": [
    1735686000000,
    1736290800000
  ]
}

The example timestamps are illustrative.

### 2.3 Time-Series Response Structure

The time-series response contains two main components:

| Component | Description |
|---|---|
| `meta_data` | Metadata describing the returned time-series data |
| `series` | Array of timestamp-value pairs |

The `meta_data` object may contain:

| Field | Description |
|---|---|
| `version` | Source metadata version |
| `created` | Source creation timestamp in Unix epoch milliseconds |

Each entry in `series` contains:

- A timestamp represented as Unix epoch milliseconds.
- A corresponding numerical measurement or null value.

Example:

{
  "meta_data": {
    "version": 1,
    "created": 1735689600000
  },
  "series": [
    [1735686000000, 1250.5],
    [1735686900000, 1275.2],
    [1735687800000, null]
  ]
}

The example measurements are illustrative and do not represent actual electricity data.

### 2.4 Source Response Preservation

The raw ingestion layer must preserve:

- The complete index response.
- The complete time-series response.
- Original timestamp values.
- Original measurement values.
- Source metadata.
- Null measurements.
- Any additional fields returned by the API.

No timestamp conversion, unit conversion, aggregation, interpolation, or analytical transformation is permitted in the raw layer.

### 2.5 Series Identification

Every retrieved time series must be identifiable using:

- Source identifier.
- Filter ID.
- Electricity category.
- Region.
- Resolution.
- Requested historical period.
- Index timestamp used to retrieve the data.

This information is necessary to distinguish electricity generation categories from one another and from electricity demand.


## 3. Ingestion Metadata and Raw JSON Envelope

### 3.1 Raw JSON Structure

SMARD raw data will be stored using an ingestion envelope.

The envelope will preserve both the original index response and the original time-series response.

Each raw JSON object must contain three top-level components:

| Component | Description |
|---|---|
| `ingestion_metadata` | Metadata describing the extraction and electricity series |
| `index_response` | Original response from the SMARD index endpoint |
| `source_response` | Original response from the SMARD time-series endpoint |

### 3.2 Ingestion Metadata

The `ingestion_metadata` object must contain:

| Field | Description |
|---|---|
| `contract_version` | GridPulse raw data contract version, initially `1.0.0` |
| `source` | Source identifier: `smard` |
| `dataset` | Dataset identifier: `electricity_generation_and_demand` |
| `ingested_at` | UTC timestamp when the source response was retrieved |
| `region` | Geographic region identifier: `DE` |
| `filter_id` | SMARD filter identifier |
| `category` | Human-readable electricity category |
| `resolution` | Requested time resolution: `quarterhour` |
| `historical_period_start` | Beginning of the requested historical period |
| `historical_period_end` | End of the requested historical period |
| `index_timestamp` | Timestamp used to retrieve the time-series chunk |
| `batch_id` | Deterministic identifier for the extraction batch |

### 3.3 Index Response Preservation

The `index_response` component must preserve the complete response returned by the SMARD index endpoint.

This includes:

- Available chunk timestamps.
- Any metadata returned by the endpoint.
- Additional source fields.

The original timestamp values must remain in Unix epoch milliseconds.

### 3.4 Time-Series Response Preservation

The `source_response` component must preserve the complete response returned by the SMARD time-series endpoint.

This includes:

- `meta_data`.
- `series`.
- Original Unix epoch millisecond timestamps.
- Original measurement values.
- Null measurements.
- Additional fields returned by the source.

No analytical transformations are permitted in the raw layer.

### 3.5 Example JSON Envelope

The following example illustrates the expected structure. Values are illustrative and do not represent an actual production extraction.

{
  "ingestion_metadata": {
    "contract_version": "1.0.0",
    "source": "smard",
    "dataset": "electricity_generation_and_demand",
    "ingested_at": "2026-12-12T22:00:00Z",
    "region": "DE",
    "filter_id": 4068,
    "category": "photovoltaics",
    "resolution": "quarterhour",
    "historical_period_start": "2025-01-01",
    "historical_period_end": "2025-01-31",
    "index_timestamp": 1735686000000,
    "batch_id": "smard_photovoltaics_2025_01_001"
  },
  "index_response": {
    "timestamps": [
      1735686000000,
      1736290800000
    ]
  },
  "source_response": {
    "meta_data": {
      "version": 1,
      "created": 1735689600000
    },
    "series": [
      [1735686000000, 1250.5],
      [1735686900000, 1275.2],
      [1735687800000, null]
    ]
  }
}

The example is illustrative. Actual raw files must preserve the complete responses returned by the API.

### 3.6 Metadata Requirements

- Every time-series chunk must be traceable to its filter, region and resolution.
- The index timestamp must match the timestamp used in the time-series request.
- The original index response must not be discarded after retrieving the time-series data.
- The original source response must not be flattened or modified.
- The ingestion timestamp must be recorded in UTC.
- The contract version must be included in every raw object.


## 4. S3 Storage and Object Naming

### 4.1 Storage Location

All raw SMARD responses will be stored in the project's Amazon S3 bucket.

| Property | Value |
|---|---|
| Storage Service | Amazon S3 |
| Bucket | `gridpulse-data-pipeline-7350` |
| Raw Prefix | `raw/electricity/smard/` |
| File Format | JSON |
| File Extension | `.json` |
| Data Classification | Raw, source-preserved data |

### 4.2 S3 Object Key Structure

Raw SMARD files will follow this object key structure:

```text
raw/electricity/smard/
    resolution=quarterhour/
        filter_id=4068/
            year=2025/
                month=01/
                    smard_4068_DE_2025_01_1735686000000.json
        filter_id=4067/
            year=2025/
                month=01/
                    smard_4067_DE_2025_01_1735686000000.json
```

The structure separates electricity categories using their SMARD filter IDs.

The year and month partitions will be derived from the corresponding source chunk timestamp for storage organisation.

The original timestamp will remain unchanged inside the raw JSON.


### Chunk Boundary Consideration

SMARD determines the boundaries of its time-series chunks.

The year and month S3 partitions are derived from the UTC date of the index timestamp and are used for storage organisation only.

They do not imply that every measurement within a chunk belongs to that calendar month.

The ingestion process must preserve the original chunk boundaries and validate the actual measurement timestamps independently.


### 4.3 Object Naming Convention

Each raw object name must contain:

- Source identifier: `smard`.
- Filter ID.
- Region identifier: `DE`.
- Year and month.
- Original index timestamp.

Example:

`smard_4068_DE_2025_01_1735686000000.json`

### 4.4 Deterministic Batch Identification

Every logical time-series chunk must have a deterministic identifier.

The identifier must distinguish:

- Source.
- Filter ID.
- Region.
- Resolution.
- Index timestamp.

Retries of the same logical extraction must resolve to the same batch ID and S3 object key.

### 4.5 Idempotency and Duplicate Prevention

The ingestion process must prevent duplicate logical time-series chunks.

The following rules apply:

- Every logical chunk must map to one deterministic S3 object key.
- Successful chunks must not be downloaded and stored again unnecessarily.
- Failed chunks must be independently retryable.
- A retry must not create a second object under a different filename.
- Existing objects must be checked against their expected batch identity and content.
- A batch must not be marked successful until its S3 write and validation have completed.

A batch ledger or ingestion manifest will track extraction status.

### 4.6 Raw Data Preservation

Raw SMARD objects must preserve the original index and time-series responses.

The following rules apply:

- Raw source measurements must not be overwritten casually.
- Original timestamps and measurement values must remain unchanged.
- Null measurements must be preserved.
- Successful batches must be traceable to their S3 object keys.
- S3 bucket versioning provides an additional recovery mechanism.

S3 versioning does not independently guarantee idempotent ingestion or immutability.


## 5. Data Quality and Validation Rules

Every SMARD extraction batch must pass validation before it can be marked as successfully ingested.

Validation will cover API responses, series metadata, timestamps, measurements, and S3 storage.

### 5.1 API Response Validation

The ingestion process must verify that:

- The HTTP response indicates success.
- Both index and time-series responses contain valid JSON.
- The index response contains the expected timestamp structure.
- The time-series response contains `meta_data` and `series`.
- The requested filter ID, region, and resolution are correctly represented in the request.
- Unexpected or incomplete responses are recorded.

### 5.2 Index Validation

The ingestion process must verify that:

- The index response contains a valid `timestamps` array.
- Every timestamp is a valid Unix epoch millisecond value.
- Timestamps are unique.
- Timestamps are in chronological order or are sorted before processing.
- Every requested time-series chunk corresponds to a timestamp obtained from the index response.
- Empty or missing index results are recorded and investigated.

### 5.3 Time-Series Validation

The ingestion process must verify that:

- The `series` field is present and has the expected structure.
- Each series entry contains a timestamp and a measurement value.
- Timestamps are valid Unix epoch milliseconds.
- Timestamps are unique within the retrieved chunk.
- Measurements are numeric or null.
- Null measurements are counted and reported.
- Unexpected data types are identified.
- Original source values are preserved.

### 5.4 Timestamp Validation

SMARD data will use quarter-hourly resolution.

The ingestion process must verify that:

- Timestamps are represented in Unix epoch milliseconds.
- Timestamp intervals are consistent with the requested resolution.
- Consecutive observations normally have a 15-minute interval.
- Timestamps fall within the expected historical period.
- Duplicate timestamps are identified.
- Missing intervals are detected and reported.

A missing interval must not automatically be interpreted as zero electricity generation or demand.

### 5.5 Measurement Validation

The ingestion process must verify that:

- Measurement values are numeric or null.
- Unexpected negative values are identified for investigation.
- Null measurements are preserved.
- Units and measurement semantics are documented from the source metadata or authoritative category definitions.
- No unit conversion or interpolation occurs in the raw layer.

Negative measurements must not automatically be discarded because their meaning depends on the electricity category and source methodology.

### 5.6 Storage Validation

Before a batch is marked successful, the ingestion process must verify that:

- The expected S3 object key was used.
- The JSON object was written successfully.
- The stored object can be retrieved and parsed.
- The ingestion metadata is present.
- Both the index and time-series responses are preserved.
- The stored object corresponds to the expected filter ID and index timestamp.

### 5.7 Batch Completion Criteria

A batch may be marked successful only when:

- API response validation passes.
- Index validation passes.
- Time-series structure validation passes.
- Timestamp validation passes.
- Required measurement validation passes.
- S3 storage validation passes.

Validation failures must be recorded with enough information to support investigation and safe retries.

Raw measurements must never be silently modified or discarded to make a batch pass validation.


## 6. Error Handling and Retry Policy

The SMARD ingestion process must handle API failures, network interruptions, invalid responses, missing time-series chunks, and S3 storage failures without silently losing data.

### 6.1 API Error Handling

The ingestion process must handle the following HTTP response categories:

| HTTP Status | Meaning | Required Action |
|---|---|---|
| 200 | Successful response | Validate the response before accepting it |
| 400 | Invalid request | Record the error and investigate the request |
| 401 / 403 | Unauthorized or forbidden | Investigate access restrictions |
| 404 | Resource not found | Verify the requested index timestamp and endpoint |
| 408 | Request timeout | Retry using the retry policy |
| 429 | Rate limit exceeded | Respect `Retry-After` when provided and retry later |
| 500–599 | Server-side failure | Retry using the retry policy |

### 6.2 Index Request Failure Handling

The index request must be treated as a separate ingestion stage.

The process must:

- Record failures when retrieving the index.
- Validate the returned timestamp list before proceeding.
- Avoid requesting time-series chunks from an invalid index response.
- Record empty timestamp results.
- Preserve the original index response when retrieval succeeds.

If the index request fails, the affected filter and region must not be marked as successfully processed.

### 6.3 Time-Series Request Failure Handling

Each time-series chunk must be processed independently.

The process must:

- Use timestamps obtained from the corresponding index response.
- Record failures against the affected filter ID and index timestamp.
- Retry transient failures within the configured retry limit.
- Avoid repeating chunks that have already been successfully ingested.
- Preserve diagnostic information for failed chunks.

A failed chunk must not prevent unrelated successful chunks from being retained.

### 6.4 Retry Policy

Transient failures must be retried using exponential backoff with random jitter.

The initial implementation will use:

- Maximum attempts: 3.
- Initial backoff: 2 seconds.
- Subsequent backoff: exponential increase.
- Random jitter: added to reduce repeated simultaneous requests.
- Request timeout: explicitly configured.
- HTTP 429: respect `Retry-After` when available.

Retries must be bounded. The ingestion process must not retry indefinitely.

Permanent request errors must be investigated rather than repeatedly retried.

### 6.5 Network Failure Handling

The ingestion process must handle:

- Connection timeouts.
- Connection interruptions.
- DNS resolution failures.
- Unexpected connection resets.

Transient network failures may be retried within the configured retry limit.

If all attempts fail, the affected batch must be recorded as failed.

### 6.6 S3 Write Failure Handling

If a time-series response is retrieved successfully but its S3 write fails:

- The batch must not be marked successful.
- The failure must be recorded.
- The retrieved response should be retained for a safe storage retry where possible.
- Retrying the write must use the same deterministic S3 object key.
- Existing successful objects must not be overwritten casually.

### 6.7 Partial Batch Failure

The ingestion process must support independent recovery of failed time-series chunks.

For example, if a filter has 20 available chunks and 18 are successfully stored:

- The 18 successful chunks must remain recorded as successful.
- The two failed chunks must be recorded separately.
- Only the failed chunks should require recovery.
- The filter must not be declared fully complete until all expected chunks have been accounted for.

### 6.8 Failure Logging

Failure records should contain:

- Source name.
- Dataset name.
- Filter ID.
- Electricity category.
- Region.
- Resolution.
- Index timestamp, where applicable.
- Batch ID.
- Attempt number.
- HTTP status code, where available.
- Error category.
- Error message.
- Failure timestamp in UTC.

These records will support monitoring, troubleshooting, and recovery.


## 7. Schema Evolution and Versioning

The ingestion pipeline must account for changes to the SMARD API response structure over time.

The raw layer must preserve the original source responses, while the GridPulse ingestion envelope must follow a versioned internal data contract.

### 7.1 Contract Versioning

Every raw JSON object must contain an internal contract version.

Initial contract version:

`1.0.0`

The contract version identifies the structure and requirements of the GridPulse ingestion envelope.

It is separate from the SMARD API version and source metadata version.

### 7.2 Source Schema Changes

The ingestion process must:

- Validate required index response fields.
- Validate required time-series response fields.
- Preserve additional fields returned by the source.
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

Any future transformations required to accommodate a new source schema must occur in a downstream processing layer.

### 7.5 Version Tracking

The ingestion metadata must retain:

- `contract_version`: Version of the GridPulse raw data contract.
- `source`: Source identifier: `smard`.
- `dataset`: Dataset identifier.
- `filter_id`: SMARD filter identifier.
- `region`: Geographic region identifier.
- `resolution`: Requested time resolution.

These fields support traceability when comparing raw batches collected at different times.
