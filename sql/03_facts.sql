-- ====================================================================
-- Script 03: Fact Tables DDL (Fact Constellation Architecture)
-- Implements FactHourlyRidership (atomic transaction grain) and 
-- FactStationDailyRidership (aggregated periodic snapshot grain)
-- Project: NYC Transit Intelligence - MTA Subway Ridership DW
-- ====================================================================

-- 1. Atomic Fact Table: FactHourlyRidership
DROP TABLE IF EXISTS dw.FactHourlyRidership CASCADE;

CREATE TABLE dw.FactHourlyRidership (
    HourlyRidershipKey BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- Conformed Dimension Foreign Keys
    DateKey INTEGER NOT NULL REFERENCES dw.DimDate(DateKey),
    TimeKey INTEGER NOT NULL REFERENCES dw.DimTime(TimeKey),
    StationKey INTEGER NOT NULL REFERENCES dw.DimStation(StationKey),
    TransitModeKey INTEGER NOT NULL REFERENCES dw.DimTransitMode(TransitModeKey),
    PaymentMethodKey INTEGER NOT NULL REFERENCES dw.DimPaymentMethod(PaymentMethodKey),
    FareCategoryKey INTEGER NOT NULL REFERENCES dw.DimFareCategory(FareCategoryKey),
    -- Degenerate Dimensions
    StationComplexID VARCHAR(30) NOT NULL,
    -- Additive Measures
    Ridership NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    Transfers NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    -- Audit Tracking
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE dw.FactHourlyRidership IS 'Atomic hourly ridership fact table storing one row per timestamp, station complex, payment method, and fare category';
COMMENT ON COLUMN dw.FactHourlyRidership.Ridership IS 'Total turnstile passenger entries. Note: transfers are already included within this count';
COMMENT ON COLUMN dw.FactHourlyRidership.Transfers IS 'Sub-count of passenger entries that are transfer validations';


-- 2. Aggregated Constellation Fact Table: FactStationDailyRidership
DROP TABLE IF EXISTS dw.FactStationDailyRidership CASCADE;

CREATE TABLE dw.FactStationDailyRidership (
    StationDailyKey BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- Conformed Dimension Foreign Keys
    DateKey INTEGER NOT NULL REFERENCES dw.DimDate(DateKey),
    StationKey INTEGER NOT NULL REFERENCES dw.DimStation(StationKey),
    BoroughKey INTEGER NOT NULL REFERENCES dw.DimBorough(BoroughKey),
    -- Aggregated Measures
    TotalRidership NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
    TotalTransfers NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
    AverageHourlyRidership NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    PeakHourlyRidership NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    PeakHour INTEGER NOT NULL,
    -- Audit Tracking
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_station_daily_date UNIQUE (DateKey, StationKey)
);

COMMENT ON TABLE dw.FactStationDailyRidership IS 'Aggregated periodic snapshot fact table storing daily operational transit metrics per Station Complex';
