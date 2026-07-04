with orders as (
    select * from {{ ref('int_orders_enriched') }}
    where order_status not in ('canceled', 'unavailable')
)

select
    customer_unique_id,
    min(customer_state)                       as customer_state,
    count(*)                                  as lifetime_orders,
    sum(payment_value)                        as lifetime_value,
    min(purchased_at)                         as first_purchase_at,
    max(purchased_at)                         as last_purchase_at,
    date_trunc('month', min(purchased_at))    as cohort_month,
    avg(review_score)                         as avg_review_score,
    max(case when is_late then 1 else 0 end)  as ever_late_delivery
from orders
group by 1
