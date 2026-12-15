select
    cast(month as date)                    as month_start,
    trim(region)                           as region_name,
    trim(category)                         as category,
    trim(commodity)                        as commodity_name,
    trim(unit)                             as unit,
    cast(avg_price_php as numeric(12, 2))  as avg_price_php,
    cast(n_obs as integer)                 as n_obs,
    cast(mom_pct_change as numeric(10, 2)) as mom_pct_change
from {{ source('raw', 'monthly_prices') }}
