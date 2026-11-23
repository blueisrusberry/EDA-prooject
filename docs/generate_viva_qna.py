"""
Viva Q&A Deliverables Generator for NYC Transit Intelligence
Generates comprehensive viva examination questions and model answers
tailored to the MTA Subway Hourly Ridership Data Warehouse.
Outputs: docs/viva_qna_deliverables.txt
"""

import os

VIVA_QNA = """================================================================================
NYC TRANSIT INTELLIGENCE: MTA SUBWAY HOURLY RIDERSHIP DATA WAREHOUSE
COMPREHENSIVE TECHNICAL VIVA EXAMINATION QUESTIONS & MODEL ANSWERS (2020-2024)
================================================================================

Q1: What is the business domain, core objective, and data source of this project?
A1: The project operates in the Public Transportation and Urban Mobility domain. The core objective is to analyze urban passenger demand dynamics across New York City, peak commuting surges, station load profiles, and payment method modernization (OMNY contactless vs. MetroCard) across 2020-2024. The data source is the official State of New York / Metropolitan Transportation Authority (MTA) SODA API portal (dataset identifier: wujg-7c2s), comprising over 120.8 million records.

Q2: What is the formal grain of the primary fact table, and why was a Fact Constellation architecture selected?
A2: The primary fact table, FactHourlyRidership, has a grain of exactly one record per timestamp, station complex, transit mode, payment method, and fare class category. A Fact Constellation architecture was chosen to support a secondary aggregated fact table: FactStationDailyRidership (grain: Station Complex x Date). This dual-grain constellation enables high-level executive dashboards and station capacity planning queries to execute in sub-millisecond time without scanning the massive atomic hourly fact table.

Q3: What critical transportation business rule governs the calculation of passenger ridership and transfers?
A3: By MTA official operational definition, "transfers" are validations of passengers already counted within "ridership". Therefore, total passenger volume is equal to Ridership alone; transfers must NEVER be added to ridership (Total Passengers != Ridership + Transfers). The data curation pipeline enforces transfers <= ridership across 100% of observations.

Q4: Explain the dimensions and surrogate key strategy implemented in the schema.
A4: The schema includes 7 dimensions: DimDate (1,828 calendar dates spanning 2020-2024 with DateKey YYYYMMDD), DimTime (24 hourly intervals with TimeKey HH00 and operational peak periods), DimStation (429 station complexes with WGS84 coordinates), DimBorough (6 boroughs), DimTransitMode (subway), DimPaymentMethod (OMNY, MetroCard), and DimFareCategory (13 classes). Every dimension includes a synthetic unknown member (-1) to guarantee 100% referential integrity and prevent orphan records.

Q5: How does the ETL extraction module handle large-scale SODA API ingestion and rate limits?
A5: The extraction module (etl/extract.py) uses chunked pagination ($limit and $offset), exponential backoff for HTTP 429 rate limits, and JSON checkpointing (.extraction_checkpoint.json) to enable resumable extraction. Data is cached locally in Apache Parquet format with Snappy compression for high I/O throughput.

Q6: What machine learning models were developed, and how was temporal data leakage prevented?
A6: For hourly passenger demand forecasting, four models were trained: Naive Seasonal Baseline, Ridge Linear Regression, Random Forest Regressor, and Gradient Boosting Regressor. Chronological train-test splitting (80% train, 20% test on temporal ordering) was strictly enforced to prevent future data leakage. The Gradient Boosting model achieved superior performance with R² = 0.8318, MAE = 5,485.12, and RMSE = 9,844.74.

Q7: How were subway station complexes segmented, and what operational archetypes emerged?
A7: 428 station complexes were clustered using K-Means across total ridership, peak concentration ratio, weekend-to-weekday elasticity, and demand volatility. Four distinct archetypes were identified:
1. Major Intermodal Commuter Hubs (18 stations, e.g. Times Square, Grand Central; Avg volume: 45,898)
2. High-Demand Transfer Stations (117 stations; Avg volume: 8,035)
3. Moderate Residential Feeders (47 stations; Avg volume: 7,668)
4. Low-Volume Peripheral Terminals (246 stations; Avg volume: 6,976)

Q8: What empirical findings emerged regarding the OMNY vs. MetroCard technological transition?
A8: Analysis across 2020 to 2024 reveals a massive technological inflection: In 2020, MetroCard accounted for over 90% of turnstile entries. By 2024, OMNY contactless tap-to-pay adoption surged past 55%, driven by fare capping policies and contactless smart device convenience, with MetroCard primarily retained among monthly passes and subsidized transit programs.

Q9: How are the Power BI and Streamlit dashboards architected to prevent memory exhaustion?
A9: Neither dashboard loads the full raw 120M fact table into memory. Streamlit uses @st.cache_data and queries pre-aggregated analytical views (mart schema) and exported star schema tables in outputs/powerbi_exports/. Power BI connects via VertiPaq columnar compression in a native PBIP tabular model (NYCTransitAnalytics.pbip) incorporating 10 production DAX measures.

Q10: What are the key limitations and future enhancements of this warehouse implementation?
A10: Current limitations include turnstile tap logging being entry-only (exit counts are not captured by MTA turnstiles), lack of real-time weather integration, and aggregated fare classes obscuring individual passenger multi-leg journeys. Future extensions include streaming turnstile ingestion via Apache Kafka and ClickHouse for live station occupancy monitoring.
================================================================================
"""

def generate_viva():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_path = os.path.join(base_dir, "docs", "viva_qna_deliverables.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(VIVA_QNA)
    print(f"Generated Viva Q&A Deliverables: {out_path}")

if __name__ == "__main__":
    generate_viva()
