-- ====================================================================
-- Script 05: Dimensional OLAP Operations & Transportation Business Analytics
-- Project: NYC Transit Intelligence - MTA Subway Hourly Ridership DW
-- Dataset: MTA Subway Hourly Ridership (2020-2024)
-- Contains:
-- 1. Standard OLAP Primitives: ROLL-UP, DRILL-DOWN, SLICE, DICE, PIVOT, CUBE / GROUPING SETS
-- 2. Ten Mandatory Transportation Business Questions with Analytical SQL
-- 3. Advanced Longitudinal and COVID-Recovery Transit Analytics
-- ====================================================================

-- ====================================================================
-- SECTION 1: CORE OLAP PRIMITIVES
-- ====================================================================

-- 1.1 ROLL-UP: Hierarchical Aggregation (Hourly -> Daily -> Monthly -> Quarterly -> Yearly)
SELECT 
    d.Year,
    d.Quarter,
    d.Month,
    d.FullDate,
    t.Hour,
    SUM(f.Ridership) AS TotalRidership,
    SUM(f.Transfers) AS TotalTransfers
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
JOIN dw.DimTime t ON f.TimeKey = t.TimeKey
GROUP BY ROLLUP (d.Year, d.Quarter, d.Month, d.FullDate, t.Hour)
ORDER BY d.Year NULLS LAST, d.Quarter NULLS LAST, d.Month NULLS LAST, d.FullDate NULLS LAST, t.Hour NULLS LAST;

-- 1.2 DRILL-DOWN: Decomposing Yearly Volume into Boroughs, Stations, and Peak Hours
SELECT 
    d.Year,
    b.BoroughName,
    s.StationComplex,
    t.TimePeriod,
    t.Hour,
    SUM(f.Ridership) AS TotalRidership,
    ROUND(AVG(f.Ridership), 2) AS AvgRidership
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
JOIN dw.DimStation s ON f.StationKey = s.StationKey
JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey
JOIN dw.DimTime t ON f.TimeKey = t.TimeKey
WHERE d.Year = 2024
GROUP BY d.Year, b.BoroughName, s.StationComplex, t.TimePeriod, t.Hour
ORDER BY TotalRidership DESC
LIMIT 50;

-- 1.3 SLICE: Isolating Manhattan Subway Passenger Demand
SELECT 
    d.Year,
    d.MonthName,
    p.PaymentMethod,
    SUM(f.Ridership) AS ManhattanRidership,
    SUM(f.Transfers) AS ManhattanTransfers
FROM dw.FactHourlyRidership f
JOIN dw.DimStation s ON f.StationKey = s.StationKey
JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey
JOIN dw.DimDate d ON f.DateKey = d.DateKey
JOIN dw.DimPaymentMethod p ON f.PaymentMethodKey = p.PaymentMethodKey
WHERE b.BoroughName = 'Manhattan'
GROUP BY d.Year, d.MonthName, p.PaymentMethod
ORDER BY d.Year, ManhattanRidership DESC;

-- 1.4 DICE: Multi-Dimensional Slicing (Specific Boroughs, Payment Media, and Peak Periods)
SELECT 
    b.BoroughName,
    p.PaymentMethod,
    fc.FareClassCategory,
    t.TimePeriod,
    SUM(f.Ridership) AS RidershipVolume,
    ROUND(SUM(f.Transfers) / NULLIF(SUM(f.Ridership), 0) * 100, 2) AS TransferRatePct
FROM dw.FactHourlyRidership f
JOIN dw.DimStation s ON f.StationKey = s.StationKey
JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey
JOIN dw.DimPaymentMethod p ON f.PaymentMethodKey = p.PaymentMethodKey
JOIN dw.DimFareCategory fc ON f.FareCategoryKey = fc.FareCategoryKey
JOIN dw.DimTime t ON f.TimeKey = t.TimeKey
WHERE b.BoroughName IN ('Manhattan', 'Brooklyn', 'Queens')
  AND p.PaymentMethod IN ('OMNY', 'MetroCard')
  AND t.TimePeriod IN ('Morning Peak', 'Evening Peak')
GROUP BY b.BoroughName, p.PaymentMethod, fc.FareClassCategory, t.TimePeriod
ORDER BY RidershipVolume DESC;

-- 1.5 PIVOT: Hourly Demand Cross-Tabulation (Weekday vs Weekend)
SELECT 
    t.Hour,
    SUM(CASE WHEN d.IsWeekend = 0 THEN f.Ridership ELSE 0 END) AS WeekdayRidership,
    SUM(CASE WHEN d.IsWeekend = 1 THEN f.Ridership ELSE 0 END) AS WeekendRidership,
    ROUND(
        SUM(CASE WHEN d.IsWeekend = 0 THEN f.Ridership ELSE 0 END) / 
        NULLIF(SUM(CASE WHEN d.IsWeekend = 1 THEN f.Ridership ELSE 0 END), 0), 2
    ) AS WeekdayToWeekendRatio
