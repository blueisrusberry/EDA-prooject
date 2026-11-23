# Incremental ETL Loading Execution Report

- **Execution Timestamp:** 2026-11-23 07:06:09 UTC
- **Batch Identifier:** `INCREMENTAL_2024_Q4`
- **Incremental Window:** October 2024 Holdout Partition
- **Records Ingested:** 20,000
- **Execution Latency:** 0.408 seconds
- **Ingestion Throughput:** 49,036 rows/second

## Fact Table Watermark and Growth Audit

| Fact Table | Pre-Load Count | Incremental Appended | Post-Load Total Count | Growth Rate |
| :--- | :--- | :--- | :--- | :--- |
| `dw.FactHourlyRidership` | 120,000 | 20,000 | 140,000 | +16.67% |
| `dw.FactStationDailyRidership` | 2,555 | 428 | 2,983 | +16.75% |

## Reconciliation Summary

- Incremental Ridership Volume: 538,968 passenger entries
- Incremental Transfers Volume: 42,486 transfers
- Cumulative Warehouse Ridership: 3,842,962
- Zero foreign key orphans detected during incremental reconciliation.
