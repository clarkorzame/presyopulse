select * from {{ ref('fact_monthly_price') }} where avg_price_php <= 0
