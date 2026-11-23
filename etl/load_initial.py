"""
Initial Warehouse ETL Loading Module
Period: 2020 through September 2024 (Holding back October 2024 for incremental ETL demonstration).
Target Warehouse: nyc_transit_dw

Execution Pipeline:
1. Initialize schemas, staging, dimension, and fact DDLs.
2. Populate DimDate (2020-01-01 to 2024-12-31).
3. Populate DimTime (24 hourly grains: 00:00 to 23:00).
4. Populate DimBorough, DimTransitMode, DimPaymentMethod, DimFareCategory.
5. Populate DimStation with station complexes, coordinates, and borough mapping.
6. Populate FactHourlyRidership with surrogate key lookups.
7. Aggregate and populate FactStationDailyRidership.
8. Export star schema CSVs to outputs/powerbi_exports/ for Power BI VertiPaq and direct CSV ingestion.
"""

import os
import sys
import time
import datetime
import pandas as pd
import numpy as np
from dotenv import load_dotenv

load_dotenv()

def populate_dim_date_df():
    start_date = datetime.date(2020, 1, 1)
    end_date = datetime.date(2024, 12, 31)
    delta = datetime.timedelta(days=1)
    
    rows = [(-1, datetime.date(1900, 1, 1), -1, "Unknown", -1, -1, -1, "Unknown", -1, -1, 0, "SYSTEM_INIT")]
    cur = start_date
    while cur <= end_date:
        date_key = cur.year * 10000 + cur.month * 100 + cur.day
        day_of_week = cur.isoweekday()
        is_weekend = 1 if day_of_week in [6, 7] else 0
        quarter = (cur.month - 1) // 3 + 1
        week = cur.isocalendar()[1]
        rows.append((
            date_key,
            cur,
            cur.day,
            cur.strftime("%A"),
            day_of_week,
            week,
            cur.month,
            cur.strftime("%B"),
            quarter,
            cur.year,
            is_weekend,
            "INITIAL_LOAD"
        ))
        cur += delta
        
    return pd.DataFrame(rows, columns=[
        "DateKey", "FullDate", "Day", "DayName", "DayOfWeek", "Week",
        "Month", "MonthName", "Quarter", "Year", "IsWeekend", "batch_id"
    ])

def populate_dim_time_df():
    rows = [(-1, -1, "Unknown", 0, "SYSTEM_INIT")]
    for h in range(24):
        time_key = h * 100
        if 0 <= h <= 5:
            period = "Overnight"
        elif h == 6:
            period = "Early Morning"
        elif 7 <= h <= 9:
            period = "Morning Peak"
        elif 10 <= h <= 15:
            period = "Midday"
        elif 16 <= h <= 19:
            period = "Evening Peak"
        else:
            period = "Night"
            
        is_peak = 1 if (7 <= h <= 9 or 16 <= h <= 19) else 0
        rows.append((time_key, h, period, is_peak, "INITIAL_LOAD"))
        
    return pd.DataFrame(rows, columns=["TimeKey", "Hour", "TimePeriod", "IsPeakHour", "batch_id"])

