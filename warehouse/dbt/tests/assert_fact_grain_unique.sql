{# Same month/region/commodity version must not appear twice (guards against double loads). #}
select date_key, region_key, commodity_key, count(*) as n
from {{ ref('fact_monthly_price') }}
group by 1, 2, 3
having count(*) > 1
