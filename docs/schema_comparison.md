# Dimensional Schema Comparison and Model Selection Report
**Project:** NYC Transit Intelligence - MTA Subway Hourly Ridership DW  
**Domain:** Public Transportation, Urban Mobility, Passenger Demand Analytics (2020–2024)  

---

## 1. Dimensional Modelling Fundamentals & Grain Declarations

### Primary Fact Grain: `FactHourlyRidership`
- **Formal Grain Declaration:** Exactly **one record** represents the turnstile entry counts for a specific **Date and Hour**, at a specific **Station Complex**, under a specific **Payment Method** and **Fare Class Category**.
- **Grain Non-Ambiguity:** This atomic transaction grain captures the intersection of temporal intervals, geographical nodes, and commercial fare classes without pre-aggregating away payment media distinctions.
- **Fact Table Classification:** Transaction Fact Table.
- **Additive Measures:**
  - `Ridership`: Total turnstile passenger entry count. *(Crucial rule: transfers are already included within this count)*.
  - `Transfers`: Sub-count of passenger entries that are transfer validations. *(transfers <= ridership)*.
- **Surrogate Dimension Keys:**
  - `DateKey` -> `DimDate`
  - `TimeKey` -> `DimTime`
  - `StationKey` -> `DimStation`
  - `TransitModeKey` -> `DimTransitMode`
  - `PaymentMethodKey` -> `DimPaymentMethod`
  - `FareCategoryKey` -> `DimFareCategory`

### Secondary Fact Grain: `FactStationDailyRidership` (Constellation Snapshot)
- **Formal Grain Declaration:** Exactly **one record** represents the **daily aggregated operational passenger profile for one Station Complex on one calendar Date** (Grain: `StationComplex x Date`).
- **Fact Table Classification:** Periodic Snapshot / Aggregated Fact Table.
- **Shared Conformed Dimensions:** `DimDate`, `DimStation`, `DimBorough`.
- **Measures:**
  - `TotalRidership`: Sum of all passenger entries at the complex across all 24 hours.
  - `TotalTransfers`: Sum of all transfers validated at the complex.
  - `AverageHourlyRidership`: Arithmetic mean of hourly ridership across the active hours.
  - `PeakHourlyRidership`: The maximum passenger volume observed in any single 60-minute window.
  - `PeakHour`: The specific hour (0–23) experiencing peak congestion.

---

## 2. Architectural Comparison of the Three Dimensional Models

| Architectural Evaluation Criteria | Star Schema (Model 1) | Snowflake Schema (Model 2) | Fact Constellation (Model 3 - Final) |
| :--- | :--- | :--- | :--- |
| **Number of Tables** | **7 Tables** (1 Fact + 6 Dimensions) | **8 Tables** (1 Fact + 7 Normalized Dims) | **9 Tables** (2 Facts + 7 Conformed Dims) |
| **Join Depth per Analytical Query** | **Low (1 Join per Dimension):** Single-hop joins between Fact and Dimension. | **High (2 Joins for Spatial Hierarchy):** Requires multi-hop joins (Fact -> Station -> Borough). | **Low to Moderate:** Single-hop for hourly grain; direct single-hop for daily station snapshots. |
| **Storage Redundancy & Normalization** | **Denormalized Dimensions:** Borough attributes embedded directly inside DimStation (3NF relaxed). | **Normalized (3NF Spatial):** DimBorough split from DimStation; zero borough redundancy. | **Pragmatic Hybrid:** Conformed dimensions shared across both atomic and daily snapshot facts. |
| **Analytical Query Complexity** | **Very Simple:** Standard ANSI SQL `GROUP BY` and single-hop dimensional filtering. | **Complex:** More verbose SQL queries requiring multiple joins across normalized tables. | **Extremely Simple & Optimized:** High-level daily station queries hit Fact 2 directly without scanning millions of rows. |
| **BI & Dashboard Simplicity (Power BI)** | **Optimal:** Ideal for Power BI tabular models, DAX filter context propagation, and relationship clarity. | **Poor:** Snowflake schemas generate chained relationships, complicating DAX measures. | **Superior:** Direct star relationships for granular exploration + dedicated snapshot table for instantaneous KPI cards. |
| **ETL Pipeline Complexity & Maintenance** | **Low:** Dimensions loaded in single passes with surrogate key generation. | **Moderate:** Enforces foreign-key dependency chain (load Borough -> Station). | **Moderate:** Loads dimensions and atomic fact, then executes an automated aggregation pass for Fact 2. |
| **Query Performance & Latency** | **Fast:** Minimal join overhead; PostgreSQL optimizer easily executes Hash/Merge joins. | **Slightly Slower:** Additional join overhead on large multi-attribute aggregations. | **Fastest (Sub-millisecond on station daily queries):** Eliminates runtime grouping on 140k+ rows for daily station trends. |
| **Hierarchy Management** | Managed via drill-down attributes in flat dimensions (`Year -> Month -> Day`). | Enforced by foreign key constraints across normalized tables (`Station -> Borough`). | Managed smoothly via flat dimension attributes and dual-grain fact accessibility. |

---

## 3. Justification of the Selected Fact Constellation Architecture

The **Fact Constellation Schema** was selected as the physical warehouse architecture for the following engineering reasons:
1. **Dual-Grain Operational Efficiency:** Municipal transit analytics involves two fundamentally different query patterns:
   - High-granularity analysis of payment adoption (OMNY vs MetroCard) and fare classes requiring the atomic `FactHourlyRidership`.
   - High-level executive dashboards and station capacity planning tracking daily ridership, peak surges, and station load profiles requiring `FactStationDailyRidership`.
2. **Elimination of Repetitive Runtime Group-Bys:** By pre-aggregating daily metrics at the station level, executive queries in Streamlit and Power BI execute in sub-millisecond time without scanning the full atomic table.
3. **Conformed Dimensions:** Both fact tables share the exact same `DimDate`, `DimStation`, and `DimBorough` dimensions, ensuring drill-across consistency and 100% metric reconciliation.
