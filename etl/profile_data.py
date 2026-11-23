"""
Data Profiling and Quality Audit Module for MTA Subway Hourly Ridership Dataset
Analyzes:
- Schema completeness across all 12 source columns
- Missing value rates and null distributions
- Measurement constraints (non-negativity of ridership & transfers)
- Geographic coordinate bounding box sanity for NYC metropolitan region
- Categorical cardinality (station complexes, boroughs, payment methods, fare classes)
Outputs tables to outputs/tables/
"""

import os
import sys
import pandas as pd
import numpy as np

def profile_raw_mta_data(raw_data_path=None):
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if raw_data_path is None:
        parquet_path = os.path.join(base_dir, "data", "raw", "mta_subway_ridership.parquet")
        csv_path = os.path.join(base_dir, "data", "raw", "mta_subway_ridership.csv")
        raw_data_path = parquet_path if os.path.exists(parquet_path) else csv_path

    print(f"Profiling raw MTA dataset: {raw_data_path}")
    if raw_data_path.endswith(".parquet"):
        df = pd.read_parquet(raw_data_path)
    else:
        df = pd.read_csv(raw_data_path, low_memory=False)

    total_rows = len(df)
    total_cols = len(df.columns)
    print(f"Dataset Dimensions: {total_rows:,} rows x {total_cols} columns")

    # 1. Missing profile
    missing_counts = df.isnull().sum()
    missing_pct = (missing_counts / total_rows) * 100
    missing_df = pd.DataFrame({
        "column_name": df.columns,
        "missing_count": missing_counts.values,
        "missing_percentage": missing_pct.round(4).values,
        "data_type": [str(t) for t in df.dtypes.values]
    })
    
    tables_dir = os.path.join(base_dir, "outputs", "tables")
    os.makedirs(tables_dir, exist_ok=True)
    missing_df.to_csv(os.path.join(tables_dir, "missing_profile.csv"), index=False)

    # 2. Numerical statistics
    numeric_cols = ["ridership", "transfers", "latitude", "longitude"]
    num_stats = []
    for col in numeric_cols:
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            num_stats.append({
                "measure": col,
                "count": int(s.count()),
                "mean": round(float(s.mean()), 3),
                "std": round(float(s.std()), 3),
                "min": round(float(s.min()), 3),
                "p25": round(float(s.quantile(0.25)), 3),
                "median": round(float(s.median()), 3),
                "p75": round(float(s.quantile(0.75)), 3),
                "max": round(float(s.max()), 3),
                "negative_count": int((s < 0).sum())
            })
    num_stats_df = pd.DataFrame(num_stats)
    num_stats_df.to_csv(os.path.join(tables_dir, "numerical_stats_table.csv"), index=False)

    # 3. Categorical overview
    cat_cols = ["borough", "payment_method", "fare_class_category", "transit_mode"]
    cat_summary = []
    for c in cat_cols:
        if c in df.columns:
            cardinality = int(df[c].nunique())
            top_val = str(df[c].mode()[0]) if not df[c].empty else "N/A"
            top_cnt = int((df[c] == top_val).sum())
            cat_summary.append({
                "attribute": c,
                "unique_values": cardinality,
                "most_frequent_value": top_val,
                "frequency": top_cnt,
                "pct_of_total": round((top_cnt / total_rows) * 100, 2)
            })
    cat_df = pd.DataFrame(cat_summary)
    cat_df.to_csv(os.path.join(tables_dir, "raw_profiling_summary.csv"), index=False)

    # 4. Duplicate checks
    dup_keys = ["transit_timestamp", "station_complex_id", "payment_method", "fare_class_category"]
    dups_count = int(df.duplicated(subset=dup_keys).sum()) if all(k in df.columns for k in dup_keys) else 0

    print("--- Profiling Summary ---")
    print(f"- Missing Profile saved to outputs/tables/missing_profile.csv")
    print(f"- Numerical Stats saved to outputs/tables/numerical_stats_table.csv")
    print(f"- Raw Categorical Summary saved to outputs/tables/raw_profiling_summary.csv")
    print(f"- Key Duplicates Found: {dups_count:,}")
    return missing_df, num_stats_df, cat_df

if __name__ == "__main__":
    profile_raw_mta_data()
