-- ====================================================================
-- Script 04: Performance Indexing Strategy
-- Optimized B-Tree and Composite Indexes for Dimensional Joins and Aggregations
-- Project: NYC Transit Intelligence - MTA Subway Ridership DW
-- ====================================================================

-- 1. Indexes on FactHourlyRidership Foreign Keys
CREATE INDEX IF NOT EXISTS idx_fact_hourly_date ON dw.FactHourlyRidership(DateKey);
CREATE INDEX IF NOT EXISTS idx_fact_hourly_time ON dw.FactHourlyRidership(TimeKey);
CREATE INDEX IF NOT EXISTS idx_fact_hourly_station ON dw.FactHourlyRidership(StationKey);
CREATE INDEX IF NOT EXISTS idx_fact_hourly_payment ON dw.FactHourlyRidership(PaymentMethodKey);
CREATE INDEX IF NOT EXISTS idx_fact_hourly_fare ON dw.FactHourlyRidership(FareCategoryKey);
CREATE INDEX IF NOT EXISTS idx_fact_hourly_mode ON dw.FactHourlyRidership(TransitModeKey);

-- Composite Index for Time-Series Analysis at Station Complex Grain
CREATE INDEX IF NOT EXISTS idx_fact_hourly_station_date ON dw.FactHourlyRidership(StationKey, DateKey, TimeKey);

-- Composite Index for Temporal & Payment Cross-Tabulations
CREATE INDEX IF NOT EXISTS idx_fact_hourly_date_payment ON dw.FactHourlyRidership(DateKey, PaymentMethodKey);

-- 2. Indexes on FactStationDailyRidership
CREATE INDEX IF NOT EXISTS idx_fact_daily_date ON dw.FactStationDailyRidership(DateKey);
CREATE INDEX IF NOT EXISTS idx_fact_daily_station ON dw.FactStationDailyRidership(StationKey);
CREATE INDEX IF NOT EXISTS idx_fact_daily_borough ON dw.FactStationDailyRidership(BoroughKey);

-- 3. Dimension Indexes
CREATE INDEX IF NOT EXISTS idx_dim_station_borough ON dw.DimStation(BoroughKey);
CREATE INDEX IF NOT EXISTS idx_dim_date_year_month ON dw.DimDate(Year, Month);
CREATE INDEX IF NOT EXISTS idx_dim_date_weekend ON dw.DimDate(IsWeekend);
CREATE INDEX IF NOT EXISTS idx_dim_time_hour ON dw.DimTime(Hour);
CREATE INDEX IF NOT EXISTS idx_dim_time_period ON dw.DimTime(TimePeriod);
