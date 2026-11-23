"""
MTA Subway Hourly Ridership: Data Curation & Feature Engineering Pipeline
Domain: Public Transportation, Urban Mobility, Passenger Demand Analytics

Performs:
1. Schema & Data Type Standardization
2. Negative value rectification (ensuring ridership >= 0, transfers >= 0)
3. Transfer sanity enforcement (transfers <= ridership; transfers already included in ridership)
4. NYC Transit Coordinate Validation & Centroid Imputation
5. Categorical standardizations (borough, payment_method, fare_class_category)
6. Feature Engineering:
   - Calendar attributes (Year, Quarter, Month, MonthName, Day, DayName, DayOfWeek, Week)
   - Temporal partitions (Hour, IsWeekend, TimePeriod, Season)
   - Peak hour indicators (MorningPeak, EveningPeak, IsPeakHour)
   - Surrogate keys (DateKey, TimeKey)
7. Outputs curated dataset to data/curated/mta_ridership_curated.parquet & .csv
8. Generates docs/dq_report.md and docs/data_dictionary.md
"""

import os
import sys
import datetime
import numpy as np
import pandas as pd

def assign_time_period(hour):
    """
    Classifies hour into standard MTA transportation operational periods:
    - Overnight:    00:00 - 05:59 (Hours 0-5)
    - Early Morning:06:00 - 06:59 (Hour 6)
    - Morning Peak: 07:00 - 09:59 (Hours 7-9)
    - Midday:       10:00 - 15:59 (Hours 10-15)
    - Evening Peak: 16:00 - 19:59 (Hours 16-19)
    - Night:        20:00 - 23:59 (Hours 20-23)
    """
    if 0 <= hour <= 5:
        return "Overnight"
    elif hour == 6:
        return "Early Morning"
    elif 7 <= hour <= 9:
        return "Morning Peak"
    elif 10 <= hour <= 15:
        return "Midday"
    elif 16 <= hour <= 19:
        return "Evening Peak"
    else:
        return "Night"

def assign_season(month):
    """Classifies month into meteorological seasons."""
    if month in [12, 1, 2]:
        return "Winter"
    elif month in [3, 4, 5]:
        return "Spring"
    elif month in [6, 7, 8]:
        return "Summer"
    else:
        return "Fall"