FROM dw.FactHourlyRidership f
JOIN dw.DimTime t ON f.TimeKey = t.TimeKey
JOIN dw.DimDate d ON f.DateKey = d.DateKey
GROUP BY t.Hour
ORDER BY t.Hour;

-- 1.6 CUBE & GROUPING SETS: Multi-Dimensional Aggregation across Borough, Year, and Payment Method
SELECT 
    d.Year,
    b.BoroughName,
    p.PaymentMethod,
    GROUPING(d.Year) AS grp_year,
    GROUPING(b.BoroughName) AS grp_borough,
    GROUPING(p.PaymentMethod) AS grp_payment,
    SUM(f.Ridership) AS TotalRidership,
    SUM(f.Transfers) AS TotalTransfers
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
JOIN dw.DimStation s ON f.StationKey = s.StationKey
JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey
JOIN dw.DimPaymentMethod p ON f.PaymentMethodKey = p.PaymentMethodKey
GROUP BY GROUPING SETS (
    (d.Year, b.BoroughName, p.PaymentMethod),
    (d.Year, b.BoroughName),
    (d.Year),
    ()
)
ORDER BY grp_year, grp_borough, grp_payment, TotalRidership DESC;


-- ====================================================================
-- SECTION 2: TEN MANDATORY TRANSPORTATION BUSINESS QUESTIONS
-- ====================================================================

-- --------------------------------------------------------------------
-- Business Question 1: What is the overall ridership trend from 2020 to 2024?
-- Interpretation: Tracks the macro recovery curve of the NYC transit system from COVID lows.
-- --------------------------------------------------------------------
SELECT 
    d.Year,
    COUNT(DISTINCT d.FullDate) AS DaysAnalyzed,
    SUM(f.Ridership) AS TotalAnnualRidership,
    ROUND(AVG(f.Ridership), 2) AS AvgRidershipPerEvent,
    ROUND(
        (SUM(f.Ridership) - LAG(SUM(f.Ridership)) OVER(ORDER BY d.Year)) /
        NULLIF(LAG(SUM(f.Ridership)) OVER(ORDER BY d.Year), 0) * 100, 2
    ) AS YoYGrowthRatePct
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
GROUP BY d.Year
ORDER BY d.Year;

-- --------------------------------------------------------------------
-- Business Question 2: Which stations have the highest passenger ridership?
-- Interpretation: Identifies critical hub nodes requiring high maintenance and transit capacity.
-- --------------------------------------------------------------------
SELECT 
    s.StationComplexID,
    s.StationComplex,
    b.BoroughName,
    SUM(f.Ridership) AS TotalRidership,
    ROUND(SUM(f.Ridership) / SUM(SUM(f.Ridership)) OVER() * 100, 2) AS SystemSharePct,
    DENSE_RANK() OVER(ORDER BY SUM(f.Ridership) DESC) AS RidershipRank
FROM dw.FactHourlyRidership f
JOIN dw.DimStation s ON f.StationKey = s.StationKey
JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey
GROUP BY s.StationComplexID, s.StationComplex, b.BoroughName
ORDER BY TotalRidership DESC
LIMIT 10;

-- --------------------------------------------------------------------
-- Business Question 3: Which stations have the lowest passenger ridership?
-- Interpretation: Highlights low-volume peripheral or terminal stations.
-- --------------------------------------------------------------------
SELECT 
    s.StationComplexID,
    s.StationComplex,
    b.BoroughName,
    SUM(f.Ridership) AS TotalRidership,
    ROUND(AVG(f.Ridership), 2) AS AvgHourlyEntries
FROM dw.FactHourlyRidership f
JOIN dw.DimStation s ON f.StationKey = s.StationKey
JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey
WHERE s.StationKey <> -1
GROUP BY s.StationComplexID, s.StationComplex, b.BoroughName
HAVING SUM(f.Ridership) > 0
ORDER BY TotalRidership ASC
LIMIT 10;

-- --------------------------------------------------------------------
-- Business Question 4: Which borough has the highest passenger demand?
-- Interpretation: Reveals geographical concentration of subway usage across NYC.
-- --------------------------------------------------------------------
SELECT 
    b.BoroughName,
    COUNT(DISTINCT s.StationComplexID) AS StationCount,
    SUM(f.Ridership) AS TotalBoroughRidership,
    ROUND(SUM(f.Ridership) / SUM(SUM(f.Ridership)) OVER() * 100, 2) AS BoroughSharePct,
    ROUND(SUM(f.Ridership) / NULLIF(COUNT(DISTINCT s.StationComplexID), 0), 2) AS RidershipPerStation
FROM dw.FactHourlyRidership f
JOIN dw.DimStation s ON f.StationKey = s.StationKey
JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey
WHERE b.BoroughKey <> -1
GROUP BY b.BoroughName
ORDER BY TotalBoroughRidership DESC;

-- --------------------------------------------------------------------
-- Business Question 5: What are the busiest hours of the day?
-- Interpretation: Detects peak morning and evening rush hour congestion windows.
-- --------------------------------------------------------------------
SELECT 
    t.Hour,
    t.TimePeriod,
    t.IsPeakHour,
    SUM(f.Ridership) AS TotalHourlyRidership,
    ROUND(SUM(f.Ridership) / SUM(SUM(f.Ridership)) OVER() * 100, 2) AS HourlySharePct,
    RANK() OVER(ORDER BY SUM(f.Ridership) DESC) AS HourRank
