select commodity_id
from {{ ref('dim_commodity') }}
group by commodity_id
having sum(case when is_current then 1 else 0 end) != 1
