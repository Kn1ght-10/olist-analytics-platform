with base as (
    select
        customer_unique_id,
        customer_state,
        lifetime_orders,
        lifetime_value,
        last_purchase_at,
        date_diff('day', last_purchase_at, (select max(last_purchase_at) from {{ ref('dim_customers') }})) as recency_days
    from {{ ref('dim_customers') }}
),

scored as (
    select
        *,
        ntile(5) over (order by recency_days desc)    as r_score,
        ntile(5) over (order by lifetime_orders asc)  as f_score,
        ntile(5) over (order by lifetime_value asc)   as m_score
    from base
)

select
    *,
    case
        when r_score >= 4 and f_score >= 4 and m_score >= 4 then 'champions'
        when r_score >= 4 and m_score >= 4                  then 'big_spenders_recent'
        when r_score >= 4                                   then 'recent_customers'
        when f_score >= 4 or m_score >= 4                   then 'at_risk_high_value'
        when r_score <= 2 and f_score <= 2                  then 'hibernating'
        else 'needs_attention'
    end as rfm_segment
from scored
