{# 202604 style integer key from a date column. Works on Snowflake and DuckDB. #}
{% macro date_key(col) -%}
    cast(extract(year from {{ col }}) * 100 + extract(month from {{ col }}) as integer)
{%- endmacro %}
