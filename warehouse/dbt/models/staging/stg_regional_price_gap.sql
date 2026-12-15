select
    cast(month as date)                    as month_start,
    trim(commodity)                        as commodity_name,
    trim(unit)                             as unit,
    cast(n_regions as integer)             as n_regions,
    cast(max_price_php as numeric(12, 2))  as max_price_php,
    cast(min_price_php as numeric(12, 2))  as min_price_php,
    trim(priciest_region)                  as priciest_region,
    trim(cheapest_region)                  as cheapest_region,
    cast(gap_pct as numeric(10, 2))        as gap_pct
from {{ source('raw', 'regional_price_gap') }}
