with delivered as (
    select * from {{ ref('int_orders_enriched') }}
    where order_status = 'delivered'
      and review_score is not null
      and is_late is not null
)

select
    case when is_late then 'late' else 'on_time' end             as delivery_bucket,
    count(*)                                                     as orders,
    avg(review_score)                                            as avg_review_score,
    avg(case when review_score = 1 then 1.0 else 0.0 end)        as one_star_rate,
    avg(case when review_score >= 4 then 1.0 else 0.0 end)       as four_plus_rate,
    sum(payment_value)                                           as revenue
from delivered
group by 1
