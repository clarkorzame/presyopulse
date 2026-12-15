{# SCD Type 2: every time a commodity's category changes, dbt closes the old row
   (dbt_valid_to) and inserts a new version. #}
{% snapshot snap_commodity %}
{{
    config(
        unique_key='commodity_id',
        strategy='check',
        check_cols=['category'],
        target_schema='snapshots'
    )
}}
select
    commodity_name || '|' || unit as commodity_id,
    commodity_name,
    unit,
    max(category) as category
from {{ ref('stg_monthly_prices') }}
group by commodity_name, unit
{% endsnapshot %}
