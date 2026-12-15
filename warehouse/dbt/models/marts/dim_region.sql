select
    md5(region_name) as region_key,
    region_name
from (select distinct region_name from {{ ref('stg_monthly_prices') }}) r