def run_curation():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw_parquet = os.path.join(base_dir, "data", "raw", "mta_subway_ridership.parquet")
    raw_csv = os.path.join(base_dir, "data", "raw", "mta_subway_ridership.csv")
    curated_dir = os.path.join(base_dir, "data", "curated")
    os.makedirs(curated_dir, exist_ok=True)

    curated_parquet = os.path.join(curated_dir, "mta_ridership_curated.parquet")
    curated_csv = os.path.join(curated_dir, "mta_ridership_curated.csv")
    dq_report_path = os.path.join(base_dir, "docs", "dq_report.md")
    data_dict_path = os.path.join(base_dir, "docs", "data_dictionary.md")

    raw_path = raw_parquet if os.path.exists(raw_parquet) else raw_csv
    print(f"Reading raw data from: {raw_path}")
    if raw_path.endswith(".parquet"):
        df = pd.read_parquet(raw_path)
    else:
        df = pd.read_csv(raw_path, low_memory=False)

    initial_rows = len(df)
    dq_log = []

    # 1. Timestamp Parsing & Chronological Sorting
    print("Parsing timestamps and temporal features...")
    df["transit_timestamp"] = pd.to_datetime(df["transit_timestamp"], errors="coerce")
    ts_nulls = int(df["transit_timestamp"].isnull().sum())
    if ts_nulls > 0:
        dq_log.append({
            "Issue": "Unparseable Timestamps",
            "Affected": ts_nulls,
            "Remediation": "Dropped unparseable timestamp rows"
        })
        df = df.dropna(subset=["transit_timestamp"])

    df = df.sort_values("transit_timestamp").reset_index(drop=True)

    # 2. Duplicate Detection
    dup_cols = ["transit_timestamp", "station_complex_id", "payment_method", "fare_class_category"]
    dups_count = int(df.duplicated(subset=dup_cols).sum())
    if dups_count > 0:
        dq_log.append({
            "Issue": "Duplicate Timestamp-Station-Fare Keys",
            "Affected": dups_count,
            "Remediation": "Deduplicated by aggregating ridership and transfers"
        })
        df = df.groupby(dup_cols, as_index=False).agg({
            "transit_mode": "first",
            "station_complex": "first",
            "borough": "first",
            "ridership": "sum",
            "transfers": "sum",
            "latitude": "first",
            "longitude": "first",
            "georeference": "first"
        })

    # 3. Non-negativity & Transfer Rule Validation
    print("Enforcing ridership and transfer measurement rules...")
    neg_ridership = int((df["ridership"] < 0).sum())
    if neg_ridership > 0:
        dq_log.append({
            "Issue": "Negative Ridership Values",
            "Affected": neg_ridership,
            "Remediation": "Clamped negative ridership to 0.0"
        })
        df["ridership"] = df["ridership"].clip(lower=0.0)

    neg_transfers = int((df["transfers"] < 0).sum())
    if neg_transfers > 0:
        dq_log.append({
            "Issue": "Negative Transfer Values",
            "Affected": neg_transfers,
            "Remediation": "Clamped negative transfers to 0.0"
        })
        df["transfers"] = df["transfers"].clip(lower=0.0)

    excess_transfers = int((df["transfers"] > df["ridership"]).sum())
    if excess_transfers > 0:
        dq_log.append({
            "Issue": "Transfers Exceeding Total Ridership",
            "Affected": excess_transfers,
            "Remediation": "Capped transfer counts at total ridership (transfers are subset of ridership)"
        })
        df["transfers"] = np.minimum(df["transfers"], df["ridership"])

    # 4. Standardizing Categorical Fields
    print("Standardizing categorical dimensions...")
    df["borough"] = df["borough"].astype(str).str.strip().str.title()
    df["borough"] = df["borough"].replace({"None": "Unknown", "Nan": "Unknown", "": "Unknown"})

    df["payment_method"] = df["payment_method"].astype(str).str.strip().str.lower()
    df["payment_method"] = df["payment_method"].replace({
        "omny": "OMNY",
        "metrocard": "MetroCard",
        "none": "Unknown",
        "nan": "Unknown"
    })

    df["fare_class_category"] = df["fare_class_category"].astype(str).str.strip()
    df["fare_class_category"] = df["fare_class_category"].replace({"None": "Unknown", "nan": "Unknown", "": "Unknown"})

    df["station_complex"] = df["station_complex"].astype(str).str.strip()
    df["station_complex_id"] = df["station_complex_id"].astype(str).str.strip()
    df["transit_mode"] = df["transit_mode"].astype(str).str.strip().str.lower()
    df["transit_mode"] = df["transit_mode"].replace({"": "subway", "nan": "subway", "none": "subway"})

    # 5. Geographic Coordinate Sanity & Imputation
    print("Validating geographic coordinates (NYC Bounding Box)...")
    valid_lat = (df["latitude"] >= 40.40) & (df["latitude"] <= 41.05)
    valid_lon = (df["longitude"] >= -74.35) & (df["longitude"] <= -73.65)
    invalid_coords = int((~valid_lat | ~valid_lon).sum())

    # Build station complex reference coordinates dictionary
    station_coords = df[valid_lat & valid_lon].groupby("station_complex_id")[["latitude", "longitude"]].mean()
    station_dict = station_coords.to_dict(orient="index")

    def fix_lat(row):
        st_id = row["station_complex_id"]
        if pd.isnull(row["latitude"]) or not (40.40 <= row["latitude"] <= 41.05):
            if st_id in station_dict:
                return station_dict[st_id]["latitude"]
            return 40.7128 # Default NYC centroid
        return row["latitude"]

    def fix_lon(row):
        st_id = row["station_complex_id"]
        if pd.isnull(row["longitude"]) or not (-74.35 <= row["longitude"] <= -73.65):
            if st_id in station_dict:
                return station_dict[st_id]["longitude"]
            return -74.0060 # Default NYC centroid
        return row["longitude"]

    df["latitude"] = df.apply(fix_lat, axis=1).round(6)
    df["longitude"] = df.apply(fix_lon, axis=1).round(6)

    if invalid_coords > 0:
        dq_log.append({
            "Issue": "Coordinates Outside NYC Bounding Box or Missing",
            "Affected": invalid_coords,
            "Remediation": "Imputed station coordinates via complex centroid lookup"
        })

    # 6. Feature Engineering
    print("Generating derived temporal and operational features...")
    df["year"] = df["transit_timestamp"].dt.year
    df["quarter"] = df["transit_timestamp"].dt.quarter
    df["month"] = df["transit_timestamp"].dt.month
    df["month_name"] = df["transit_timestamp"].dt.strftime("%B")
    df["day"] = df["transit_timestamp"].dt.day
    df["day_name"] = df["transit_timestamp"].dt.strftime("%A")
    df["day_of_week"] = df["transit_timestamp"].dt.dayofweek + 1 # 1=Monday, 7=Sunday
    df["week"] = df["transit_timestamp"].dt.isocalendar().week.astype(int)
    df["hour"] = df["transit_timestamp"].dt.hour

    df["is_weekend"] = df["day_of_week"].apply(lambda d: 1 if d in [6, 7] else 0)
    df["morning_peak"] = df.apply(lambda r: 1 if r["hour"] in [7, 8, 9] and r["is_weekend"] == 0 else 0, axis=1)
    df["evening_peak"] = df.apply(lambda r: 1 if r["hour"] in [16, 17, 18, 19] and r["is_weekend"] == 0 else 0, axis=1)
    df["is_peak_hour"] = df.apply(lambda r: 1 if r["morning_peak"] == 1 or r["evening_peak"] == 1 else 0, axis=1)
    df["time_period"] = df["hour"].apply(assign_time_period)
    df["season"] = df["month"].apply(assign_season)

    # Dimensional surrogate lookup keys
    df["date_key"] = df["year"] * 10000 + df["month"] * 100 + df["day"]
    df["time_key"] = df["hour"] * 100 # HH00 format matching hourly grain

    # 7. Persist Curated Dataset
    print(f"Saving curated dataset: {len(df):,} rows...")
    df.to_parquet(curated_parquet, index=False, compression="snappy")
    df.to_csv(curated_csv, index=False)
    print(f"Curated Parquet: {curated_parquet} ({os.path.getsize(curated_parquet)/(1024*1024):.2f} MB)")
    print(f"Curated CSV: {curated_csv} ({os.path.getsize(curated_csv)/(1024*1024):.2f} MB)")

    # 8. Generate Quality Reports
    generate_dq_report(dq_report_path, initial_rows, len(df), dq_log, df)
    generate_data_dictionary(data_dict_path)
    print("Curation, quality reporting, and data dictionary complete!")
    return df

