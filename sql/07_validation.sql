-- ====================================================================
-- Script 07: Data Quality & Referential Integrity Validation
-- Validates zero orphan records, metric reconciliation, and constraints
-- Project: NYC Transit Intelligence - MTA Subway Ridership DW
-- ====================================================================

-- 1. Foreign Key Orphan Integrity Checks
-- Should return 0 rows for all checks
SELECT 'FactHourlyRidership -> DimDate' AS check_name, COUNT(*) AS orphan_count
FROM dw.FactHourlyRidership f LEFT JOIN dw.DimDate d ON f.DateKey = d.DateKey WHERE d.DateKey IS NULL
UNION ALL
SELECT 'FactHourlyRidership -> DimTime', COUNT(*)
FROM dw.FactHourlyRidership f LEFT JOIN dw.DimTime t ON f.TimeKey = t.TimeKey WHERE t.TimeKey IS NULL
UNION ALL
SELECT 'FactHourlyRidership -> DimStation', COUNT(*)
FROM dw.FactHourlyRidership f LEFT JOIN dw.DimStation s ON f.StationKey = s.StationKey WHERE s.StationKey IS NULL
UNION ALL
SELECT 'FactHourlyRidership -> DimTransitMode', COUNT(*)
FROM dw.FactHourlyRidership f LEFT JOIN dw.DimTransitMode tm ON f.TransitModeKey = tm.TransitModeKey WHERE tm.TransitModeKey IS NULL
UNION ALL
SELECT 'FactHourlyRidership -> DimPaymentMethod', COUNT(*)
FROM dw.FactHourlyRidership f LEFT JOIN dw.DimPaymentMethod pm ON f.PaymentMethodKey = pm.PaymentMethodKey WHERE pm.PaymentMethodKey IS NULL
UNION ALL
SELECT 'FactHourlyRidership -> DimFareCategory', COUNT(*)
FROM dw.FactHourlyRidership f LEFT JOIN dw.DimFareCategory fc ON f.FareCategoryKey = fc.FareCategoryKey WHERE fc.FareCategoryKey IS NULL
UNION ALL
SELECT 'DimStation -> DimBorough', COUNT(*)
FROM dw.DimStation s LEFT JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey WHERE b.BoroughKey IS NULL;

-- 2. Measure Sanity Validations
SELECT 
    COUNT(*) AS total_fact_rows,
    SUM(CASE WHEN Ridership < 0 THEN 1 ELSE 0 END) AS negative_ridership_rows,
    SUM(CASE WHEN Transfers < 0 THEN 1 ELSE 0 END) AS negative_transfers_rows,
    SUM(CASE WHEN Transfers > Ridership THEN 1 ELSE 0 END) AS transfers_exceed_ridership_rows,
    SUM(Ridership) AS total_ridership,
    SUM(Transfers) AS total_transfers
FROM dw.FactHourlyRidership;

-- 3. Fact Constellation Metric Reconciliation
-- Ensures atomic fact ridership matches aggregated daily fact ridership
WITH atomic_totals AS (
    SELECT DateKey, StationKey, SUM(Ridership) AS atomic_ridership, SUM(Transfers) AS atomic_transfers
    FROM dw.FactHourlyRidership
    GROUP BY DateKey, StationKey
),
daily_totals AS (
    SELECT DateKey, StationKey, TotalRidership AS daily_ridership, TotalTransfers AS daily_transfers
    FROM dw.FactStationDailyRidership
)
SELECT 
    COUNT(*) AS total_reconciled_station_days,
    SUM(CASE WHEN a.atomic_ridership <> d.daily_ridership THEN 1 ELSE 0 END) AS ridership_discrepancies,
    SUM(CASE WHEN a.atomic_transfers <> d.daily_transfers THEN 1 ELSE 0 END) AS transfer_discrepancies
FROM atomic_totals a
FULL OUTER JOIN daily_totals d ON a.DateKey = d.DateKey AND a.StationKey = d.StationKey;
