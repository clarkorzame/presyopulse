select
    {{ date_key('month_start') }}           as date_key,
    month_start,
    cast(extract(year from month_start) as integer)    as year,
    cast(extract(quarter from month_start) as integer) as quarter,
    cast(extract(month from month_start) as integer)   as month
from (select distinct month_start from {{ ref('stg_monthly_prices') }}) m
