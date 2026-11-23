# Data Dictionary: MTA Subway Hourly Ridership Data Warehouse

## 1. Raw Source Attributes (MTA SODA 2.0)

| Column Name | Physical Type | Description | Sample Values |
| :--- | :--- | :--- | :--- |
| `transit_timestamp` | TIMESTAMP | Date and hour of transit passenger entries in NY local time | `2024-03-01 08:00:00` |
| `transit_mode` | VARCHAR(20) | Mode of public transit | `subway` |
| `station_complex_id` | VARCHAR(20) | Unique identifier for the station complex | `625`, `1` |
| `station_complex` | VARCHAR(120) | Official station complex name | `Delancey St (F)/Essex St (J,M,Z)` |
| `borough` | VARCHAR(30) | NYC Borough | `Manhattan`, `Brooklyn`, `Queens`, `Bronx` |
| `payment_method` | VARCHAR(30) | Fare media | `OMNY`, `MetroCard` |
| `fare_class_category`| VARCHAR(80) | Categorical fare classification | `MetroCard - Full Fare`, `OMNY - Full Fare` |
| `ridership` | NUMERIC(12,2)| Total turnstile/fare gate passenger entries | `142.0` |
| `transfers` | NUMERIC(12,2)| Sub-count of entries that were transfer validations | `18.0` |
| `latitude` | NUMERIC(9,6) | Station complex WGS84 latitude | `40.718613` |
| `longitude` | NUMERIC(9,6) | Station complex WGS84 longitude | `-73.987434` |
| `georeference` | TEXT | GeoJSON representation of geographic point | `Point(-73.9874, 40.7186)` |

## 2. Curated & Derived Dimensional Attributes

| Column Name | Physical Type | Description | Domain / Values |
| :--- | :--- | :--- | :--- |
| `date_key` | INTEGER | Surrogate key linking to DimDate (YYYYMMDD) | `20240301` |
| `time_key` | INTEGER | Surrogate key linking to DimTime (HH00) | `800`, `1700` |
| `year` | INTEGER | Calendar year | `2020` - `2024` |
| `quarter` | INTEGER | Calendar quarter (1-4) | `1`, `2`, `3`, `4` |
| `month` | INTEGER | Calendar month (1-12) | `1` - `12` |
| `month_name` | VARCHAR(15) | Full English name of the month | `January` - `December` |
| `day` | INTEGER | Day of month | `1` - `31` |
| `day_name` | VARCHAR(15) | Day of week name | `Monday` - `Sunday` |
| `day_of_week` | INTEGER | ISO day of week | `1` (Monday) - `7` (Sunday) |
| `hour` | INTEGER | Hour of entry (0-23) | `0` - `23` |
| `is_weekend` | INTEGER | Weekend flag | `1` (Sat/Sun), `0` (Weekday) |
| `morning_peak` | INTEGER | Morning peak commuting hour | `1` (Hours 7-9 on weekdays), `0` |
| `evening_peak` | INTEGER | Evening peak commuting hour | `1` (Hours 16-19 on weekdays), `0` |
| `is_peak_hour` | INTEGER | Composite peak commuting hour flag | `1` if morning or evening peak |
| `time_period` | VARCHAR(25) | Operational transit time classification | `Overnight`, `Early Morning`, `Morning Peak`, `Midday`, `Evening Peak`, `Night` |
| `season` | VARCHAR(15) | Meteorological season | `Winter`, `Spring`, `Summer`, `Fall` |
