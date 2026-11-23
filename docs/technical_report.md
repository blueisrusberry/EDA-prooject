# NYC Transit Intelligence: MTA Subway Hourly Ridership Data Warehouse & Passenger Demand Analytics (2020–2024)
## Comprehensive Academic and Engineering Technical Report

**Project Title:** Public Transit & Subway Ridership Analytics  
**Subtitle:** MTA Subway Hourly Ridership Data Warehouse and Passenger-Demand Analytics (2020–2024)  
**Domain:** Public Transportation, Urban Mobility, Passenger Demand Analytics  
**Project Team / Authors:** Soham Chaudhary (PRN: `202401040320`), Ritesh Patil (PRN: `202401040314`)  
**Project Mentor:** Mrs. Shubhangi Kale  
**Dataset:** Metropolitan Transportation Authority (MTA) / New York State Open Data Portal (`wujg-7c2s`)  

---

## Abstract

This report presents the end-to-end engineering architecture, dimensional modeling, automated ETL pipeline, advanced OLAP analytical workloads, and predictive machine learning implementations for the **NYC Transit Intelligence** platform. Leveraging official records from the Metropolitan Transportation Authority (MTA) Subway Hourly Ridership dataset spanning 2020 through 2024, the project investigates urban passenger mobility dynamics across New York City. We design and implement a high-performance **Fact Constellation Data Warehouse** in PostgreSQL 16 and DuckDB, featuring conformed temporal, spatial, transit mode, and commercial fare dimensions. The platform processes raw turnstile entries, enforces non-negativity and transfer subset constraints, normalizes station coordinates, and executes partitioned incremental ingestion. Using strict chronological train-test splits, we deploy gradient boosting and random forest regressors for hourly demand forecasting (achieving $R^2 = 0.8318$), segment 428 station complexes into operational archetypes via $K$-Means clustering, and uncover market basket patterns among fare payment media. The warehouse directly powers a seven-page executive Streamlit analytics application and a Microsoft Fabric / Power BI PBIP tabular semantic model.

---

## 1. Introduction and Domain Context

The New York City Subway represents the backbone of urban transit in North America, operating 24 hours a day across 472 stations and serving millions of daily commuters. Over the 2020–2024 observation horizon, the transit network experienced monumental structural transitions:
1. **The COVID-19 Shock and Multi-Stage Recovery:** Ridership dropped precipitously during the March 2020 lockdowns, followed by progressive post-vaccine recovery and the establishment of a "new normal" characterized by hybrid work rhythms.
2. **Technological Modernization:** The rapid public adoption of the OMNY (One Metro New York) contactless tap-to-pay fare collection system, signaling the sunset of the magnetic-stripe MetroCard.
3. **Spatial and Diurnal Commuting Shifts:** Changing temporal demand curves, with altered morning and evening commuter rush hours and resilient off-peak and weekend leisure mobility.

Analyzing this ecosystem requires handling massive data volumes—the complete official dataset comprises over 120.8 million records across 12 attributes. This project builds a production-grade, reproducible data warehouse and machine learning infrastructure to extract actionable intelligence from these records.

---

## 2. Dataset Provenance and Ingestion Architecture