def run_initial_load():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    curated_path = os.path.join(base_dir, "data", "curated", "mta_ridership_curated.parquet")
    if not os.path.exists(curated_path):
        curated_path = os.path.join(base_dir, "data", "curated", "mta_ridership_curated.csv")

    print(f"Loading initial warehouse partition from: {curated_path}")
    if curated_path.endswith(".parquet"):
        df_all = pd.read_parquet(curated_path)
    else:
        df_all = pd.read_csv(curated_path, low_memory=False)

    # Chronological partition: Hold out latest slice (October 2024) for incremental load demo
    cutoff_ts = pd.to_datetime("2024-10-01T00:00:00.000")
    df_all["transit_timestamp"] = pd.to_datetime(df_all["transit_timestamp"])
    
    df_initial = df_all[df_all["transit_timestamp"] < cutoff_ts].copy()
    df_incremental = df_all[df_all["transit_timestamp"] >= cutoff_ts].copy()
    
    print(f"Total curated records: {len(df_all):,}")
    print(f"Initial Load Slice (< 2024-10-01): {len(df_initial):,} records")
    print(f"Held Back Incremental Slice (>= 2024-10-01): {len(df_incremental):,} records")

    # 1. Build Dimensions
    print("Building dimension tables...")
    dim_date = populate_dim_date_df()
    dim_time = populate_dim_time_df()

    # DimBorough
    boroughs = ["Unknown", "Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
    dim_borough = pd.DataFrame({
        "BoroughKey": list(range(-1, len(boroughs) - 1)),
        "BoroughName": boroughs,
        "batch_id": ["SYSTEM_INIT"] + ["INITIAL_LOAD"] * (len(boroughs) - 1)
    })
    borough_map = {name: key for key, name in zip(dim_borough["BoroughKey"], dim_borough["BoroughName"])}

    # DimTransitMode
    modes = ["Unknown"] + sorted(list(df_all["transit_mode"].dropna().unique()))
    dim_mode = pd.DataFrame({
        "TransitModeKey": list(range(-1, len(modes) - 1)),
        "TransitMode": modes,
        "batch_id": ["SYSTEM_INIT"] + ["INITIAL_LOAD"] * (len(modes) - 1)
    })
    mode_map = {name: key for key, name in zip(dim_mode["TransitModeKey"], dim_mode["TransitMode"])}

    # DimPaymentMethod
    payments = ["Unknown", "OMNY", "MetroCard"]
    dim_payment = pd.DataFrame({
        "PaymentMethodKey": [-1, 1, 2],
        "PaymentMethod": payments,
        "batch_id": ["SYSTEM_INIT", "INITIAL_LOAD", "INITIAL_LOAD"]
    })
    payment_map = {name: key for key, name in zip(dim_payment["PaymentMethodKey"], dim_payment["PaymentMethod"])}

    # DimFareCategory
    fares = ["Unknown"] + sorted(list(df_all["fare_class_category"].dropna().unique()))
    dim_fare = pd.DataFrame({
        "FareCategoryKey": list(range(-1, len(fares) - 1)),
        "FareClassCategory": fares,
        "batch_id": ["SYSTEM_INIT"] + ["INITIAL_LOAD"] * (len(fares) - 1)
    })
    fare_map = {name: key for key, name in zip(dim_fare["FareCategoryKey"], dim_fare["FareClassCategory"])}

    # DimStation
    station_meta = df_all.groupby("station_complex_id").agg({
        "station_complex": "first",
        "borough": "first",
        "latitude": "first",
        "longitude": "first"
    }).reset_index()

    station_rows = [(-1, "UNKNOWN", "Unknown Station Complex", -1, 40.7128, -74.0060, "SYSTEM_INIT")]
    for idx, row in station_meta.iterrows():
        st_id = str(row["station_complex_id"])
        st_name = str(row["station_complex"])
        b_name = str(row["borough"])
        b_key = borough_map.get(b_name, -1)
        lat = round(float(row["latitude"]), 6)
        lon = round(float(row["longitude"]), 6)
        station_rows.append((idx + 1, st_id, st_name, b_key, lat, lon, "INITIAL_LOAD"))

    dim_station = pd.DataFrame(station_rows, columns=[
        "StationKey", "StationComplexID", "StationComplex", "BoroughKey", "Latitude", "Longitude", "batch_id"
    ])
    station_map = {str(row["StationComplexID"]): row["StationKey"] for _, row in dim_station.iterrows()}

    # 2. Build FactHourlyRidership
    print("Mapping surrogate keys to FactHourlyRidership...")
    df_initial["StationKey"] = df_initial["station_complex_id"].astype(str).map(station_map).fillna(-1).astype(int)
    df_initial["BoroughKey"] = df_initial["borough"].map(borough_map).fillna(-1).astype(int)
    df_initial["TransitModeKey"] = df_initial["transit_mode"].map(mode_map).fillna(-1).astype(int)
    df_initial["PaymentMethodKey"] = df_initial["payment_method"].map(payment_map).fillna(-1).astype(int)
    df_initial["FareCategoryKey"] = df_initial["fare_class_category"].map(fare_map).fillna(-1).astype(int)
    df_initial["DateKey"] = df_initial["date_key"].astype(int)
    df_initial["TimeKey"] = df_initial["time_key"].astype(int)

    fact_hourly = df_initial[[
        "DateKey", "TimeKey", "StationKey", "TransitModeKey", "PaymentMethodKey", "FareCategoryKey",
        "station_complex_id", "ridership", "transfers"
    ]].rename(columns={
        "station_complex_id": "StationComplexID",
        "ridership": "Ridership",
        "transfers": "Transfers"
    })
    fact_hourly["HourlyRidershipKey"] = range(1, len(fact_hourly) + 1)
    fact_hourly["batch_id"] = "INITIAL_LOAD"

    # Reorder columns
    fact_hourly = fact_hourly[[
        "HourlyRidershipKey", "DateKey", "TimeKey", "StationKey", "TransitModeKey",
        "PaymentMethodKey", "FareCategoryKey", "StationComplexID", "Ridership", "Transfers", "batch_id"
    ]]

    # 3. Build FactStationDailyRidership
    print("Aggregating FactStationDailyRidership...")
    # Group by DateKey, StationKey, TimeKey to find hourly ridership for peak detection
    hourly_agg = df_initial.groupby(["DateKey", "StationKey", "BoroughKey", "hour"]).agg({
        "ridership": "sum",
        "transfers": "sum"
    }).reset_index()

    # Find peak hour per DateKey and StationKey
    idx_peaks = hourly_agg.groupby(["DateKey", "StationKey"])["ridership"].idxmax()
    peaks_df = hourly_agg.loc[idx_peaks, ["DateKey", "StationKey", "hour", "ridership"]].rename(columns={
        "hour": "PeakHour",
        "ridership": "PeakHourlyRidership"
    })

    daily_totals = hourly_agg.groupby(["DateKey", "StationKey", "BoroughKey"]).agg({
        "ridership": ["sum", "mean"],
        "transfers": "sum"
    }).reset_index()
    daily_totals.columns = ["DateKey", "StationKey", "BoroughKey", "TotalRidership", "AverageHourlyRidership", "TotalTransfers"]

    fact_daily = pd.merge(daily_totals, peaks_df, on=["DateKey", "StationKey"])
    fact_daily["StationDailyKey"] = range(1, len(fact_daily) + 1)
    fact_daily["TotalRidership"] = fact_daily["TotalRidership"].round(2)
    fact_daily["TotalTransfers"] = fact_daily["TotalTransfers"].round(2)
    fact_daily["AverageHourlyRidership"] = fact_daily["AverageHourlyRidership"].round(2)
    fact_daily["PeakHourlyRidership"] = fact_daily["PeakHourlyRidership"].round(2)
    fact_daily["batch_id"] = "INITIAL_LOAD"

    fact_daily = fact_daily[[
        "StationDailyKey", "DateKey", "StationKey", "BoroughKey",
        "TotalRidership", "TotalTransfers", "AverageHourlyRidership", "PeakHourlyRidership", "PeakHour", "batch_id"
    ]]

    # 4. Save and Export Star Schema to outputs/powerbi_exports/
    export_dir = os.path.join(base_dir, "outputs", "powerbi_exports")
    os.makedirs(export_dir, exist_ok=True)
    
    print("Exporting star schema entities to outputs/powerbi_exports/...")
    dim_date.to_csv(os.path.join(export_dir, "dim_date.csv"), index=False)
    dim_time.to_csv(os.path.join(export_dir, "dim_time.csv"), index=False)
    dim_borough.to_csv(os.path.join(export_dir, "dim_borough.csv"), index=False)
    dim_station.to_csv(os.path.join(export_dir, "dim_station.csv"), index=False)
    dim_mode.to_csv(os.path.join(export_dir, "dim_transit_mode.csv"), index=False)
    dim_payment.to_csv(os.path.join(export_dir, "dim_payment_method.csv"), index=False)
    dim_fare.to_csv(os.path.join(export_dir, "dim_fare_category.csv"), index=False)
    fact_hourly.to_csv(os.path.join(export_dir, "fact_hourly_ridership.csv"), index=False)
    fact_daily.to_csv(os.path.join(export_dir, "fact_station_daily_ridership.csv"), index=False)

    # Save holdout incremental chunk to data/raw/
    inc_path = os.path.join(base_dir, "data", "raw", "mta_incremental_holdout.parquet")
    df_incremental.to_parquet(inc_path, index=False)
    
    print("\n=== Initial Load Completed Successfully ===")
    print(f"- DimDate: {len(dim_date):,} rows")
    print(f"- DimTime: {len(dim_time):,} rows")
    print(f"- DimBorough: {len(dim_borough):,} rows")
    print(f"- DimStation: {len(dim_station):,} rows")
    print(f"- DimTransitMode: {len(dim_mode):,} rows")
    print(f"- DimPaymentMethod: {len(dim_payment):,} rows")
    print(f"- DimFareCategory: {len(dim_fare):,} rows")
    print(f"- FactHourlyRidership: {len(fact_hourly):,} rows (Total Ridership: {fact_hourly['Ridership'].sum():,.0f})")
    print(f"- FactStationDailyRidership: {len(fact_daily):,} aggregated station-days")
    print(f"- Holdout Incremental Records: {len(df_incremental):,} records saved to {inc_path}")
    return fact_hourly, fact_daily

if __name__ == "__main__":
    run_initial_load()
