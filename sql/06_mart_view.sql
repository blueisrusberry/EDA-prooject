-- ====================================================================
-- Script 06: Analytical Mart Views
-- Pre-aggregated presentation layer views supporting Power BI and Streamlit
-- Project: NYC Transit Intelligence - MTA Subway Ridership DW
-- ====================================================================

-- 1. System-wide Transit Overview View
CREATE OR REPLACE VIEW mart.vw_transit_overview AS
SELECT 
    d.Year,
    d.Quarter,
    d.Month,
    d.MonthName,
    d.FullDate,
    d.DayName,
    d.IsWeekend,
    b.BoroughName,
    st.StationComplexID,
    st.StationComplex,
    st.Latitude,
    st.Longitude,
    p.PaymentMethod,
    fc.FareClassCategory,
    f.Ridership,
    f.Transfers
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
JOIN dw.DimTime t ON f.TimeKey = t.TimeKey
JOIN dw.DimStation st ON f.StationKey = st.StationKey
JOIN dw.DimBorough b ON st.BoroughKey = b.BoroughKey
JOIN dw.DimPaymentMethod p ON f.PaymentMethodKey = p.PaymentMethodKey
JOIN dw.DimFareCategory fc ON f.FareCategoryKey = fc.FareCategoryKey;

-- 2. Hourly Demand Dynamics View
CREATE OR REPLACE VIEW mart.vw_hourly_demand_profile AS
SELECT 
    t.Hour,
    t.TimePeriod,
    t.IsPeakHour,
    d.IsWeekend,
    CASE WHEN d.IsWeekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS DayType,
    b.BoroughName,
    SUM(f.Ridership) AS TotalRidership,
    SUM(f.Transfers) AS TotalTransfers,
    ROUND(AVG(f.Ridership), 2) AS AvgRidershipPerEvent
FROM dw.FactHourlyRidership f
JOIN dw.DimTime t ON f.TimeKey = t.TimeKey
JOIN dw.DimDate d ON f.DateKey = d.DateKey
JOIN dw.DimStation st ON f.StationKey = st.StationKey
JOIN dw.DimBorough b ON st.BoroughKey = b.BoroughKey
GROUP BY t.Hour, t.TimePeriod, t.IsPeakHour, d.IsWeekend, b.BoroughName;

-- 3. Station Performance & Peak Hour Profile View
CREATE OR REPLACE VIEW mart.vw_station_performance AS
SELECT 
    st.StationComplexID,
    st.StationComplex,
    b.BoroughName,
    st.Latitude,
    st.Longitude,
    SUM(f.Ridership) AS TotalRidership,
    SUM(f.Transfers) AS TotalTransfers,
    ROUND(SUM(f.Transfers) / NULLIF(SUM(f.Ridership), 0) * 100, 2) AS TransferPercentage,
    ROUND(AVG(f.Ridership), 2) AS AvgHourlyRidership
FROM dw.FactHourlyRidership f
JOIN dw.DimStation st ON f.StationKey = st.StationKey
JOIN dw.DimBorough b ON st.BoroughKey = b.BoroughKey
GROUP BY st.StationComplexID, st.StationComplex, b.BoroughName, st.Latitude, st.Longitude;

-- 4. Borough Analytics View
CREATE OR REPLACE VIEW mart.vw_borough_analytics AS
SELECT 
    b.BoroughName,
    d.Year,
    d.Quarter,
    COUNT(DISTINCT st.StationComplexID) AS ActiveStations,
    SUM(f.Ridership) AS TotalRidership,
    SUM(f.Transfers) AS TotalTransfers,
    ROUND(SUM(f.Transfers) / NULLIF(SUM(f.Ridership), 0) * 100, 2) AS TransferPercentage
FROM dw.FactHourlyRidership f
JOIN dw.DimStation st ON f.StationKey = st.StationKey
JOIN dw.DimBorough b ON st.BoroughKey = b.BoroughKey
JOIN dw.DimDate d ON f.DateKey = d.DateKey
GROUP BY b.BoroughName, d.Year, d.Quarter;

-- 5. Payment Method & Fare Category Evolution View
CREATE OR REPLACE VIEW mart.vw_fare_and_payment_trends AS
SELECT 
    d.Year,
    d.Quarter,
    p.PaymentMethod,
    fc.FareClassCategory,
    SUM(f.Ridership) AS TotalRidership,
    ROUND(SUM(f.Ridership) / SUM(SUM(f.Ridership)) OVER(PARTITION BY d.Year, d.Quarter) * 100, 2) AS PaymentSharePercentage
FROM dw.FactHourlyRidership f
JOIN dw.DimDate d ON f.DateKey = d.DateKey
JOIN dw.DimPaymentMethod p ON f.PaymentMethodKey = p.PaymentMethodKey
JOIN dw.DimFareCategory fc ON f.FareCategoryKey = fc.FareCategoryKey
GROUP BY d.Year, d.Quarter, p.PaymentMethod, fc.FareClassCategory;
