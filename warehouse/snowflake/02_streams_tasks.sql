-- 02_streams_tasks.sql : change tracking (STREAM) + scheduled TASK (run as LOADER).
-- A stream records rows that arrived since it was last read. The task wakes up only
-- when the stream has data and logs how many rows landed (a lightweight load audit).
USE ROLE LOADER;
USE WAREHOUSE COMPUTE_WH;
USE SCHEMA PH_WAREHOUSE.RAW;

CREATE TABLE IF NOT EXISTS load_audit (
  loaded_at  TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
  table_name VARCHAR,
  rows_loaded NUMBER);

CREATE OR REPLACE STREAM monthly_prices_stream ON TABLE monthly_prices APPEND_ONLY = TRUE;

CREATE OR REPLACE TASK audit_monthly_prices
  WAREHOUSE = COMPUTE_WH
  SCHEDULE  = '5 MINUTE'
  WHEN SYSTEM$STREAM_HAS_DATA('MONTHLY_PRICES_STREAM')
AS
  INSERT INTO load_audit (table_name, rows_loaded)
  SELECT 'MONTHLY_PRICES', COUNT(*) FROM monthly_prices_stream;   -- reading consumes the stream

ALTER TASK audit_monthly_prices RESUME;

-- >>> COST NOTE: suspend the task when you are not using it.
-- ALTER TASK audit_monthly_prices SUSPEND;

-- Check it:
-- TRUNCATE + re-COPY the table (01_load_raw.sql), wait a few minutes, then:
-- SELECT * FROM load_audit ORDER BY loaded_at DESC;

-- ---------------------------------------------------------------------------
-- Optional: Snowpipe (continuous loading). Requires an EXTERNAL stage on cloud
-- storage (e.g. S3, set up in Part 3 with Terraform), not the internal stage above.
-- CREATE PIPE monthly_prices_pipe AUTO_INGEST = TRUE AS
--   COPY INTO monthly_prices FROM @gold_s3_stage/gold_monthly_prices/;