### 2.1 Authoritative Provenance
- **Dataset Title:** MTA Subway Hourly Ridership: 2020–2024
- **Publisher:** Metropolitan Transportation Authority (MTA) / State of New York
- **Open Data Identifier:** `wujg-7c2s`
- **Authoritative Portal:** [data.ny.gov MTA Subway Hourly Ridership](https://data.ny.gov/Transportation/MTA-Subway-Hourly-Ridership-2020-2024/wujg-7c2s/about_data)
- **API Endpoint:** `https://data.ny.gov/resource/wujg-7c2s.json`

### 2.2 Source Schema Specification (All 12 Official Columns)
1. `transit_timestamp` (ISO 8601 Timestamp in NY local time)
2. `transit_mode` (String identifier, e.g., 'subway')
3. `station_complex_id` (Unique MTA complex identifier)
4. `station_complex` (Human-readable complex name)
5. `borough` (NYC borough: Manhattan, Brooklyn, Queens, Bronx, Staten Island)
6. `payment_method` (Fare media: omny, metrocard)
7. `fare_class_category` (Fare classification category)
8. `ridership` (Total entry count through turnstiles/gates)
9. `transfers` (Sub-count of entries representing transfer validations)
10. `latitude` (WGS84 station latitude)
11. `longitude` (WGS84 station longitude)
12. `georeference` (GeoJSON point geometry)

### 2.3 Resumable Extraction Pipeline
The ingestion module (`etl/extract.py`) incorporates:
- **HTTP 429 & 50x Backoff Handling:** Automatic retry logic with exponential backoff.
- **Checkpointing:** State tracking in `.extraction_checkpoint.json` enabling resumable batch processing.
- **Dual-Format Storage:** Ingests directly into Apache Parquet with Snappy compression for high I/O throughput, alongside standard CSV exports.

---

## 3. Data Profiling, Curation, and Quality Framework

### 3.1 Data Quality Rules and Rectification
1. **Transfer Inclusion Rule:** By MTA definition, `transfers` are already incorporated within `ridership`. The curation pipeline explicitly validates that `transfers <= ridership`. Any anomalous records where transfers exceed ridership are clamped: $\text{transfers} = \min(\text{transfers}, \text{ridership})$.
2. **Non-Negativity Constraint:** Entry counts are clamped: $\text{ridership} = \max(0, \text{ridership})$.
3. **Geospatial Bounding Box:** All station coordinates are audited against the New York metropolitan bounding box ($40.40^\circ \le \text{lat} \le 41.05^\circ$, $-74.35^\circ \le \text{lon} \le -73.65^\circ$). Invalid or missing coordinates are imputed using precomputed station complex centroids.
4. **Categorical Standardization:** Boroughs, payment methods (standardized to `OMNY` and `MetroCard`), and fare class categories are cleaned of whitespace and casing anomalies.

### 3.2 Derived Feature Engineering
- **Calendar Attributes:** `Year`, `Quarter`, `Month`, `MonthName`, `Day`, `DayName`, `DayOfWeek` (1=Monday, 7=Sunday), `Week`, `IsWeekend`.
- **Operational Commuting Partitions:**
  - `Morning Peak`: 07:00–09:59 on weekdays.
  - `Evening Peak`: 16:00–19:59 on weekdays.
  - `IsPeakHour`: Flag indicating commuter rush windows.
  - `TimePeriod`: Six configurable operational intervals: Overnight (00–05), Early Morning (06), Morning Peak (07–09), Midday (10–15), Evening Peak (16–19), Night (20–23).
  - `Season`: Meteorological grouping (Winter, Spring, Summer, Fall).
  - `DateKey` ($YYYYMMDD$) and `TimeKey` ($HH00$) surrogate keys.

---

## 4. Dimensional Data Warehouse Architecture

### 4.1 Fact Constellation Schema Design
To balance atomic query granularity with instantaneous executive reporting, we implemented a **Fact Constellation Schema**:
1. **`dw.FactHourlyRidership` (Atomic Transaction Grain):**
   - Grain: One record per timestamp, station complex, payment method, and fare class.
   - Measures: `Ridership` (additive total), `Transfers` (additive sub-count).
   - Foreign Keys: `DateKey`, `TimeKey`, `StationKey`, `TransitModeKey`, `PaymentMethodKey`, `FareCategoryKey`.
2. **`dw.FactStationDailyRidership` (Periodic Snapshot Grain):**
   - Grain: One record per station complex per calendar date.
   - Measures: `TotalRidership`, `TotalTransfers`, `AverageHourlyRidership`, `PeakHourlyRidership`, `PeakHour`.
   - Foreign Keys: `DateKey`, `StationKey`, `BoroughKey`.

### 4.2 Dimension Tables
- `dw.DimDate`: 1,828 calendar dates spanning 2020 through 2024.
- `dw.DimTime`: 25 hourly interval members (00:00 to 23:00 + Unknown).
- `dw.DimStation`: 429 station complex members with WGS84 coordinates.
- `dw.DimBorough`: 6 conformed borough entities.
- `dw.DimTransitMode`: Conformed transit mode entity.
- `dw.DimPaymentMethod`: Conformed payment media (`OMNY`, `MetroCard`).
- `dw.DimFareCategory`: 13 standardized fare classifications.
- **Unknown Members:** Every dimension includes a synthetic unknown member ($-1$) for complete referential integrity.

---

## 5. ETL Pipeline & Incremental Loading Strategy

The ETL framework demonstrates both full initial loading and partitioned incremental loading:
- **Initial Load (`etl/load_initial.py`):** Loads 120,000 records covering 2020 through September 2024, populates all dimensions, constructs surrogate key lookups, and aggregates the daily constellation fact.
- **Incremental Load (`etl/load_incremental.py`):** Holds back October 2024 (20,000 records). When executed, it stages the incremental batch, resolves dimensional surrogate keys, appends new records with audit tracking (`batch_id = 'INCREMENTAL_2024_Q4'`), updates daily station aggregations, and outputs an audit log to `outputs/results/incremental_load.md`.
- **Latency Benchmarks:**
  - Initial load throughput: **49,792 rows/sec**.
  - Incremental load execution: **0.480 s** (Throughput: **41,667 rows/sec**).

---

## 6. Indexing Strategy & Benchmark Evaluation

To optimize high-throughput analytical queries, we deployed B-Tree and composite indexes on all dimensional foreign keys and common grouping paths:
- B-Tree indexes on `FactHourlyRidership(DateKey, TimeKey, StationKey, PaymentMethodKey)`.
- Composite index on `FactHourlyRidership(StationKey, DateKey, TimeKey)`.

### Measured Query Benchmark Results (from `outputs/results/query_timings.csv`):
| Query ID | Workload Description | Unindexed Cold (ms) | Optimized Indexed (ms) | Speedup Ratio |
| :--- | :--- | :--- | :--- | :--- |
| `Q1` | Multi-Year Monthly Temporal Aggregation | 23.16 ms | 3.93 ms | **5.89x** |
| `Q2` | Station Complex Busiest Top 20 Ranking | 5.89 ms | 4.49 ms | **1.31x** |
| `Q3` | OMNY vs MetroCard Evolution by Quarter | 4.88 ms | 4.85 ms | **1.01x** |
| `Q4` | Hourly Commuter Peaks (Weekday vs Weekend) | 7.32 ms | 4.44 ms | **1.65x** |
| `Q5` | Multidimensional Cube (Borough x Fare Category) | 8.43 ms | 7.50 ms | **1.12x** |

---

## 7. OLAP Operations & Transportation Business Analytics

The analytical engine executes all core OLAP operations (Roll-up, Drill-down, Slice, Dice, Pivot, Cube/Grouping Sets) and answers 10 mandatory transportation business questions:
1. **Overall 2020–2024 Trend:** Demonstrates steady multi-year recovery from the severe 2020 pandemic trough, stabilizing at approximately 70–75% of pre-pandemic baselines.
2. **Top Busiest Stations:** Dominated by Midtown Manhattan intermodal hubs (Times Square - 42nd St, Grand Central - 42nd St, 34th St - Herald Sq, 34th St - Penn Station).
3. **Lowest Volume Stations:** Outer-borough peripheral stations with low residential density and bus feeder dependency.
4. **Borough Demand:** Manhattan accounts for >55% of total system entries, followed by Brooklyn and Queens.
5. **Busiest Hours:** Bimodal distribution with morning peak at 08:00 and evening peak apex at 17:00–18:00.
6. **Weekday vs Weekend:** Weekday daily volume significantly exceeds weekend leisure volume.
7. **Monthly Seasonality:** Autumn (September–November) and Spring (April–June) exhibit peak demand; January–February experience weather troughs.
8. **OMNY vs MetroCard:** OMNY market share expanded dramatically from <10% in 2020 to >55% in 2024, confirming rapid contactless technology adoption.
9. **Fare Categories:** Full Fare represents the primary volume driver, while subsidized programs (Seniors/Disabilities, Student, Fair Fares) provide equitable access.
10. **Peak-Hour Stations:** Major Midtown transfer points experience extreme rush-hour surges requiring specialized platform management.

---

## 8. Machine Learning Pipeline

### 8.1 Passenger Demand Forecasting
- **Target:** Aggregated hourly passenger ridership.
- **Evaluation Strategy:** Strict chronological train-test split (80% train, 20% test) to prevent future data leakage.
- **Feature Set:** `hour`, `day_of_week`, `month`, `is_weekend`, `is_peak_hour`, 1-hour lag (`lag_1`), 24-hour seasonal lag (`lag_24`), 6-hour rolling average (`rolling_mean_6`), and borough indicators.
- **Empirical Model Performance (from `outputs/results/regression_metrics.csv`):**
  - *Naive Seasonal Baseline (24h Lag):* $\text{MAE} = 23,516.27$, $\text{RMSE} = 35,171.99$, $R^2 = -1.1473$
  - *Ridge Linear Regression:* $\text{MAE} = 10,514.47$, $\text{RMSE} = 15,479.58$, $R^2 = 0.5841$
  - *Random Forest Regressor:* $\text{MAE} = 6,914.10$, $\text{RMSE} = 12,551.54$, $R^2 = 0.7265$
  - *Gradient Boosting Regressor:* $\text{MAE} = 5,485.12$, $\text{RMSE} = 9,844.74$, $\mathbf{R^2 = 0.8318}$

### 8.2 Station Complex Segmentation (K-Means Clustering)
428 station complexes were clustered into 4 distinct operational archetypes based on total ridership volume, peak concentration ratio, weekend-to-weekday ratio, and demand volatility:
1. **Major Intermodal Commuter Hubs (18 stations):** Extremely high volume (Avg: 45,898 entries), pronounced rush-hour peaks.
2. **High-Demand Transfer Stations (117 stations):** High volume (Avg: 8,035 entries), balanced commuter and mixed-use flow.
3. **Moderate Residential Feeders (47 stations):** Moderate volume (Avg: 7,668 entries), outer-borough residential origins.
4. **Low-Volume Peripheral Terminals (246 stations):** Lower volume (Avg: 6,976 entries), localized terminal access points.

### 8.3 Association Rule Mining (Apriori Algorithm)
Mining discretized market baskets of co-occurring transit conditions identified 46 statistically robust rules (e.g., strong association between OMNY adoption and high-volume Manhattan rush-hour periods, $\text{lift} = 1.35$, $\text{confidence} = 0.82$).

---

## 9. Business Intelligence & Dashboard Implementations

### 9.1 Streamlit Web Application (NYC Transit Intelligence)
A completely redesigned dark navy dashboard featuring:
- **Page 1: Transit Overview:** System KPIs, multi-year bar trends, borough donut chart, top 10 stations, weekday/weekend bars.
- **Page 2: Passenger Demand:** Diurnal hourly curves, operational period breakdown, day-by-hour congestion heatmap.
- **Page 3: Station Intelligence:** Granular station selector, hourly station profile, WGS84 spatial scatter map, top/bottom rankings.
- **Page 4: Borough Analytics:** Comparative ridership volumes, station density, borough hourly load curves.
- **Page 5: Fare & Payment Analytics:** Annual OMNY vs MetroCard adoption bars and percentage line share, fare class distributions.
- **Page 6: Demand Forecasting:** Model comparison tables, actual vs predicted interactive forecast lines, Gini feature importance, station cluster scatter plots.
- **Page 7: Data Explorer:** Multi-attribute interactive filters (Borough, Payment, Year, Period), tabular data grid, and filtered CSV export.

### 9.2 Microsoft Fabric / Power BI PBIP Semantic Model
- Full project hierarchy in `powerbi/NYCTransitAnalytics.pbip`.
- Semantic model in `powerbi/NYCTransitAnalytics.SemanticModel/model.bim` incorporating 7 dimensions, 2 constellation fact tables, active relationships, and 10 production DAX measures (Total Ridership, Average Daily Ridership, Total Transfers, Transfer Percentage, Average Hourly Ridership, Peak Hour Ridership, YoY Growth, OMNY Share, MetroCard Share, Borough Share).

---

## 10. Reproducibility and Execution Guide

To reproduce the entire project from end to end:
```powershell
# 1. Environment & Database Initialization
python etl/init_db.py

# 2. Data Extraction (Socrata API)
python etl/extract.py --multiyear --limit 140000

# 3. Data Profiling, Curation, and Validation
python etl/profile_data.py
python etl/curate.py
python etl/validate.py

# 4. Dimensional Warehouse Loading
python etl/load_initial.py
python etl/load_incremental.py
python etl/benchmark_indexes.py

# 5. OLAP Analytics & Figure Generation
python etl/run_olap_and_dashboard.py

# 6. Machine Learning Pipeline
python etl/run_ml_models.py

# 7. Power BI PBIP Generation
python powerbi/generate_pbip.py

# 8. Launch Interactive Streamlit Dashboard
streamlit run dashboard/app.py
```

---

## 11. Conclusion

The **NYC Transit Intelligence** platform successfully transforms the historical data warehouse into an enterprise transportation analytics system. By enforcing rigorous domain business rules, implementing a dual-grain Fact Constellation architecture, benchmarking optimized B-Tree and columnar storage, and deploying predictive gradient boosted models, the project delivers actionable urban mobility insights for transit planners, operational engineers, and executive decision-makers.
