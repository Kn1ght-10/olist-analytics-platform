-- Lifetime value of customers whose most recent delivered order was late and rated <= 2
with last_orders as (
    select customer_unique_id, is_late, review_score,
           row_number() over (partition by customer_unique_id order by purchased_at desc) as rn
    from {{ ref('fct_orders') }}
    where order_status = 'delivered'
)
select sum(c.lifetime_value) as revenue_at_risk
from last_orders lo
join {{ ref('dim_customers') }} c using (customer_unique_id)
where lo.rn = 1 and lo.is_late and lo.review_score <= 2
