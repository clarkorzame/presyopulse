-- 01_load_raw.sql : land the Databricks gold CSVs into RAW (run as LOADER).
USE ROLE LOADER;
USE WAREHOUSE WH_XS;
USE SCHEMA PH_WAREHOUSE.RAW;

CREATE FILE FORMAT IF NOT EXISTS csv_fmt
  TYPE = CSV SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"' NULL_IF = ('', 'NULL');
CREATE STAGE IF NOT EXISTS gold_stage FILE_FORMAT = csv_fmt;   -- internal stage

CREATE TABLE IF NOT EXISTS monthly_prices (
  month DATE, region VARCHAR, category VARCHAR, commodity VARCHAR, unit VARCHAR,
  avg_price_php NUMBER(12,2), n_obs NUMBER, mom_pct_change NUMBER(10,2));

CREATE TABLE IF NOT EXISTS regional_price_gap (
  month DATE, commodity VARCHAR, unit VARCHAR, n_regions NUMBER,
  max_price_php NUMBER(12,2), min_price_php NUMBER(12,2),
  priciest_region VARCHAR, cheapest_region VARCHAR, gap_pct NUMBER(10,2));

-- Upload the two CSVs exported by Databricks notebook 05. Rename them to
--   gold_monthly_prices.csv   and   gold_regional_price_gap.csv
-- Snowsight: Data > Databases > PH_WAREHOUSE > RAW > Stages > GOLD_STAGE > "+ Files".
-- or SnowSQL:  PUT file://gold_monthly_prices.csv @gold_stage AUTO_COMPRESS=TRUE;
LIST @gold_stage;

-- Raw tables are a full snapshot of the gold layer, so reload = truncate + copy.
TRUNCATE TABLE monthly_prices;
TRUNCATE TABLE regional_price_gap;

COPY INTO monthly_prices FROM @gold_stage FILES = ('gold_monthly_prices.csv.gz')
  ON_ERROR = 'ABORT_STATEMENT';
COPY INTO regional_price_gap FROM @gold_stage FILES = ('gold_regional_price_gap.csv.gz')
  ON_ERROR = 'ABORT_STATEMENT';
-- (If you uploaded without compression, drop the .gz from the file names.)

SELECT 'monthly_prices' AS tbl, COUNT(*) AS row_count FROM monthly_prices
UNION ALL SELECT 'regional_price_gap', COUNT(*) FROM regional_price_gap;
