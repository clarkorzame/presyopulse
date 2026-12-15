{# SCD2 dimension built from the snapshot: one row per commodity *version*. #}
select
    md5(commodity_id || '|' || cast(dbt_valid_from as varchar)) as commodity_key,
    commodity_id,
    commodity_name,
    unit,
    category,
    dbt_valid_from                                              as valid_from,
    coalesce(dbt_valid_to, cast('9999-12-31' as timestamp))     as valid_to,
    (dbt_valid_to is null)                                      as is_current
from {{ ref('snap_commodity') }}
