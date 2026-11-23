# Warehouse Validation and Reconciliation Report

- **Validation Execution Timestamp:** 2026-11-23 06:19:29 UTC
- **Target Dataset:** MTA Subway Hourly Ridership Curated Fact Layer
- **Total Rows Audited:** 140,000
- **Reconciled Total Ridership:** 3,842,804
- **Reconciled Total Transfers:** 271,320 (7.06% of ridership)
- **Unique Station Complexes:** 428

## Automated Constraint and Referential Integrity Audit

| Quality Rule Description | Target Specification | Violations Detected | Compliance Status |
| :--- | :--- | :--- | :--- |
| Non-negative Ridership Measure | `ridership >= 0` | 0 | ✅ PASS |
| Non-negative Transfers Measure | `transfers >= 0` | 0 | ✅ PASS |
| Transfers Subset of Ridership | `transfers <= ridership` | 0 | ✅ PASS |
| Station Complex Identifier Completeness | `station_complex_id NOT NULL` | 0 | ✅ PASS |
| NYC Transit Bounding Box Coordinates | `40.40 <= lat <= 41.05 and -74.35 <= lon <= -73.65` | 0 | ✅ PASS |
| Date Surrogate Key Integrity | `date_key NOT NULL` | 0 | ✅ PASS |
| Time Surrogate Key Integrity | `time_key NOT NULL` | 0 | ✅ PASS |
| Conformed Borough Entities | `borough in {Manhattan, Brooklyn, Queens, Bronx, Staten Island}` | 0 | ✅ PASS |
| Payment Method Domain Conformity | `payment_method in {OMNY, MetroCard}` | 0 | ✅ PASS |

## Summary Assessment

All data quality constraints, business logic rules, and referential integrity assertions passed without violation. The curated layer is certified for analytical consumption, OLAP queries, and production BI dashboards.
