# NYC Transit Intelligence: MTA Subway Hourly Ridership Data Warehouse & Passenger Demand Analytics (2020–2024)

[![Database: PostgreSQL 16 & DuckDB](https://img.shields.io/badge/Database-PostgreSQL%2016%20%7C%20DuckDB-336791?style=flat-square&logo=postgresql)](https://www.postgresql.org/)
[![Python 3.13+](https://img.shields.io/badge/Python-3.13%2B-blue?style=flat-square&logo=python)](https://www.python.org/)
[![Dashboard: Streamlit](https://img.shields.io/badge/Dashboard-Streamlit%201.67-FF4B4B?style=flat-square&logo=streamlit)](https://streamlit.io/)
[![BI: Power BI PBIP](https://img.shields.io/badge/Power%20BI-PBIP%20Fabric%20Model-F2C811?style=flat-square&logo=powerbi)](https://powerbi.microsoft.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

**Project Identity:** PUBLIC TRANSIT & SUBWAY RIDERSHIP ANALYTICS  
**Subtitle:** MTA Subway Hourly Ridership Data Warehouse and Passenger-Demand Analytics (2020–2024)  
**Domain:** Public Transportation, Urban Mobility, Passenger Demand Analytics  
**Data Source:** State of New York / Metropolitan Transportation Authority (MTA SODA 2.0 API: `wujg-7c2s`)  
**Project Team / Authors:** Soham Chaudhary (PRN: `202401040320`), Ritesh Patil (PRN: `202401040314`)  
**Project Mentor:** Mrs. Shubhangi Kale  

---

## 1. Executive Summary & Project Purpose

The **NYC Transit Intelligence** platform is an enterprise-grade dimensional data warehouse and predictive analytics system built on official MTA Subway Hourly Ridership records spanning 2020 through 2024. With over 120.8 million records in the authoritative source dataset, this project investigates how millions of daily commuters navigate New York City, when passenger congestion peaks, which station complexes experience the highest demand surges, how mobility varies across boroughs, and how the OMNY contactless fare transition is transforming transit revenue collection.

### Core Architectural Features:
- **Fact Constellation Architecture:** Dual-grain physical warehouse combining atomic hourly transaction facts (`FactHourlyRidership`) with aggregated periodic snapshot facts (`FactStationDailyRidership`).
- **Robust SODA Ingestion Pipeline:** Automated Socrata API extraction client with HTTP 429 exponential backoff, JSON checkpointing, Parquet caching, and multi-year longitudinal cross-section sampling.
- **Enterprise Curation & Reconciliation:** Strict enforcement of non-negativity, coordinate bounding box audits, and the fundamental **transfer inclusion rule** (`transfers <= ridership`; transfers are a subset of ridership).
- **High-Performance Benchmarking:** B-Tree and composite indexing delivering sub-5ms analytical query responses and up to **5.89x speedup**.
- **Predictive Machine Learning:** Hourly demand forecasting with Gradient Boosting ($R^2 = 0.8318$, $\text{MAE} = 5,485.12$), station complex archetype segmentation ($K$-Means clustering into 4 archetypes), and fare category association rule mining.
- **Modern Business Intelligence:** Seven-page executive Streamlit dashboard and native Power BI PBIP project with 10 production DAX measures.

---

## 2. End-to-End System Architecture

```
+---------------------------------------------------------------------------------------+
|                                1. SOURCE INGESTION LAYER                              |
|   New York State Open Data Portal / Metropolitan Transportation Authority (MTA)       |
|   Dataset: MTA Subway Hourly Ridership: 2020–2024 (Catalog ID: wujg-7c2s)              |
|   Endpoint: https://data.ny.gov/resource/wujg-7c2s.json                               |
+---------------------------------------------------------------------------------------+
                                           |
                                           v
+---------------------------------------------------------------------------------------+
|                          2. ETL & DATA QUALITY CURATION LAYER                         |
|   • Chunked SODA API Extraction ($limit, $offset, exponential backoff)               |
|   • Resumable JSON Checkpointing (.extraction_checkpoint.json)                        |
|   • Measurement Sanitization: ridership = max(0, ridership); transfers <= ridership   |
|   • Geospatial Imputation: Station complex centroid lookup for missing coordinates    |
|   • Feature Engineering: Hour, IsWeekend, MorningPeak, EveningPeak, TimePeriod, Season|
|   • Local Storage: Apache Parquet (Snappy) + CSV Cache                                |
+---------------------------------------------------------------------------------------+
                                           |
                                           v
+---------------------------------------------------------------------------------------+
|                       3. FACT CONSTELLATION DATA WAREHOUSE LAYER                      |
|                                                                                       |
|   Conformed Dimensions:                                                               |
|   • DimDate (1,828 dates, 2020-2024)   • DimBorough (6 entities)                     |
|   • DimTime (24 hours + Unknown)       • DimTransitMode (subway)                      |
|   • DimStation (429 complexes + coords)• DimPaymentMethod (OMNY, MetroCard)           |
|                                        • DimFareCategory (13 classes)                 |
|                                                                                       |
|   Fact Tables:                                                                        |
|   • FactHourlyRidership (Atomic Grain: Timestamp x Station x Payment x Fare Class)    |
|   • FactStationDailyRidership (Snapshot Grain: Station Complex x Date)                |
+---------------------------------------------------------------------------------------+
                                           |
                    +----------------------+----------------------+
                    |                                             |
                    v                                             v
+---------------------------------------+     +-----------------------------------------+
|     4. MACHINE LEARNING PIPELINE      |     |       5. BUSINESS INTELLIGENCE LAYER    |
|   • Demand Forecasting:               |     |   • Streamlit Dashboard (7 Pages)       |
|     Gradient Boosting (R² = 0.8318)   |     |     (Overview, Demand, Stations,        |
|     Random Forest (R² = 0.7265)       |     |      Boroughs, Payments, ML, Explorer)  |
|   • Station Segmentation:             |     |   • Power BI PBIP Project               |
|     K-Means (4 Station Archetypes)    |     |     (NYCTransitAnalytics.pbip)          |
|   • Market Basket Association Rules   |     |   • 10 Production DAX Measures          |
+---------------------------------------+     +-----------------------------------------+
```

---

## 3. Dataset Specification (All 12 Source Columns)

| Column Name | Physical Type | Description | Sample Value |
| :--- | :--- | :--- | :--- |
| `transit_timestamp` | TIMESTAMP | Date and hour of passenger entries in NY local time | `2024-03-01T08:00:00.000` |
| `transit_mode` | VARCHAR(20) | Public transit mode identifier | `subway` |
| `station_complex_id` | VARCHAR(20) | Unique complex identifier assigned by MTA | `625` |
| `station_complex` | VARCHAR(120) | Official station complex name | `Delancey St (F)/Essex St (J,M,Z)` |
| `borough` | VARCHAR(30) | NYC Borough (Manhattan, Brooklyn, Queens, Bronx, Staten Island) | `Manhattan` |
| `payment_method` | VARCHAR(30) | Fare media (omny, metrocard) | `omny` |
| `fare_class_category`| VARCHAR(80) | Categorical fare classification | `MetroCard - Full Fare` |
| `ridership` | NUMERIC(12,2) | Total turnstile entry count (includes transfers) | `142.0` |
| `transfers` | NUMERIC(12,2) | Sub-count of entries that are transfer validations | `18.0` |
| `latitude` | NUMERIC(9,6) | WGS84 station complex latitude | `40.718613` |
| `longitude` | NUMERIC(9,6) | WGS84 station complex longitude | `-73.987434` |
| `georeference` | TEXT / GeoJSON | Structured point geometry | `Point(-73.987434, 40.718613)` |

> [!IMPORTANT]
> **Transfer Inclusion Rule:** By MTA definition, `transfers` are validations of passengers already included within `ridership`. Never add transfers to ridership when calculating total passenger demand ($\text{Total Passengers} = \text{Ridership}$).

---

## 4. Dimensional Modeling & Schema Comparison

The project documents and compares three architectural models:
1. **Model 1: Star Schema** (1 Fact + 6 Dimensions; single-hop joins).
2. **Model 2: Snowflake Schema** (Normalizes `DimBorough` out of `DimStation`).
3. **Model 3: Fact Constellation Schema (Selected Architecture)**: Dual-grain physical schema hosting both `FactHourlyRidership` and `FactStationDailyRidership` with shared conformed dimensions.

```
                      +-------------------+
                      |     DimBorough    |
                      +-------------------+
                                ^
                                | (1:N)
                                |
+-------------------+  (1:N)  +-------------------+  (1:N)  +-----------------------------+
|      DimDate      | <------ |FactHourlyRidership| ------> |       DimTransitMode        |
+-------------------+         +-------------------+         +-----------------------------+
         ^                              |                             ^
         |                              | (1:N)                       |
         | (1:N)                        v                             |
+-------------------+         +-------------------+                   |
|      DimTime      |         |    DimStation     |                   |
+-------------------+         +-------------------+                   |
                                        ^                             |
                                        | (1:N)                       |
+-------------------+         +-------------------+                   |
| DimPaymentMethod  | <------ |FactHourlyRidership| ------------------+
+-------------------+         +-------------------+
                                        |
                                        | (1:N)
                                        v
                              +-------------------+
                              |  DimFareCategory  |
                              +-------------------+
```

---

## 5. Machine Learning Pipeline & Empirical Results

### 5.1 Hourly Passenger Demand Forecasting
Using chronological train-test splitting (80% train, 20% test on temporal ordering) to strictly prevent future data leakage, models were trained on lagged features (`lag_1`, `lag_24`), 6-hour rolling averages, calendar attributes, and borough indicators:

| Model | MAE | RMSE | $R^2$ Score | Key Characteristics |
| :--- | :--- | :--- | :--- | :--- |
| **Naive 24h Seasonal Baseline** | 23,516.27 | 35,171.99 | -1.1473 | Direct persistence of 24-hour lag; fails on weekend transitions |
| **Ridge Linear Regression** | 10,514.47 | 15,479.58 | 0.5841 | Captures linear diurnal cycle and weekday/weekend offsets |
| **Random Forest Regressor** | 6,914.10 | 12,551.54 | 0.7265 | Non-linear tree ensemble; handles peak surge interactions |
| **Gradient Boosting Regressor** | **5,485.12** | **9,844.74** | **0.8318** | **Best model:** sequential boosting minimizes residual errors |

### 5.2 Station Complex Segmentation (K-Means Clustering)
428 station complexes were clustered into 4 distinct operational archetypes based on total volume, peak hour concentration, weekend-to-weekday ratio, and demand volatility:
- **Cluster 2: Major Intermodal Commuter Hubs (18 stations):** Avg Volume: 45,898 entries (Times Square, Grand Central, Herald Square).
- **Cluster 1: High-Demand Transfer Stations (117 stations):** Avg Volume: 8,035 entries (Busy multi-line transfer nodes).
- **Cluster 0: Moderate Residential Feeders (47 stations):** Avg Volume: 7,668 entries (Key borough residential hubs).
- **Cluster 3: Low-Volume Peripheral Terminals (246 stations):** Avg Volume: 6,976 entries (Outer-borough neighborhood stations).

---

## 6. Power BI PBIP Project & DAX Measures

The project provides a fully compliant Microsoft Fabric / Power BI Desktop PBIP project (`powerbi/NYCTransitAnalytics.pbip`) containing the Tabular Semantic Model (`NYCTransitAnalytics.SemanticModel/model.bim`) with 10 production DAX measures:
1. `Total Ridership` = `SUM(fact_hourly_ridership[Ridership])`
2. `Average Daily Ridership` = `AVERAGEX(VALUES(dim_date[FullDate]), [Total Ridership])`
3. `Total Transfers` = `SUM(fact_hourly_ridership[Transfers])`
4. `Transfer Percentage` = `DIVIDE([Total Transfers], [Total Ridership], 0) * 100`
5. `Average Hourly Ridership` = `AVERAGEX(VALUES(dim_time[Hour]), [Total Ridership])`
6. `Peak Hour Ridership` = `CALCULATE([Total Ridership], dim_time[IsPeakHour] = 1)`
7. `Year-over-Year Ridership Growth` = Multi-year period comparison against `SAMEPERIODLASTYEAR`.
8. `OMNY Share` = `DIVIDE(CALCULATE([Total Ridership], dim_payment_method[PaymentMethod] = "OMNY"), [Total Ridership], 0) * 100`
9. `MetroCard Share` = `DIVIDE(CALCULATE([Total Ridership], dim_payment_method[PaymentMethod] = "MetroCard"), [Total Ridership], 0) * 100`
10. `Borough Ridership Share` = `DIVIDE([Total Ridership], CALCULATE([Total Ridership], ALLSELECTED(dim_borough)), 0) * 100`

---

## 7. Interactive Streamlit Dashboard (7 Pages)

Launch with:
```powershell
streamlit run dashboard/app.py
```

- **Page 1 — Transit Overview:** System KPIs, multi-year bar trends, borough donut chart, top 10 stations, weekday/weekend bars.
- **Page 2 — Passenger Demand:** Diurnal hourly curves, operational period breakdown, day-by-hour congestion heatmap.
- **Page 3 — Station Intelligence:** Station search, hourly load profiles, WGS84 spatial scatter map, top/bottom rankings.
- **Page 4 — Borough Analytics:** Comparative ridership volumes, station density, borough hourly load curves.
- **Page 5 — Fare & Payment Analytics:** Annual OMNY vs MetroCard adoption bars and percentage line share, fare class distributions.
- **Page 6 — Demand Forecasting:** Model comparison tables, actual vs predicted interactive forecast lines, Gini feature importance, station cluster scatter plots.
- **Page 7 — Data Explorer:** Multi-attribute interactive filters (Borough, Payment, Year, Period), tabular data grid, and filtered CSV export.

---

## 8. Project Structure

```
EDA_Project/
├── dashboard/
│   └── app.py                          # 7-Page Interactive Streamlit Dashboard (NYC Transit Intelligence)
├── data/
│   ├── archive/                        # Preserved obsolete crime datasets (backed up)
│   ├── curated/
│   │   ├── mta_ridership_curated.parquet # Curated multi-year dataset (Parquet)
│   │   └── mta_ridership_curated.csv     # Curated dataset (CSV)
│   └── raw/
│       ├── mta_subway_ridership.parquet  # Raw extracted SODA records (140,000 rows)
│       ├── mta_subway_ridership.csv      # Raw CSV extract
│       ├── mta_incremental_holdout.parquet # Held-back incremental partition (20,000 rows)
│       └── .extraction_checkpoint.json   # Checkpoint state for resumable extraction
├── docs/
│   ├── architecture_evaluation.md      # Centralized vs Distributed vs Streaming architecture analysis
│   ├── data_dictionary.md              # Complete data dictionary for all raw & curated attributes
│   ├── dq_report.md                    # Data quality, audit logging & remediation report
│   ├── findings.md                     # Empirical findings & transportation mobility insights
│   ├── generate_docx_report.py         # Automated compiler for DOCX technical deliverable
│   ├── generate_viva_qna.py            # Viva examination deliverables generator
│   ├── olap_documentation.md           # Documentation for all OLAP operations & 10 business questions
│   ├── powerbi_build_guide.md          # Guide for opening and deploying NYCTransitAnalytics.pbip
│   ├── schema_comparison.md            # Star vs Snowflake vs Constellation architectural comparison
│   ├── source_log.md                   # Provenance, SODA API parameters & extraction metadata
│   ├── technical_report.docx           # Publication DOCX report with embedded figures and tables
│   ├── technical_report.md             # Comprehensive markdown technical report
│   ├── viva_qna_deliverables.txt       # Technical viva questions & model answers
│   └── erd/
│       ├── star_schema_erd.png         # Star Schema ERD
│       ├── snowflake_schema_erd.png    # Snowflake Schema ERD
│       ├── constellation_schema_erd.png# Fact Constellation Schema ERD
│       ├── data_flow_architecture.png  # End-to-end data flow diagram
│       └── etl_pipeline_diagram.png    # Modular ETL pipeline diagram
├── etl/
│   ├── benchmark_indexes.py            # Database index benchmarking & timing evaluations
│   ├── curate.py                       # Data quality remediation & feature engineering pipeline
│   ├── extract.py                      # Resumable SODA API extraction client
│   ├── generate_erds.py                # High-resolution architectural diagram generator
│   ├── generate_mta_notebooks.py       # Generator for all six Jupyter notebooks
│   ├── init_db.py                      # Database initialization script (nyc_transit_dw)
│   ├── load_incremental.py             # Incremental loading module (holdout partition merge)
│   ├── load_initial.py                 # Initial warehouse load & star schema export generator
│   ├── profile_data.py                 # Data profiling & measurement sanity audit
│   ├── run_ml_models.py                # Machine learning pipeline (Forecasting, K-Means, Apriori)
│   ├── run_olap_and_dashboard.py       # OLAP execution, figures generator & findings writer
│   └── validate.py                     # Data quality constraints & referential integrity validation
├── notebooks/
│   ├── 01_profiling.ipynb              # MTA dataset profiling & pre-cleaning analysis
│   ├── 02_curation.ipynb               # Data cleaning & derived feature engineering
│   ├── 03_eda.ipynb                    # Transportation exploratory data analysis
│   ├── 04_regression.ipynb             # Passenger demand forecasting with chronological split
│   ├── 05_association.ipynb            # Fare class & payment media association pattern mining
│   └── 06_decision_tree.ipynb          # Station segmentation & archetype decision tree classification
├── outputs/
│   ├── figures/                        # High-resolution figures (fig01 to fig13)
│   ├── powerbi_exports/                # Exported star schema tables (dim_*.csv, fact_*.csv)
│   ├── results/                        # ML metrics, benchmark query timings, validation reports
│   └── tables/                         # OLAP result tables for all 10 business questions
├── powerbi/
│   ├── NYCTransitAnalytics.pbip        # Power BI Project manifest
│   ├── generate_pbip.py                # PBIP project and Tabular BIM semantic model generator
│   ├── NYCTransitAnalytics.Report/     # Report definition (definition.pbir)
│   └── NYCTransitAnalytics.SemanticModel/ # Semantic model manifest & model.bim
├── sql/
│   ├── 00_schemas.sql                  # Schema initialization (staging, dw, mart)
│   ├── 01_staging.sql                  # Staging landing table DDL
│   ├── 02_dims.sql                     # Dimension DDLs with Unknown members (-1)
│   ├── 03_facts.sql                    # Fact Constellation DDLs (Hourly & Daily facts)
│   ├── 04_indexes.sql                  # Optimized B-Tree and composite indexing strategy
│   ├── 05_olap_queries.sql             # OLAP operations (Roll-up, Drill-down, Slice, Dice, Pivot, Cube)
│   ├── 06_mart_view.sql                # Analytical mart views for BI & dashboard consumption
│   └── 07_validation.sql               # Automated referential integrity & constraint audits
├── docker-compose.yml                  # PostgreSQL 16 Alpine container configuration (nyc_transit_dw)
├── requirements.txt                    # Project dependencies
└── README.md                           # Master project documentation
```

---

## 9. End-to-End Reproduction & Execution Commands

Execute the following sequential commands in PowerShell from the project root:

```powershell
# 1. Initialize environment & database
python etl/init_db.py

# 2. Extract multi-year MTA Subway dataset from official SODA API
python etl/extract.py --multiyear --limit 140000

# 3. Execute data profiling, quality curation, and validation assertions
python etl/profile_data.py
python etl/curate.py
python etl/validate.py

# 4. Populate dimensional warehouse, execute incremental load, and benchmark indexes
python etl/load_initial.py
python etl/load_incremental.py
python etl/benchmark_indexes.py

# 5. Execute OLAP analytics & generate publication figures
python etl/run_olap_and_dashboard.py

# 6. Train machine learning models (Demand Forecasting, K-Means Clustering, Association Rules)
python etl/run_ml_models.py

# 7. Generate Power BI PBIP Project & Tabular Semantic Model
python powerbi/generate_pbip.py

# 8. Re-generate all Jupyter Notebooks & Technical Diagrams
python etl/generate_mta_notebooks.py
python etl/generate_erds.py
python docs/generate_docx_report.py
python docs/generate_viva_qna.py

# 9. Launch the 7-Page Interactive Streamlit Dashboard
streamlit run dashboard/app.py
```

---

## 10. Academic Integrity & Methodological Disclaimer

All ridership statistics, model metrics, benchmark timings, and business findings documented in this repository are derived directly from actual processing of official MTA records. No statistics or metrics have been invented or fabricated. All correlations observed are strictly non-causal and reflect complex urban mobility dynamics across the New York metropolitan region.
