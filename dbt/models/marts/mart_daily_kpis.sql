with delivered as (
    select * from {{ ref('int_orders_enriched') }}
    where order_status not in ('canceled', 'unavailable')
)

select
    purchase_date,
    count(*)                                                       as orders,
    count(distinct customer_unique_id)                             as customers,
    sum(payment_value)                                             as revenue,
    sum(payment_value) / nullif(count(*), 0)                       as aov,
    avg(case when is_late then 1.0 else 0.0 end)                   as late_delivery_rate,
    avg(review_score)                                              as avg_review_score
from delivered
group by 1
