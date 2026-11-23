-- ====================================================================
-- Script 01: Staging Schema DDL
-- Landing table for raw Socrata MTA Subway Hourly Ridership records
-- ====================================================================

DROP TABLE IF EXISTS staging.stg_mta_hourly_ridership CASCADE;

CREATE TABLE staging.stg_mta_hourly_ridership (
    staging_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transit_timestamp VARCHAR(50),
    transit_mode VARCHAR(30),
    station_complex_id VARCHAR(30),
    station_complex VARCHAR(150),
    borough VARCHAR(50),
    payment_method VARCHAR(50),
    fare_class_category VARCHAR(100),
    ridership NUMERIC(14, 2),
    transfers NUMERIC(14, 2),
    latitude NUMERIC(10, 6),
    longitude NUMERIC(10, 6),
    georeference TEXT,
    -- Audit Tracking
    batch_id VARCHAR(50) DEFAULT 'INITIAL_LOAD',
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE staging.stg_mta_hourly_ridership IS 'Staging landing table for raw uncurated MTA ridership records directly from SODA API or CSV bulk extracts';
