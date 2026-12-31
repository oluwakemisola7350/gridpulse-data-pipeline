# GridPulse: Weather-Aware Renewable Energy & Grid Intelligence

**An evolving data engineering platform for building a weather-aware view of Germany's renewable energy landscape and electricity grid.**

GridPulse is a data engineering portfolio project focused on collecting, validating, and preparing weather and electricity-system data for downstream analysis. The long-term objective is to bring together weather conditions, renewable energy generation, and electricity-grid information across Germany through a reliable, scalable data platform.

The project is being developed incrementally, beginning with a tested Python ingestion foundation and progressing toward an AWS-based data lakehouse architecture.

> **Project status: In progress.** The Open-Meteo historical weather ingestion foundation is implemented and tested. Cloud storage, electricity-source ingestion, lakehouse processing, and analytical transformations are planned development stages.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem and Motivation](#problem-and-motivation)
- [Current Implementation](#current-implementation)
- [Open-Meteo Ingestion Pipeline](#open-meteo-ingestion-pipeline)
- [Engineering Design](#engineering-design)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Running the Tests](#running-the-tests)
- [Planned Architecture and Roadmap](#planned-architecture-and-roadmap)
- [Current Limitations](#current-limitations)
- [License](#license)

---

## Project Overview

Renewable energy generation is influenced by weather conditions. Changes in temperature, wind speed, solar radiation, precipitation, and cloud cover can affect renewable energy production and electricity-system behavior.

GridPulse aims to create a unified data foundation for exploring these relationships across Germany.

The platform is designed around four major data engineering capabilities:

1. **Data ingestion:** Collect historical weather and electricity-system data from external sources.
2. **Data quality and validation:** Verify structural completeness, measurement validity, geographical consistency, and temporal continuity.
3. **Data storage and processing:** Preserve source data in a raw data layer before transforming it into analytical datasets.
4. **Data transformation:** Build reliable datasets that can support renewable energy and electricity-grid intelligence.

The initial development phase focuses on establishing reliable ingestion and data-quality foundations before introducing cloud storage and downstream processing.

## Problem and Motivation

Weather and electricity-system datasets often come from different providers, use different structures, and have different temporal and geographical characteristics.

Combining these datasets requires more than simply downloading files. A dependable data platform must account for:

- Incomplete or malformed API responses.
- Different geographical reference points.
- Timestamp consistency and timezone handling.
- Missing or invalid measurements.
- Large ingestion workloads requiring batching.
- Repeatable processing and traceable ingestion metadata.
- Failures that should not unnecessarily invalidate successful records.

GridPulse is being developed to address these engineering challenges while creating a foundation for weather-aware renewable energy analysis.

---

## Current Implementation

The first implemented data source is the Open-Meteo Historical Weather API.

### Germany weather reference grid

A precomputed geographical reference grid defines the locations used for weather ingestion across Germany.

| Attribute | Current configuration |
|---|---|
| Geographic coverage | Germany |
| Grid locations | 1,588 |
| Grid identifier | `grid_id` |
| Coordinate system | Latitude / Longitude |
| Reference file | `data/reference/germany_weather_grid.csv` |
| Grid columns | `grid_id`, `latitude`, `longitude` |

Each location has a unique identifier, allowing requested grid coordinates to remain traceable even when Open-Meteo returns adjusted model-grid coordinates.

### Open-Meteo historical weather ingestion

The current implementation retrieves historical hourly weather observations through the Open-Meteo Archive API.

| Configuration | Current value |
|---|---|
| API | Open-Meteo Archive API |
| Weather model | ECMWF IFS |
| Development extraction window | January 1–31, 2025 |
| Timezone | GMT / UTC |
| Batch size | 100 locations |
| Total locations | 1,588 |
| Expected batches | 16 |

The pipeline requests the following 12 weather measurements:

- 2-metre temperature
- 2-metre relative humidity
- Precipitation
- Shortwave radiation
- Snowfall
- Total cloud cover
- Low-level cloud cover
- 10-metre wind speed
- 100-metre wind speed
- 10-metre wind direction
- 100-metre wind direction
- 10-metre wind gusts

The January 2025 extraction window is a development configuration, not the final historical coverage of the planned platform.

---

## Open-Meteo Ingestion Pipeline

The current implementation is organized into separate Python modules, each responsible for a specific ingestion concern.

### Current execution flow

```mermaid
flowchart TD
    A["Germany Weather Grid CSV"] --> B["Load and Validate Grid"]
    B --> C["Split Grid into Batches"]
    C --> D["Build API Parameters"]
    D --> E["Open-Meteo Archive API"]
    E --> F["Validate Weather Measurements"]
    F --> G["Map Requested and Returned Coordinates"]
    G --> H["Calculate Haversine Distances"]
    H --> I["Log Mapping Results"]
```

The serialization module has been implemented and tested separately. It is not yet connected to the main ingestion execution flow.

### 1. Grid loading and validation

The pipeline loads the Germany weather reference grid and validates:

- Required columns.
- Non-empty input.
- Missing grid identifiers.
- Duplicate grid identifiers.
- Missing geographical coordinates.
- Valid latitude and longitude ranges.

### 2. API request construction and retrieval

The API client:

- Builds requests from batches of geographical coordinates.
- Uses centralized configuration for the requested weather variables, model, dates, units, and timezone.
- Sends HTTP requests with explicit connection and read timeouts.
- Checks HTTP response status.
- Parses the response and validates its top-level structure.

### 3. Weather measurement validation

The validation module checks the returned weather data before further processing.

Validation includes:

- Required weather measurements.
- Consistent measurement-array and timestamp lengths.
- Missing and non-numeric measurement values.
- Non-finite numerical values.
- Measurement-specific physical ranges.
- Timezone metadata and UTC offset.
- Consecutive hourly timestamps.
- Expected extraction-period boundaries.

### 4. Geographical coordinate mapping

Open-Meteo can return model-grid coordinates that differ from the originally requested coordinates.

GridPulse preserves both coordinate sets and associates them with the original `grid_id`.

The mapping implementation validates response counts, unique grid identifiers, mapping completeness, and missing coordinates.

### 5. Haversine distance calculation

The pipeline calculates the geographical distance between requested coordinates and API-returned coordinates using the Haversine formula.

Distances are expressed in kilometres.

This provides a measurable way to inspect how far the returned weather-model grid coordinates are from the original reference-grid locations.

### 6. JSONL serialization

A separate serialization module prepares one JSON record per geographical location.

Each record contains two main sections:

- `metadata`: Grid identifier, batch number, ingestion timestamp, requested coordinates, and API-returned coordinates.
- `data`: The original, unmodified Open-Meteo API response for that location.

The serializer returns successful JSON strings separately from failed-location details.

Individual serialization failures are isolated so that valid records can still be retained for subsequent processing.

**Integration status:** Serialization is implemented and covered by unit tests. Connecting it to the main pipeline and persisting the resulting JSONL records to S3 remain future implementation steps.

---

## Engineering Design

GridPulse emphasizes reliability, traceability, and separation of responsibilities.

| Engineering concern | Current approach |
|---|---|
| Modular architecture | Separate modules for configuration, API access, grid handling, validation, mapping, and serialization |
| Batch processing | Process geographical locations in batches of 100 |
| Input validation | Validate grid structure and coordinate completeness |
| API reliability | HTTP status checks and explicit request timeouts |
| Data quality | Validate weather measurements and hourly timestamp continuity |
| Geographical traceability | Preserve requested and API-returned coordinates |
| Distance calculation | Haversine formula |
| Serialization | Compact JSONL records with ingestion metadata |
| Failure isolation | Separate successful serialization results from failed locations |
| Automated testing | pytest-based unit and pipeline tests |

These decisions establish a foundation for the additional storage, orchestration, and recovery mechanisms planned for subsequent development.

---

## Technology Stack

### Currently implemented

| Technology | Purpose |
|---|---|
| Python 3.13+ | Ingestion and processing logic |
| pandas | Tabular weather-grid and coordinate-mapping operations |
| NumPy | Numerical validation |
| Requests | Open-Meteo API communication |
| GeoPandas | Geospatial project dependencies |
| pytest | Automated testing |
| uv | Python dependency and environment management |
| Git and GitHub | Version control and project development |

### Planned platform technologies

The following technologies form part of the intended architecture but are not yet implemented end to end in the current repository.

| Technology | Planned responsibility |
|---|---|
| Amazon S3 | Raw data storage |
| AWS Lambda | Serverless ingestion triggers |
| Amazon EventBridge | Scheduled ingestion |
| AWS Glue / PySpark | Distributed data processing |
| Apache Iceberg | Lakehouse table format |
| AWS Glue Data Catalog | Table and schema metadata |
| Snowflake | Analytical data platform |
| dbt Core | Data transformations and testing |
| Amazon CloudWatch | Operational logging and monitoring |
| Amazon SNS | Failure notifications |

---

## Repository Structure

```text
gridpulse-data-pipeline/
│
├── data/
│   └── reference/
│       └── germany_weather_grid.csv
│
├── docs/
│   └── data_contracts/
│
├── src/
│   └── gridpulse_data_pipeline/
│       ├── __init__.py
│       │
│       └── ingestion/
│           ├── __init__.py
│           │
│           └── sources/
│               ├── __init__.py
│               │
│               ├── open_meteo/
│               │   ├── config.py
│               │   ├── client.py
│               │   ├── grid.py
│               │   ├── mapping.py
│               │   ├── pipeline.py
│               │   ├── validation.py
│               │   └── serialization.py
│               │
│               └── smard/
│
├── tests/
│   └── ingestion/
│       └── sources/
│           └── open_meteo/
│               ├── test_client.py
│               ├── test_grid.py
│               ├── test_mapping.py
│               ├── test_pipeline.py
│               ├── test_serialization.py
│               └── test_validation.py
│
├── .gitignore
├── .python-version
├── LICENSE
├── pyproject.toml
├── uv.lock
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.13 or later.
- [uv](https://docs.astral.sh/uv/) for Python environment and dependency management.
- Internet access for requests to the Open-Meteo Archive API.

### 1. Clone the repository

```bash
git clone https://github.com/oluwakemisola7350/gridpulse-data-pipeline.git

cd gridpulse-data-pipeline
```

### 2. Install project dependencies

```bash
uv sync --dev
```

### 3. Run the Open-Meteo ingestion pipeline

From the repository root:

```bash
uv run python -c "from gridpulse_data_pipeline.ingestion.sources.open_meteo.pipeline import main; main()"
```

The current implementation retrieves weather data for the configured January 2025 extraction period and processes the Germany weather grid in batches.

**Note:** This execution currently performs API retrieval, validation, coordinate mapping, and distance calculations. It does not yet persist records to S3.

---

## Running the Tests

GridPulse uses pytest to test individual ingestion components and pipeline execution behavior.

Run the complete test suite:

```bash
uv run pytest -v
```

Run the Open-Meteo tests only:

```bash
uv run pytest tests/ingestion/sources/open_meteo/ -v
```

The current test suite covers:

- API parameter construction and response handling.
- HTTP and connection failures.
- Weather-grid loading and validation.
- Coordinate mapping and mapping failures.
- Haversine distance calculations.
- Weather measurement and timestamp validation.
- Successful JSONL serialization.
- Individual serialization failure isolation.
- Mismatched API response and mapping counts.
- Pipeline execution order, batch handling, and failure propagation.

**Latest recorded local test result: 54 passed.**

The tests use synthetic inputs and mocked external requests where appropriate, allowing important ingestion behavior to be tested without depending on live API responses.

---

## Planned Architecture and Roadmap

GridPulse is being developed incrementally. The following roadmap describes the intended progression beyond the currently implemented Open-Meteo ingestion foundation.

### Phase 1 — Ingestion foundation

- [x] Establish the Germany weather reference grid.
- [x] Implement Open-Meteo API request construction.
- [x] Implement batched weather retrieval.
- [x] Implement weather-grid validation.
- [x] Implement weather measurement validation.
- [x] Implement coordinate mapping.
- [x] Implement Haversine distance calculations.
- [x] Implement JSONL serialization.
- [x] Add automated tests for implemented components.
- [ ] Integrate serialization into the main ingestion pipeline.

### Phase 2 — Raw data storage and ingestion reliability

- [ ] Implement Amazon S3 raw-data storage.
- [ ] Organize raw weather and electricity datasets.
- [ ] Implement deterministic object naming and overwrite behavior.
- [ ] Implement failure manifests.
- [ ] Add upload-failure handling and recovery behavior.
- [ ] Extend ingestion to electricity data sources.

### Phase 3 — AWS lakehouse processing

- [ ] Implement AWS Glue processing jobs.
- [ ] Establish the Apache Iceberg table structure.
- [ ] Configure the AWS Glue Data Catalog.
- [ ] Develop Bronze, Silver, and Gold data layers.
- [ ] Introduce data-quality checks and incremental processing.

### Phase 4 — Analytical platform

- [ ] Integrate Snowflake.
- [ ] Implement dbt Core transformations.
- [ ] Develop analytical models for weather and electricity-system data.
- [ ] Add model and data-quality tests.

### Phase 5 — Operationalization

- [ ] Introduce scheduled ingestion with Amazon EventBridge.
- [ ] Implement AWS Lambda triggers.
- [ ] Add CloudWatch operational monitoring.
- [ ] Configure SNS failure notifications.
- [ ] Improve operational recovery and observability.

The roadmap will evolve as implementation decisions are validated.

---

## Current Limitations

The repository represents an active development project, not a completed production deployment.

At the current stage:

- Open-Meteo is the implemented external data source.
- The extraction configuration is limited to January 2025 for development.
- The main pipeline does not yet persist data to S3.
- JSONL serialization is implemented separately but is not yet integrated into the main execution flow.
- Electricity-source ingestion has not yet been implemented.
- AWS Glue, Iceberg, Snowflake, and dbt processing are planned stages.
- Cloud orchestration and operational monitoring are not yet deployed.

These limitations are intentionally documented so that the implementation status remains transparent.

---

## License

This project is licensed under the [MIT License](LICENSE).

