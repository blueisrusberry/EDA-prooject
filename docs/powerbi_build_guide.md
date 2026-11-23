# NYC Transit Intelligence: Power BI Build & Semantic Model Guide
**Project:** NYCTransitAnalytics.pbip  
**Semantic Model:** NYCTransitAnalytics.SemanticModel  
**Target Domain:** MTA Subway Hourly Ridership & Urban Mobility Analytics (2020–2024)  

---

## 1. Overview and Architecture

The Power BI project utilizes Microsoft Fabric / Power BI Desktop PBIP format (`NYCTransitAnalytics.pbip`), consisting of:
- `powerbi/NYCTransitAnalytics.pbip`: Top-level project manifest.
- `powerbi/NYCTransitAnalytics.Report/definition.pbir`: Report definition and semantic model pointer.
- `powerbi/NYCTransitAnalytics.SemanticModel/definition.pbism`: Semantic model manifest.
- `powerbi/NYCTransitAnalytics.SemanticModel/model.bim`: Comprehensive Tabular Model Definition (TMDL/BIM) incorporating 7 dimensions, 2 constellation fact tables, relationships, and 10 production DAX measures.

---

## 2. Model Schema & Entity Relationships

The semantic model implements a high-performance Star and Fact Constellation architecture:

```
                      +-------------------+
                      |     dim_borough   |
                      +-------------------+
                                ^
                                | (1:N)
                                |
+-------------------+  (1:N)  +-------------------+  (1:N)  +-----------------------------+
|     dim_date      | <------ |fact_hourly_riders.| ------> |    dim_transit_mode         |
+-------------------+         +-------------------+         +-----------------------------+
         ^                              |                             ^
         |                              | (1:N)                       |
         | (1:N)                        v                             |
+-------------------+         +-------------------+                   |
|     dim_time      |         |    dim_station    |                   |
+-------------------+         +-------------------+                   |
                                        ^                             |
                                        | (1:N)                       |
+-------------------+         +-------------------+                   |
|dim_payment_method | <------ |fact_hourly_riders.| ------------------+
+-------------------+         +-------------------+
                                        |
                                        | (1:N)
                                        v
                              +-------------------+
                              | dim_fare_category |
                              +-------------------+
```

### Table Mappings:
1. `fact_hourly_ridership` (Primary Atomic Fact): Grain is one record per timestamp, station complex, payment method, and fare class.
2. `fact_station_daily_ridership` (Periodic Snapshot Constellation Fact): Aggregated grain per station complex per day.
3. `dim_date`: Calendar dimension covering 2020 through 2024.
4. `dim_time`: 24-hour diurnal operational time intervals.
5. `dim_station`: Station complexes with spatial coordinates (Latitude, Longitude).
6. `dim_borough`: NYC Boroughs (Manhattan, Brooklyn, Queens, Bronx, Staten Island).
7. `dim_transit_mode`: Subway transit modes.
8. `dim_payment_method`: OMNY, MetroCard, Unknown.
9. `dim_fare_category`: Full Fare, Seniors & Disability, Student, Fair Fares.

---

## 3. Production DAX Measures Specification

All required business metrics are declared in the semantic model:

1. **Total Ridership:**
   ```dax
   Total Ridership = SUM(fact_hourly_ridership[Ridership])
   ```
2. **Average Daily Ridership:**
   ```dax
   Average Daily Ridership = AVERAGEX(VALUES(dim_date[FullDate]), [Total Ridership])
   ```
3. **Total Transfers:**
   ```dax
   Total Transfers = SUM(fact_hourly_ridership[Transfers])
   ```
4. **Transfer Percentage:**
   ```dax
   Transfer Percentage = DIVIDE([Total Transfers], [Total Ridership], 0) * 100
   ```
5. **Average Hourly Ridership:**
   ```dax
   Average Hourly Ridership = AVERAGEX(VALUES(dim_time[Hour]), [Total Ridership])
   ```
6. **Peak Hour Ridership:**
   ```dax
   Peak Hour Ridership = CALCULATE([Total Ridership], dim_time[IsPeakHour] = 1)
   ```
7. **Year-over-Year Ridership Growth:**
   ```dax
   Year-over-Year Ridership Growth = 
   VAR CurrentRidership = [Total Ridership]
   VAR PriorRidership = CALCULATE([Total Ridership], SAMEPERIODLASTYEAR(dim_date[FullDate]))
   RETURN DIVIDE(CurrentRidership - PriorRidership, PriorRidership, 0) * 100
   ```
8. **OMNY Share:**
   ```dax
   OMNY Share = DIVIDE(CALCULATE([Total Ridership], dim_payment_method[PaymentMethod] = "OMNY"), [Total Ridership], 0) * 100
   ```
9. **MetroCard Share:**
   ```dax
   MetroCard Share = DIVIDE(CALCULATE([Total Ridership], dim_payment_method[PaymentMethod] = "MetroCard"), [Total Ridership], 0) * 100
   ```
10. **Borough Ridership Share:**
    ```dax
    Borough Ridership Share = DIVIDE([Total Ridership], CALCULATE([Total Ridership], ALLSELECTED(dim_borough)), 0) * 100
    ```

---

## 4. Opening and Deploying the Project

1. Open Power BI Desktop (December 2023 or newer recommended for PBIP support).
2. Go to **File > Open Report** and select `powerbi/NYCTransitAnalytics.pbip`.
3. The dataset will load via the relative CSV connector pointing to `outputs/powerbi_exports/` or connect directly to the PostgreSQL warehouse (`localhost:5432/nyc_transit_dw`).
4. Click **Apply Changes** to refresh VertiPaq compression.
