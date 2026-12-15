select * from {{ ref('mart_regional_price_gap') }}
where max_price_php < min_price_php or n_regions < 2
