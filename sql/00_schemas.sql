-- ====================================================================
-- Script 00: Schema Initialization
-- Defines isolated schemas for staging, dimensional warehouse, and analytical marts
-- Project: NYC Transit Intelligence - MTA Subway Hourly Ridership DW
-- ====================================================================

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS dw;
CREATE SCHEMA IF NOT EXISTS mart;

COMMENT ON SCHEMA staging IS 'Staging layer for landing raw MTA subway turnstile and payment records';
COMMENT ON SCHEMA dw IS 'Core dimensional data warehouse layer hosting constellation facts and conforming dimensions';
COMMENT ON SCHEMA mart IS 'Analytical data mart views and pre-aggregated structures optimized for BI and Streamlit';