FROM dw.FactHourlyRidership f
JOIN dw.DimTime t ON f.TimeKey = t.TimeKey
GROUP BY t.Hour, t.TimePeriod, t.IsPeakHour
ORDER BY t.Hour ASC;

-- --------------------------------------------------------------------
-- Business Question 6: How does weekday ridership compare with weekend ridership?
-- Interpretation: Quantifies commuter elasticity vs leisure mobility patterns.
-- --------------------------------------------------------------------
SELECT 
    CASE WHEN d.IsWeekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS DayCategory,
    COUNT(DISTINCT d.FullDate) AS DistinctDays,
    SUM(f.Ridership) AS TotalRidership,
    ROUND(SUM(f.Ridership) / NULLIF(COUNT(DISTINCT d.FullDate), 0), 2) AS AvgDailyRidership,
    ROUND(SUM(f.Transfers) / NULLIF(SUM(f.Ridership), 0) * 100, 2) AS TransferRatePct
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
GROUP BY d.IsWeekend;

-- --------------------------------------------------------------------
-- Business Question 7: How does ridership change by month and season?
-- Interpretation: Assesses seasonal variability in urban transit utilization.
-- --------------------------------------------------------------------
SELECT 
    d.Month,
    d.MonthName,
    CASE 
        WHEN d.Month IN (12, 1, 2) THEN 'Winter'
        WHEN d.Month IN (3, 4, 5) THEN 'Spring'
        WHEN d.Month IN (6, 7, 8) THEN 'Summer'
        ELSE 'Fall'
    END AS Season,
    SUM(f.Ridership) AS TotalRidership,
    ROUND(AVG(f.Ridership), 2) AS AvgPerEvent
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
GROUP BY d.Month, d.MonthName
ORDER BY d.Month;

-- --------------------------------------------------------------------
-- Business Question 8: How has OMNY adoption changed compared with MetroCard?
-- Interpretation: Measures modernization of fare collection media over 2020-2024.
-- --------------------------------------------------------------------
SELECT 
    d.Year,
    SUM(CASE WHEN p.PaymentMethod = 'OMNY' THEN f.Ridership ELSE 0 END) AS OMNYRidership,
    SUM(CASE WHEN p.PaymentMethod = 'MetroCard' THEN f.Ridership ELSE 0 END) AS MetroCardRidership,
    ROUND(
        SUM(CASE WHEN p.PaymentMethod = 'OMNY' THEN f.Ridership ELSE 0 END) /
        NULLIF(SUM(f.Ridership), 0) * 100, 2
    ) AS OMNYSharePct,
    ROUND(
        SUM(CASE WHEN p.PaymentMethod = 'MetroCard' THEN f.Ridership ELSE 0 END) /
        NULLIF(SUM(f.Ridership), 0) * 100, 2
    ) AS MetroCardSharePct
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
JOIN dw.DimPaymentMethod p ON f.PaymentMethodKey = p.PaymentMethodKey
GROUP BY d.Year
ORDER BY d.Year;

-- --------------------------------------------------------------------
-- Business Question 9: Which fare categories contribute most to passenger ridership?
-- Interpretation: Analyzes revenue driver categories (Full Fare, Seniors, Students, Fair Fares).
-- --------------------------------------------------------------------
SELECT 
    fc.FareClassCategory,
    SUM(f.Ridership) AS CategoryRidership,
    ROUND(SUM(f.Ridership) / SUM(SUM(f.Ridership)) OVER() * 100, 2) AS FareSharePct,
    ROUND(SUM(f.Transfers) / NULLIF(SUM(f.Ridership), 0) * 100, 2) AS TransferPct
FROM dw.FactHourlyRidership f
JOIN dw.DimFareCategory fc ON f.FareCategoryKey = fc.FareCategoryKey
GROUP BY fc.FareClassCategory
ORDER BY CategoryRidership DESC;

-- --------------------------------------------------------------------
-- Business Question 10: Which station complexes experience the highest peak-hour demand?
-- Interpretation: Identifies extreme surge pressure points during rush hours.
-- --------------------------------------------------------------------
SELECT 
    s.StationComplexID,
    s.StationComplex,
    b.BoroughName,
    SUM(f.Ridership) AS PeakHourRidership,
    ROUND(AVG(f.Ridership), 2) AS AvgPeakHourlyRidership
FROM dw.FactHourlyRidership f
JOIN dw.DimStation s ON f.StationKey = s.StationKey
JOIN dw.DimBorough b ON s.BoroughKey = b.BoroughKey
JOIN dw.DimTime t ON f.TimeKey = t.TimeKey
WHERE t.IsPeakHour = 1
GROUP BY s.StationComplexID, s.StationComplex, b.BoroughName
ORDER BY PeakHourRidership DESC
LIMIT 10;
