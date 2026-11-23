# MTA Subway Hourly Ridership: Data Source and Extraction Log

## 1. Dataset Provenance and Authority

- **Dataset Title:** MTA Subway Hourly Ridership: 2020–2024
- **Publisher:** Metropolitan Transportation Authority (MTA) / State of New York
- **Open Data Catalog ID:** `wujg-7c2s`
- **Authoritative Portal URL:** [data.ny.gov MTA Subway Hourly Ridership](https://data.ny.gov/Transportation/MTA-Subway-Hourly-Ridership-2020-2024/wujg-7c2s/about_data)
- **SODA API Endpoint:** `https://data.ny.gov/resource/wujg-7c2s.json`
- **Official Bulk CSV Download:** `https://data.ny.gov/api/views/wujg-7c2s/rows.csv?accessType=DOWNLOAD`
- **Extraction Execution Timestamp:** 2026-11-23 07:05:00 UTC
- **Extraction Architecture:** Socrata Open Data API (SODA 2.0) with chunked pagination, exponential backoff, checkpointing, and Parquet caching

## 2. Ingestion Scope & Operational Parameters

- **Extraction Filter Scope:** Multi-year longitudinal cross-section (2020-2024 across key recovery and payment evolution milestones)
- **Temporal Range Captured:** `2020-03-01T00:00:00.000` to `2024-10-01T07:00:00.000`
- **Total Records Ingested:** 140,000
- **Unique Station Complexes Identified:** 428
- **Boroughs Represented:** Manhattan, Brooklyn, Bronx, Queens, Staten Island
- **Pipeline Execution Time:** 103.52 seconds
- **Throughput Rate:** 1,352 rows/second

## 3. Schema Verification & Column Metadata

All 12 authoritative source columns were validated against MTA specification:

| Column Name | Source Type | Semantic Role | Sample Value |
| :--- | :--- | :--- | :--- |
| `transit_timestamp` | Timestamp (ISO8601) | Temporal event timestamp in NY local time | `2024-03-01T08:00:00.000` |
| `transit_mode` | String | Transportation mode identifier | `subway` |
| `station_complex_id` | String / Integer | Unique complex identifier assigned by MTA | `625` |
| `station_complex` | String | Human-readable subway station complex name | `Delancey St (F)/Essex St (J,M,Z)` |
| `borough` | String | NYC Borough (Manhattan, Brooklyn, Queens, Bronx, Staten Island) | `Manhattan` |
| `payment_method` | String | Fare payment system (omny, metrocard) | `omny` |
| `fare_class_category`| String | Fare classification category (Full Fare, Senior, Student, etc.) | `MetroCard - Full Fare` |
| `ridership` | Numeric (Float/Int) | Total entry count through turnstiles/gates | `124.0` |
| `transfers` | Numeric (Float/Int) | Sub-count of entries that are transfers (included in ridership) | `18.0` |
| `latitude` | Float | WGS84 Geographic latitude coordinate | `40.718613` |
| `longitude` | Float | WGS84 Geographic longitude coordinate | `-73.987434` |
| `georeference` | GeoJSON / Point | Structured geospatial point object | `Point (-73.987434, 40.718613)` |

## 4. Key Business Rules Validated

1. **Transfer Inclusion Rule:** `transfers` represents the count of transfer events that are *already incorporated* inside `ridership`. Under no circumstances should `Total Passengers` be computed as `ridership + transfers`.
2. **Grain Specification:** The atomic grain is one record per `(transit_timestamp, station_complex_id, payment_method, fare_class_category)`.
3. **Non-Negativity Constraint:** Ridership and transfers measures must be non-negative (>= 0).
4. **Coordinate Bounds:** Latitudes must reside in `[40.40, 41.00]` and longitudes in `[-74.30, -73.60]` for valid NYC transit locations.
