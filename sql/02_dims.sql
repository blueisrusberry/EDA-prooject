-- ====================================================================
-- Script 02: Dimension Tables DDL
-- Implements conforming dimensions with surrogate keys, Unknown members (-1),
-- and audit tracking columns across all entities.
-- Project: NYC Transit Intelligence - MTA Subway Ridership DW
-- ====================================================================

-- 1. DimDate
DROP TABLE IF EXISTS dw.DimDate CASCADE;
CREATE TABLE dw.DimDate (
    DateKey INTEGER PRIMARY KEY, -- YYYYMMDD or -1
    FullDate DATE,
    Day INTEGER,
    DayName VARCHAR(15),
    DayOfWeek INTEGER, -- 1=Monday, 7=Sunday
    Week INTEGER,
    Month INTEGER,
    MonthName VARCHAR(15),
    Quarter INTEGER,
    Year INTEGER,
    IsWeekend INTEGER, -- 1=Weekend, 0=Weekday
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert Unknown Member for DimDate
INSERT INTO dw.DimDate (DateKey, FullDate, Day, DayName, DayOfWeek, Week, Month, MonthName, Quarter, Year, IsWeekend, batch_id)
VALUES (-1, '1900-01-01', -1, 'Unknown', -1, -1, -1, 'Unknown', -1, -1, 0, 'SYSTEM_INIT')
ON CONFLICT (DateKey) DO NOTHING;


-- 2. DimTime
DROP TABLE IF EXISTS dw.DimTime CASCADE;
CREATE TABLE dw.DimTime (
    TimeKey INTEGER PRIMARY KEY, -- HH00 format (0 to 2300) or -1
    Hour INTEGER,
    TimePeriod VARCHAR(30), -- Overnight, Early Morning, Morning Peak, Midday, Evening Peak, Night
    IsPeakHour INTEGER, -- 1=Peak (7-9 or 16-19 on weekdays), 0=Off-Peak
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert Unknown Member for DimTime
INSERT INTO dw.DimTime (TimeKey, Hour, TimePeriod, IsPeakHour, batch_id)
VALUES (-1, -1, 'Unknown', 0, 'SYSTEM_INIT')
ON CONFLICT (TimeKey) DO NOTHING;


-- 3. DimBorough
DROP TABLE IF EXISTS dw.DimBorough CASCADE;
CREATE TABLE dw.DimBorough (
    BoroughKey INTEGER PRIMARY KEY,
    BoroughName VARCHAR(40) NOT NULL UNIQUE,
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert Unknown Member for DimBorough
INSERT INTO dw.DimBorough (BoroughKey, BoroughName, batch_id)
VALUES (-1, 'Unknown', 'SYSTEM_INIT')
ON CONFLICT (BoroughKey) DO NOTHING;


-- 4. DimStation
DROP TABLE IF EXISTS dw.DimStation CASCADE;
CREATE TABLE dw.DimStation (
    StationKey INTEGER PRIMARY KEY,
    StationComplexID VARCHAR(30) NOT NULL,
    StationComplex VARCHAR(150) NOT NULL,
    BoroughKey INTEGER NOT NULL REFERENCES dw.DimBorough(BoroughKey),
    Latitude NUMERIC(10, 6),
    Longitude NUMERIC(10, 6),
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_dim_station_complex_id ON dw.DimStation(StationComplexID);

-- Insert Unknown Member for DimStation
INSERT INTO dw.DimStation (StationKey, StationComplexID, StationComplex, BoroughKey, Latitude, Longitude, batch_id)
VALUES (-1, 'UNKNOWN', 'Unknown Station Complex', -1, 40.7128, -74.0060, 'SYSTEM_INIT')
ON CONFLICT (StationKey) DO NOTHING;


-- 5. DimTransitMode
DROP TABLE IF EXISTS dw.DimTransitMode CASCADE;
CREATE TABLE dw.DimTransitMode (
    TransitModeKey INTEGER PRIMARY KEY,
    TransitMode VARCHAR(40) NOT NULL UNIQUE,
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert Unknown Member for DimTransitMode
INSERT INTO dw.DimTransitMode (TransitModeKey, TransitMode, batch_id)
VALUES (-1, 'Unknown', 'SYSTEM_INIT')
ON CONFLICT (TransitModeKey) DO NOTHING;


-- 6. DimPaymentMethod
DROP TABLE IF EXISTS dw.DimPaymentMethod CASCADE;
CREATE TABLE dw.DimPaymentMethod (
    PaymentMethodKey INTEGER PRIMARY KEY,
    PaymentMethod VARCHAR(40) NOT NULL UNIQUE,
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert Unknown Member for DimPaymentMethod
INSERT INTO dw.DimPaymentMethod (PaymentMethodKey, PaymentMethod, batch_id)
VALUES (-1, 'Unknown', 'SYSTEM_INIT')
ON CONFLICT (PaymentMethodKey) DO NOTHING;


-- 7. DimFareCategory
DROP TABLE IF EXISTS dw.DimFareCategory CASCADE;
CREATE TABLE dw.DimFareCategory (
    FareCategoryKey INTEGER PRIMARY KEY,
    FareClassCategory VARCHAR(100) NOT NULL UNIQUE,
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert Unknown Member for DimFareCategory
INSERT INTO dw.DimFareCategory (FareCategoryKey, FareClassCategory, batch_id)
VALUES (-1, 'Unknown', 'SYSTEM_INIT')
ON CONFLICT (FareCategoryKey) DO NOTHING;
