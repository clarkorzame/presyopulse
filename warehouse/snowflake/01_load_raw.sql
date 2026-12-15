-- 01_load_raw.sql: land the Databricks gold CSVs in RAW. Snowsight runs ONE statement per click.
-- Step 1: create the stage and tables (run this whole block as one statement)
EXECUTE IMMEDIATE $$
BEGIN
  CREATE STAGE IF NOT EXISTS PH_WAREHOUSE.RAW.gold_stage;
  CREATE TABLE IF NOT EXISTS PH_WAREHOUSE.RAW.monthly_prices (
    month DATE, region VARCHAR, category VARCHAR, commodity VARCHAR, unit VARCHAR,
    avg_price_php NUMBER(12,2), n_obs NUMBER, mom_pct_change NUMBER(10,2));
  CREATE TABLE IF NOT EXISTS PH_WAREHOUSE.RAW.regional_price_gap (
    month DATE, commodity VARCHAR, unit VARCHAR, n_regions NUMBER,
    max_price_php NUMBER(12,2), min_price_php NUMBER(12,2),
    priciest_region VARCHAR, cheapest_region VARCHAR, gap_pct NUMBER(10,2));
  RETURN 'raw objects created';
END;
$$;

-- Step 2: upload gold_monthly_prices.csv and gold_regional_price_gap.csv (Databricks notebook 05)
-- in Snowsight: Catalog > Database Explorer > PH_WAREHOUSE > RAW > Stages > GOLD_STAGE > + Files
LIST @PH_WAREHOUSE.RAW.GOLD_STAGE;

-- Step 3: load (one statement)
EXECUTE IMMEDIATE $$
BEGIN
  TRUNCATE TABLE PH_WAREHOUSE.RAW.monthly_prices;
  TRUNCATE TABLE PH_WAREHOUSE.RAW.regional_price_gap;
  COPY INTO PH_WAREHOUSE.RAW.monthly_prices FROM @PH_WAREHOUSE.RAW.gold_stage
    PATTERN = '.*gold_monthly_prices.*'
    FILE_FORMAT = (TYPE = CSV SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"' NULL_IF = ('', 'NULL'))
    ON_ERROR = 'ABORT_STATEMENT';
  COPY INTO PH_WAREHOUSE.RAW.regional_price_gap FROM @PH_WAREHOUSE.RAW.gold_stage
    PATTERN = '.*gold_regional_price_gap.*'
    FILE_FORMAT = (TYPE = CSV SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"' NULL_IF = ('', 'NULL'))
    ON_ERROR = 'ABORT_STATEMENT';
  RETURN 'load complete';
END;
$$;

-- Step 4: check (expect 87682 and 6802 for the full dataset)
SELECT COUNT(*) FROM PH_WAREHOUSE.RAW.monthly_prices;
SELECT COUNT(*) FROM PH_WAREHOUSE.RAW.regional_price_gap;