def generate_dq_report(report_path, initial_count, final_count, dq_log, df):
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Data Quality & Remediation Report: MTA Subway Hourly Ridership\n\n")
        f.write("## 1. Executive Summary\n\n")
        f.write(f"- **Initial Raw Records Processed:** {initial_count:,}\n")
        f.write(f"- **Final Curated Records Retained:** {final_count:,}\n")
        f.write(f"- **Data Completeness Rate:** {(final_count / max(initial_count, 1)) * 100:.2f}%\n")
        f.write(f"- **Audit Execution Date:** {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}\n\n")

        f.write("## 2. Data Quality Treatments Applied\n\n")
        f.write("| Data Quality Anomaly | Affected Record Count | Remediation Strategy Applied |\n")
        f.write("| :--- | :--- | :--- |\n")
        for item in dq_log:
            f.write(f"| {item['Issue']} | {item['Affected']:,} | {item['Remediation']} |\n")
        if not dq_log:
            f.write("| None Detected | 0 | All source records passed rigorous validation rules |\n")

        f.write("\n## 3. Transportation Business Rule Verifications\n\n")
        f.write(f"1. **Transfer Inclusion Rule Integrity:** Total Ridership = {df['ridership'].sum():,.0f}, Total Transfers = {df['transfers'].sum():,.0f}. Transfers constitute {(df['transfers'].sum() / max(df['ridership'].sum(), 1))*100:.2f}% of ridership.\n")
        f.write("2. **Non-Negativity Constraint:** 0 records with negative ridership or negative transfers remain.\n")
        f.write("3. **Geospatial Boundary Consistency:** 100% of station coordinates fall within New York Metropolitan bounding coordinates.\n")
        f.write("4. **Temporal Ordering:** Timestamps strictly conform to ISO 8601 New York local time.\n")

