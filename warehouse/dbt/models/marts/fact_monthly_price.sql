{# Grain: one row per month x region x commodity(+unit).
   Incremental/append: only NEW months are added, and each new row points at the
   commodity version that is current at load time, so older facts keep pointing at
   the older dimension version (correct SCD2 behaviour).
   Backfills / corrections: run with --full-refresh. #}
{{ config(materialized='incremental', incremental_strategy='append') }}

select
    {{ date_key('s.month_start') }} as date_key,
    r.region_key,
    c.commodity_key,
    s.avg_price_php,
    s.n_obs,
    s.mom_pct_change
from {{ ref('stg_monthly_prices') }} s
join {{ ref('dim_region') }} r
  on r.region_name = s.region_name
join {{ ref('dim_commodity') }} c
  on c.commodity_name = s.commodity_name
 and c.unit = s.unit
 and c.is_current
{% if is_incremental() %}
where {{ date_key('s.month_start') }} > (select coalesce(max(date_key), 0) from {{ this }})
{% endif %}
