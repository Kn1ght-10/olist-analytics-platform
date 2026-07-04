select
    customer_state,
    count(*)                                               as orders,
    sum(payment_value)                                     as revenue,
    avg(case when is_late then 1.0 else 0.0 end)           as late_delivery_rate,
    avg(review_score)                                      as avg_review_score,
    avg(delivery_days)                                     as avg_delivery_days
from {{ ref('int_orders_enriched') }}
where order_status not in ('canceled', 'unavailable')
group by 1