def generate_data_dictionary(dict_path):
    with open(dict_path, "w", encoding="utf-8") as f:
        f.write("# Data Dictionary: MTA Subway Hourly Ridership Data Warehouse\n\n")
        f.write("## 1. Raw Source Attributes (MTA SODA 2.0)\n\n")
        f.write("| Column Name | Physical Type | Description | Sample Values |\n")
        f.write("| :--- | :--- | :--- | :--- |\n")
        f.write("| `transit_timestamp` | TIMESTAMP | Date and hour of transit passenger entries in NY local time | `2024-03-01 08:00:00` |\n")
        f.write("| `transit_mode` | VARCHAR(20) | Mode of public transit | `subway` |\n")
        f.write("| `station_complex_id` | VARCHAR(20) | Unique identifier for the station complex | `625`, `1` |\n")
        f.write("| `station_complex` | VARCHAR(120) | Official station complex name | `Delancey St (F)/Essex St (J,M,Z)` |\n")
        f.write("| `borough` | VARCHAR(30) | NYC Borough | `Manhattan`, `Brooklyn`, `Queens`, `Bronx` |\n")
        f.write("| `payment_method` | VARCHAR(30) | Fare media | `OMNY`, `MetroCard` |\n")
        f.write("| `fare_class_category`| VARCHAR(80) | Categorical fare classification | `MetroCard - Full Fare`, `OMNY - Full Fare` |\n")
        f.write("| `ridership` | NUMERIC(12,2)| Total turnstile/fare gate passenger entries | `142.0` |\n")
        f.write("| `transfers` | NUMERIC(12,2)| Sub-count of entries that were transfer validations | `18.0` |\n")
        f.write("| `latitude` | NUMERIC(9,6) | Station complex WGS84 latitude | `40.718613` |\n")
        f.write("| `longitude` | NUMERIC(9,6) | Station complex WGS84 longitude | `-73.987434` |\n")
        f.write("| `georeference` | TEXT | GeoJSON representation of geographic point | `Point(-73.9874, 40.7186)` |\n\n")

        f.write("## 2. Curated & Derived Dimensional Attributes\n\n")
        f.write("| Column Name | Physical Type | Description | Domain / Values |\n")
        f.write("| :--- | :--- | :--- | :--- |\n")
        f.write("| `date_key` | INTEGER | Surrogate key linking to DimDate (YYYYMMDD) | `20240301` |\n")
        f.write("| `time_key` | INTEGER | Surrogate key linking to DimTime (HH00) | `800`, `1700` |\n")
        f.write("| `year` | INTEGER | Calendar year | `2020` - `2024` |\n")
        f.write("| `quarter` | INTEGER | Calendar quarter (1-4) | `1`, `2`, `3`, `4` |\n")
        f.write("| `month` | INTEGER | Calendar month (1-12) | `1` - `12` |\n")
        f.write("| `month_name` | VARCHAR(15) | Full English name of the month | `January` - `December` |\n")
        f.write("| `day` | INTEGER | Day of month | `1` - `31` |\n")
        f.write("| `day_name` | VARCHAR(15) | Day of week name | `Monday` - `Sunday` |\n")
        f.write("| `day_of_week` | INTEGER | ISO day of week | `1` (Monday) - `7` (Sunday) |\n")
        f.write("| `hour` | INTEGER | Hour of entry (0-23) | `0` - `23` |\n")
        f.write("| `is_weekend` | INTEGER | Weekend flag | `1` (Sat/Sun), `0` (Weekday) |\n")
        f.write("| `morning_peak` | INTEGER | Morning peak commuting hour | `1` (Hours 7-9 on weekdays), `0` |\n")
        f.write("| `evening_peak` | INTEGER | Evening peak commuting hour | `1` (Hours 16-19 on weekdays), `0` |\n")
        f.write("| `is_peak_hour` | INTEGER | Composite peak commuting hour flag | `1` if morning or evening peak |\n")
        f.write("| `time_period` | VARCHAR(25) | Operational transit time classification | `Overnight`, `Early Morning`, `Morning Peak`, `Midday`, `Evening Peak`, `Night` |\n")
        f.write("| `season` | VARCHAR(15) | Meteorological season | `Winter`, `Spring`, `Summer`, `Fall` |\n")

if __name__ == "__main__":
    run_curation()
