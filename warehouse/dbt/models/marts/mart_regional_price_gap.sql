{# Denormalised mart for BI: cheapest vs most expensive region per commodity/month. #}
select
    month_start,
    commodity_name,
    unit,
    n_regions,
    cheapest_region,
    min_price_php,
    priciest_region,
    max_price_php,
    gap_pct
from {{ ref('stg_regional_price_gap') }}
